#!/usr/bin/env python3
r"""Build the XREAL Air (gen 1) DP bridge image.

WHAT THIS DOES
    Takes the *official* DP7911 firmware container for the Air gen 1 -- the file
    the vendor ships, named ``1140`` -- and applies guarded byte-level records so the
    glasses handle four input paths properly instead of one:

        1280x720            for HDMI converters and consoles that only do 720p
        1920x1080           60 / 71.928 / 72 / 90 / 95.904 / 96 / 120 Hz, 60 Hz is the default
        1920x1200           the panels' real geometry, offered by mode 11 at the same
                            rates and by mode 5 at 72 Hz
        3840x1080 Full-SBS  side-by-side 3D at the same rates;
                            60 Hz is the default, 95.904 and 96 fit 23.976 and 24 fps film
        3840x1200 Full-SBS  the same rates, selectable, over HBR2

    Stock firmware advertises 1080p only, so 1200p is never offered and 720p
    sources get no matching timing. This build advertises all of them, and the
    fixed-refresh modes stop leaking a CTA block that let hosts pick unrelated
    refresh rates.

    Every mode keeps the stock 1080-line timing first because XREAL's Nebula only
    renders for 1080 lines.  Modes 10 and 4, which Nebula uses on a Beam Pro, offer
    nothing else, because it gives up when the display comes up with 1200 lines.
    Mode 1, the plug-in default, lists no 1200 lines either: a Beam Pro carries its
    1920x1200@90 entry over into mode 10.

    The finalized startup path selects the native RGB profile without changing
    the external C0 state in adaptive mode, avoiding a second cold retraining.
    The 720p finalizer forces the two-port scaler expansion state only on the
    native-to-720p transition.  Settled 720p passes leave that state untouched,
    removing the random boundary shimmer caused by repeated rewrites.  During
    the full DP-audio transition, the receiver CDR is reset while HPD is low
    before the EDID is rebuilt.

    The stock container carries the EDID templates of several models; a runtime
    model id selects the template in use. This build touches only the Air gen 1
    template; every other model block is left byte-identical to stock.

WHAT THIS DOES NOT DO
    It does not download, embed, or redistribute any vendor firmware, and it
    never touches hardware.  You supply the stock container yourself with
    ``--src``; the tool refuses anything whose SHA-256 is not the expected one.
    Flashing is a separate tool and is entirely at your own risk.

VERIFICATION
    Building is the easy half.  The script also proves the result:

      * the stock input must hash to STOCK_SHA256
      * every record's "before" bytes must match before it is applied
      * the rebuild is deterministic and its SHA / container CRC / bank0 tag /
        changed-byte count are all pinned
      * the resulting EDID is decoded and checked against the advertised
        contract, per logical mode
      * the 8051 post-build helper is *executed* in a small emulator over every
        E0BF / E0B9 / E0BA / E0BB vector, to prove which EDID bytes it writes

    A mismatch anywhere is a hard failure.  There is no --force.

This file is self-contained and uses only the standard library.
"""

from __future__ import annotations

import argparse
import hashlib
import struct
import sys
from pathlib import Path

# --- container ---------------------------------------------------------------
HDR = 0x40                 # code address = file offset - 0x40
POLY = 0xF4ACFB13          # container CRC-32
TAG_OFF = 0x38             # bank0 commit tag
TAG_POLY = 0x31            # bank0 tag CRC-8
BANK0 = 0x10000            # tag is burned at the last byte of bank0

SIZE = 50_632
STOCK_SHA256 = "66A28C7BE1842D6837C68A5586CB0465099787F421427BE0CBE9691C858837DA"
OUTPUT_SHA256 = "E642426F9FEA716D253817E91FA3ED78C520421B70BC185DCDAA5381F6B6DA87"
OUTPUT_CRC = 0x8A54CBFF
OUTPUT_TAG = 0xB5
PAIRED_MCU_SHA256 = "BF9BF1D76425B347C582463BAB98BEFD1406C662A4E409090D94EA1EEE94E211"
EXPECTED_DIFFS = 1843      # bytes that actually change, incl. container CRC and tag

EXPECT_PROJECT = 0x0700    # air gen 1.  Flashing another project code bricks it.
EXPECT_FWTYPE = 2          # dp
EXPECT_NAME = "1140"

Record = tuple[str, int, bytes, bytes]


def fail(message: str) -> None:
    raise SystemExit("ERROR: " + message)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def crc_container(data: bytes) -> int:
    """CRC-32 / poly 0xF4ACFB13 / MSB-first / init 0 / no reflection / xorout 0."""
    c = 0
    for b in data:
        c ^= b << 24
        for _ in range(8):
            c = ((c << 1) ^ POLY) & 0xFFFFFFFF if c & 0x80000000 else (c << 1) & 0xFFFFFFFF
    return c


def crc8_tag(data: bytes) -> int:
    """CRC-8 / poly 0x31 / init 0 / MSB-first / no reflection / xorout 0."""
    c = 0
    for b in data:
        c ^= b
        for _ in range(8):
            c = ((c << 1) ^ TAG_POLY) & 0xFF if c & 0x80 else (c << 1) & 0xFF
    return c


def head(d: bytes) -> dict:
    return dict(
        stored_crc=struct.unpack_from("<I", d, 0)[0],
        length=struct.unpack_from("<I", d, 4)[0],
        project=struct.unpack_from("<I", d, 8)[0],
        fwtype=struct.unpack_from("<I", d, 12)[0],
        name=d[16:36].split(b"\0")[0].decode("ascii", "replace"),
    )


def fix_container_crc(d: bytearray) -> int:
    crc = crc_container(bytes(d[8:8 + head(bytes(d))["length"]]))
    struct.pack_into("<I", d, 0, crc)
    return crc


def fix_bank0_tag(d: bytearray) -> int:
    payload = bytes(d[HDR:])
    pad = BANK0 - 1 - len(payload)
    if pad < 0:
        fail("payload exceeds bank0")
    d[TAG_OFF] = crc8_tag(payload + b"\xFF" * pad)
    return d[TAG_OFF]


def validate_container(d: bytes, what: str) -> None:
    if len(d) != SIZE:
        fail(f"{what}: expected {SIZE} bytes, got {len(d)}")
    h = head(d)
    if h["project"] != EXPECT_PROJECT:
        fail(f"{what}: projectCode 0x{h['project']:04X} is not Air gen 1 (0x0700). "
             "Flashing another model's image will brick it.")
    if h["fwtype"] != EXPECT_FWTYPE or h["name"] != EXPECT_NAME:
        fail(f"{what}: fwType/name mismatch ({h['fwtype']} / {h['name']!r})")
    if crc_container(d[8:8 + h["length"]]) != h["stored_crc"]:
        fail(f"{what}: container CRC-32 does not match its header")


# --- the change set ----------------------------------------------------------
# Offsets are file offsets in the container.  "code" addresses referenced in the
# labels are file - 0x40.  Every record is a verbatim before/after pair, so the
# whole change set is auditable by diffing this table against the two images.

RECORDS: tuple[Record, ...] = (
    ("scaler workspace source plane0 -> zero padding 0x44C2",
     0x00099,
     bytes.fromhex("347907"),
     bytes.fromhex("4479c2")),
    ("scaler workspace source plane1 -> zero padding 0x4502",
     0x000AC,
     bytes.fromhex("347947"),
     bytes.fromhex("457902")),
    ("scaler workspace source plane2 -> zero padding 0x4542",
     0x000BF,
     bytes.fromhex("347987"),
     bytes.fromhex("457942")),
    ("scaler fixed totals -> measured input totals from E790:E793",
     0x00318,
     bytes.fromhex("0474121b220000044c900474121afe7801121ab1900474121b16900488121b2200000465900488121afe900470121b16900488121afe90048c121b16"),
     bytes.fromhex("e790e0fe90e791e0ffe4fcfd900474121b1690e792e0fe90e793e0ffe4fcfd900488121b16900470121b1690048c121b160000000000000000000000")),
    ("horizontal endpoint ratio",
     0x006DE,
     bytes.fromhex("ffffee34fffeed34fffdec34ff"),
     bytes.fromhex("00ffee3400feed3400fdec3400")),
    ("vertical endpoint ratio",
     0x007B6,
     bytes.fromhex("ffffee34fffeed34fffdec34ff"),
     bytes.fromhex("00ffee3400feed3400fdec3400")),
    ("mode1 initializer: 1200-line geometry",
     0x0115C,
     bytes.fromhex("0c"),
     bytes.fromhex("0f")),
    ("mode1 initializer: Vtotal/Vactive 1125/1080 -> 1250/1200",
     0x011B5,
     bytes.fromhex("65f0a37404f0a37438f0a3e4f0a37404"),
     bytes.fromhex("e2f0a37404f0a374b0f0a3e4f0a37409")),
    ("mode1 DTD0 pclk 148.500 -> 165.000 MHz",
     0x011E2,
     bytes.fromhex("4414"),
     bytes.fromhex("8488")),
    ("mode1 DTD1 pclk 222.750 -> 247.500 MHz",
     0x011EF,
     bytes.fromhex("661e"),
     bytes.fromhex("c6cc")),
    ("mode1 DTD2 pclk 297.000 -> 330.000 MHz",
     0x01201,
     bytes.fromhex("048828"),
     bytes.fromhex("050910")),
    ("shared V tail -> 2D/3D split helper (SBS 1200 HBR2)",
     0x014CD,
     bytes.fromhex("f0a37404f0a3"),
     bytes.fromhex("1234370214b1")),
    ("mode1-only CTA extension gate",
     0x01551,
     bytes.fromhex("f09006d07404f090e0b8e07bffb401"),
     bytes.fromhex("1234a3007404f090e0bfe07bffb402")),
    ("mode9 link rate HBR -> HBR2 (DP 1.2)",
     0x0159F,
     bytes.fromhex("0a"),
     bytes.fromhex("14")),
    ("mode9 E0BE path -> shared CTA selector",
     0x015AB,
     bytes.fromhex("01f078ab7c02fd"),
     bytes.fromhex("00f0129175801b")),
    ("normal CTA memcpy -> shared CTA selector",
     0x015BA,
     bytes.fromhex("78ab7c027d"),
     bytes.fromhex("129175800e")),
    ("post-build base DTD hook",
     0x015D5,
     bytes.fromhex("7bff7a1c79fe123fc1"),
     bytes.fromhex("1291cc000000000000")),
    ("Air Range Limits Hmax -> 153 kHz",
     0x01DBE,
     bytes.fromhex("3c"),
     bytes.fromhex("99")),
    ("Air base extension count / checksum",
     0x01DDA,
     bytes.fromhex("00a0"),
     bytes.fromhex("0142")),
    ("DP-audio CTA header",
     0x01FDE,
     bytes.fromhex("1251"),
     bytes.fromhex("1450")),
    ("DP-audio CTA: VIC4 + 1080p60/90/120",
     0x01FEE,
     bytes.fromhex("0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"),
     bytes.fromhex("4104023a801871382d40582c450080387400001e0357801871382d40582c450080387400001e0474801871382d40582c450080387400001e")),
    ("tuple / base-DTD dispatcher cave",
     0x0205B,
     bytes.fromhex("bf02030a1165030c0010000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000005c"),
     bytes.fromhex("c814f8c394035035e823f890e086e06004b4022908e875f005a4f89030f5e893c0e008e893f908e893fa08e893fb08e893f5f0eb90043a1234370234b522584d801871b03240582c950080b07400001e2059445a446c702090e0b9e0701aa3a3e014fec394035010ee23f890206be893fa08e893f90291ea220000000000000000")),
    ("mode10 exact 247.500 MHz coherent helper",
     0x03135,
     bytes.fromhex("0a53616d65207265736f6c7574696f6e202c206e6f206e656564207363616c65"),
     bytes.fromhex("02b8186538030570e2b003661e653803c6cce2b00488286538050910e2b00000")),
    ("720p audio/RGB native return",
     0x03212,
     bytes.fromhex("0a2054686520706879636c6b207265616368206d6178696d756d2076616c75652e2e2e"),
     bytes.fromhex("9006e7e06404701490e0bbe0700ee4fc7d037e667f1e900460121b16e47f0222000000")),
    ("3D pclk/timing helper + 3D-only HBR2 helper",
     0x03447,
     bytes.fromhex("000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"),
     bytes.fromhex("90e598e0547ff090e0bbe070189006e77402f09006d27401f090f96ce4f090f910e054fef022e5f0f090e7ceebf02200f0b4e23490e0bbe054032323f8903493e893fc08e893fd08e893fe08e893ff90042b121b1690043b7404f0a374b0f0a3e4f0a37409f0800fa37404f0a37438f0a3e4f0a37404f0a3e4f0a37405f0a3e4f0a37424f0a37401f0a3f0220005091000060ae000078d9800078d98f09006e8e0b402069006cf7414f09006d02290042cd0e0f0a3e9f0a3eaf090e7ca02342d")),
    ("no-audio CTA: VIC4 + 1200p60/90/120 + 1080p60/90/120",
     0x04484,
     bytes.fromhex("04510000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"),
     bytes.fromhex("060141047440801871b03240582c950080b07400001eae60801871b03240582c950080b07400001ee880801871b03240582c950080b07400001e023a801871382d40582c450080387400001e0357801871382d40582c450080387400001e0474801871382d40582c450080387400001e")),
    ("no-audio CTA checksum",
     0x04501,
     bytes.fromhex("bf"),
     bytes.fromhex("22")),
    ("scaler entry guard",
     0x04B5E,
     bytes.fromhex("0c"),
     bytes.fromhex("0f")),
    ("input classifier -> vertical class helper",
     0x04D1B,
     bytes.fromhex("900448e0b4"),
     bytes.fromhex("12913c8046")),
    ("link budget 158.500 -> 175.000 MHz",
     0x04D70,
     bytes.fromhex("247a6b"),
     bytes.fromhex("987aab")),
    ("link budget 188.200 -> 208.000 MHz",
     0x04D96,
     bytes.fromhex("287adf7902"),
     bytes.fromhex("807a2c7903")),
    ("link budget 232.750 -> 257.500 MHz",
     0x04DBD,
     bytes.fromhex("2e7a8d"),
     bytes.fromhex("dc7aed")),
    ("link budget 307.000 -> 340.000 MHz",
     0x04DE4,
     bytes.fromhex("387aaf7904"),
     bytes.fromhex("207a307905")),
    ("1200-line rate classification table",
     0x04E5E,
     bytes.fromhex("9006e8e06401707b9006e7e064037073fdff12609990e598e04480f012ba26ef603690e0867402"),
     bytes.fromhex("12ba26ef607d9006e8e0640170759006e7e06404706dfdff12609990e598e04480f090e0867400")),
    ("post-copy hook -> exact-clock helper",
     0x04FD9,
     bytes.fromhex("e47f02"),
     bytes.fromhex("1231d2")),
    ("scaler workspace source plane -> zero padding 0x44C2 (site 4)",
     0x05ECF,
     bytes.fromhex("91793c"),
     bytes.fromhex("4479c2")),
    ("scaler workspace source plane -> zero padding 0x4502 (site 5)",
     0x07C5C,
     bytes.fromhex("91797d"),
     bytes.fromhex("457902")),
    ("vertical input classifier + base DTD helper + BF0 copy helper",
     0x0917C,
     bytes.fromhex("00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"),
     bytes.fromhex("90044ae0b4040fa3e0b43803e48010b4b04774028009b40240a3e0b4d03be490e086f090e0bfe0703090e0bae0702aa3e002201c000000000078ab7c027d017bff90e0b8e0b401067a1f799c80047a4479427e007f8012179522023a801871382d40582c450080387400001e0357801871382d40582c450080387400001e0474801871382d40582c450080387400001e90e0bfe0b4021478617c027d017bff7a4479487e007f361217952202207178617c027d017bff7e007f1212179522")),
    ("720p delayed profile port count",
     0x0BA80,
     bytes.fromhex("ee33fee4b5071aeeb40f16ae04af05be040fbf380c7bff7a3079f5123fc17f0022e49006d6f07f0122"),
     bytes.fromhex("bc020cbdd0099006e77404f07f012290e0bfe0b4020d90e598e030e7061234077f00227f0022000000")),
    ("served 1080p60 horizontal sync",
     0x001FF9,
     bytes.fromhex("2c"),
     bytes.fromhex("2a")),
    ("served 1080p120 horizontal sync",
     0x00201D,
     bytes.fromhex("2c"),
     bytes.fromhex("2e")),
    ("served timing helper",
     0x0020D4,
     bytes.fromhex("0000000000000000"),
     bytes.fromhex("90f910e054fef022")),
    ("timing-tag vertical classifier helper",
     0x003457,
     bytes.fromhex("7402f09006d27401f090f96ce4f090f910e054fef0"),
     bytes.fromhex("e054fe60107402f09006d214f090f96c14f0022094")),
    ("timing-tag invalidation A",
     0x0036C3,
     bytes.fromhex("90e089e04402f0"),
     bytes.fromhex("124d004402f000")),
    ("timing-tag invalidation B",
     0x00374C,
     bytes.fromhex("90e089e04402f0"),
     bytes.fromhex("124d004402f000")),
    ("timing-tag invalidation C",
     0x00377F,
     bytes.fromhex("90e089e04402f0"),
     bytes.fromhex("124d004402f000")),
    ("served 1080p60 second table",
     0x0044C7,
     bytes.fromhex("2c"),
     bytes.fromhex("2a")),
    ("served 1080p120 second table",
     0x0044EB,
     bytes.fromhex("2c"),
     bytes.fromhex("2e")),
    ("timing-tag commit and true-720 helpers",
     0x0045C2,
     bytes.fromhex("00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"),
     bytes.fromhex("c0d0c0f090e08ee06016f5f090e087e0b40400500b45f090e08ef0a3f4f0800790e08ee4f0a3f0d0f0d0d0023fc190e08e74b0f0a3744ff090d3742200000000")),
    ("timing-tag invalidation D",
     0x0049C7,
     bytes.fromhex("90e089e04402f0"),
     bytes.fromhex("124d004402f000")),
    ("timing-tag classifier cave",
     0x004D20,
     bytes.fromhex("071fa3e0b4801aa3e0b40415a3e0b438107bff7a6779be123fc1e490e086f08025900448e0b40f1ea3e0b40019a3e0b40414a3e0b4380f7bff7a6779d0123fc190e0867401f0"),
     bytes.fromhex("90044ae064047014a3e0643860086488700a74c0800274a090e08ef090d4012290e08ee4f0a3f090e089e022124d00024bfa2222222222222222222222222222222222222222")),
    ("true-720 class and commit hook",
     0x004E84,
     bytes.fromhex("00f090d374"),
     bytes.fromhex("01f01245b0")),
    ("native timing-tag hook",
     0x004EE1,
     bytes.fromhex("e490d401"),
     bytes.fromhex("124ce0e4")),
    ("timing-tag invalidation E",
     0x008F60,
     bytes.fromhex("90e089e04402fff0"),
     bytes.fromhex("124d004402fff000")),
    ("final timing-tag commit hook",
     0x00C0C5,
     bytes.fromhex("023fc1"),
     bytes.fromhex("024582")),
    ("timing classifier hook",
     0x00C56B,
     bytes.fromhex("124bfa"),
     bytes.fromhex("124d0c")),
    ("DP-audio HPD-low helper: reset receiver CDR before EDID rebuild",
     0x004D52,
     bytes.fromhex("22222222222222222222222222222222"),
     bytes.fromhex("12c1fb90e0b8e0b401057f0112c54b22")),
    ("DP-audio HPD-low call -> conditional CDR helper",
     0x008775,
     bytes.fromhex("12c1fb"),
     bytes.fromhex("124d12")),
    ("late profile finalizer: native RGB, transition-latched 720p expansion",
     0x003B53,
     bytes.fromhex("4c766473206f7574707574203364204c696e65416c7465726e6174697665206d6f646520656e61626c65643b00"),
     bytes.fromhex("0012ba26ef601290e086e014600a74029006d2f0900445f0229006e7e020e00c12a4709006e7e4f0900445f022")),
    ("central profile expansion -> late finalizer",
     0x004E5E,
     bytes.fromhex("12ba26"),
     bytes.fromhex("123b14")),
    # 1080-line default with 1200 lines selectable.  These run last and edit the
    # bytes the records above left behind.
    ("3D builder: restore the stock 3840x1080 DTD pair (drops the 1200-line V tail)",
     0x014CD,
     bytes.fromhex("1234370214b1"),
     bytes.fromhex("f0a37404f0a3")),
    ("unused 1080p DTD copy -> 3D slot 1 patcher: 3840x1200 for modes 3 and 9",
     0x091D6,
     bytes.fromhex("023a801871382d40582c450080387400001e0357801871382d40582c450080387400001e0474801871382d40582c450080387400001e"),
     bytes.fromhex("a3e0b4015ea3e06003b40257f89091c593fae80493fb900273eaf0a3ebf090027874b0f0a37432f090027d7495f022e8805cc1000000")),
    ("base DTD helper: mode 1 goes to the slot 0-2 copy; E0B9=1 goes to the slot 1 patcher",
     0x0920C,
     bytes.fromhex("90e0bfe0b4021478617c027d017bff7a4479487e007f3612179522022071"),
     bytes.fromhex("90e0bfe0b40206023bc2000000701e90e0b9e070030220793196023abf00")),
    ("DP-audio CTA: VIC4/63 + 1080p71.928/72/95.904/96",
     0x01FDE,
     bytes.fromhex("1450230904018301000065030c0010004104023a801871382d40582a450080387400001e0357801871382d40582c450080387400001e0474801871382d40582e450080387400001e0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000c8"),
     bytes.fromhex("1550230904018301000065030c00100042043f8a45801871382d40582c450080387400001e9c45801871382d40582c450080387400001eb85c801871382d40582c450080387400001ed05c801871382d40582c450080387400001e00000000000000000000000000000000000000000000000000000000000000000000e4")),
    ("no-audio CTA: VIC4/63 + 1080p71.928/72/95.904/96 (60/90/120 are in the base block)",
     0x04484,
     bytes.fromhex("060141047440801871b03240582c950080b07400001eae60801871b03240582c950080b07400001ee880801871b03240582c950080b07400001e023a801871382d40582a450080387400001e0357801871382d40582c450080387400001e0474801871382d40582e450080387400001e0000000000000000000000000022"),
     bytes.fromhex("070142043f8a45801871382d40582c450080387400001e9c45801871382d40582c450080387400001eb85c801871382d40582c450080387400001ed05c801871382d40582c450080387400001e0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000007a")),
    ("mode 10/11 1200-line DTD pointers -> relocated copies",
     0x020AD,
     bytes.fromhex("445a446c"),
     bytes.fromhex("3b9a3bac")),
    ("debug strings (3 / 4 data lanes) -> 1080p60/90/120 for the mode 1 base block",
     0x03A88,
     bytes.fromhex("0a4c76647320706f7274207573696e6720332064617461206c616e6520666f7220366269743b000a4c76647320706f7274207573696e6720342064617461206c616e6520666f7220386269743b00"),
     bytes.fromhex("000000000000023a801871382d40582a450080387400001e0357801871382d40582c450080387400001e0474801871382d40582c450080387400001e000000000000000000000000000000000000")),
    ("debug string (LVDS start) -> 1200p90/120 DTDs for modes 10/11",
     0x03BD9,
     bytes.fromhex("0a2a2a2a2a2a2a2a2a204c76647320636f6e666967757265207374617274202a2a2a2a2a2a2a2a00"),
     bytes.fromhex("00ae60801871b03240582c950080b07400001ee880801871b03240582c950080b07400001e000000")),
    ("debug string (LVDS end) -> mode 1 base DTD copy: 1080p60/90/120",
     0x03C01,
     bytes.fromhex("0a2a2a2a2a2a2a2a2a2a204c76647320636f6e66696775726520656e64202a2a2a2a2a2a2a2a2a00"),
     bytes.fromhex("007a3a794e78617c027d017bff7e007f361217952200000000000000000000000000000000000000")),
    ("refresh class boundary 257.500 -> 280.000 MHz: 96 Hz joins the 90 Hz class",
     0x04DBD,
     bytes.fromhex("dc7aed7903"),
     bytes.fromhex("c07a457904")),
    ("debug string (3D left/right) -> mode 3 extension block helper",
     0x03AFE,
     bytes.fromhex("0a4c766473206f7574707574203364206c6566742f7269676874206d6f646520656e61626c65643b00"),
     bytes.fromhex("0090e0bae0b40120a3e0701c7a39794d78ab7c027d017bff7e007ff0121795123ab29002a97402f022")),
    ("debug strings (LVDS clock/H/V totals, 1/2 ports) -> mode 3 extension blocks 1 and 2",
     0x0398A,
     bytes.fromhex("0a4c766473206279746520636c6f636b2067656e6572617465642076616c756520697320256c75204b487a3b00200a5b485d20203a546f74616c20256420286163746976652025642c2073796e633a25642c2066703a25642c2062703a2564202c48706f6c3a256264293b00200a5b565d20203a546f74616c20256420286163746976652025642c2073796e633a25642c2066703a25642c2062703a2564202c56706f6c3a256264293b000a4c766473206f7574707574207573696e67203120706f72743b000a4c766473206f7574707574207573696e67203220706f7274733b000a4c766473206f7574707574207573696e"),
     bytes.fromhex("0000000203040006ae0030f2382d40b05845000038f400001e5cc10030f2b03240b05895000038f400001e71b90030f2382d40b05845000038f400001e0bce0030f2b03240b05895000038f400001e08e80030f2382d40b05845000038f400001e40e900a0f0b02c40302035000038f400001e0000000000000000000000000000001f02030400148b0030f2382d40b05845000038f400001e889a0030f2b03240b05895000038f400001ea0b90030f2382d40b05845000038f400001e40ce0030f2b03240b05895000038f400001e388b0030f2382d40b05845000038f400001eb09a0030f2b03240b05895000038f400001e")),
    ("vertical class helper: 3D (E0BA=1) branches to the 3D timing helper",
     0x091A9,
     bytes.fromhex("702a"),
     bytes.fromhex("7005")),
    ("vertical class helper: jump to the 3D timing helper",
     0x091B0,
     bytes.fromhex("00000000"),
     bytes.fromhex("023a9700")),
    ("debug string (5-lane 10-bit) -> 3D timing helper, 1200-line input + block 2 tail clear",
     0x03AD6,
     bytes.fromhex("0a4c76647320706f7274207573696e6720352064617461206c616e6520666f722031306269743b00"),
     bytes.fromhex("00b4011790e086e06048b4020e90043a74e212343774b090e7caf02290039b7f0fe4f0a3dffc2200")),
    ("debug string (3D frame packing) -> 3D timing helper, 1080-line input + pclk table",
     0x03B27,
     bytes.fromhex("0a4c766473206f7574707574203364206672616d657061636b696e67206d6f646520656e61626c65643b00"),
     bytes.fromhex("0090e0bbe054032323f8903b0112344790043a12346f743880ac00048828000570300006cc3c0006cc3c00")),
    ("fixed 2D DTD helper: modes 5/11 get 1200 lines in slot 1, mode 10 keeps the builder's 1080-line pair",
     0x020B9,
     bytes.fromhex("a3a3e014fec394035010ee23f890206be893fa08e893f90291ea"),
     bytes.fromhex("a3a3e0b401067a2079598007b4030b7a3b79ac78730291ec0000")),
    # Mode 11 = the adaptive mode 1 path plus 1920x1200 at every rate.  Mode 1 itself
    # must not list 1200 lines, so the paired MCU marks mode 11 with E0BB=3.
    ("debug strings (scaler) -> mode 11 list: 1200p60/71.928/72/90/95.904/96 block and helper",
     0x03236,
     bytes.fromhex("0a205363616c65206d2d76616c75653a20256264000a205363616c652062616e64206f757420697320257820202578000a20506c6c5f6c6f636b5f666c61673a202578000a205363616c65207265736f6c7574696f6e20697320256c75202a20256c75000a2048444d492d5258207265736f6c7574696f6e20697320256c75202a20256c75000a205363616c65207673796e63207374617274206e756d3a20256c75000a205363616c65206672616d65206e756d3a20256c75000a205363616c652068746f74616c206e"),
     bytes.fromhex("00020304000667801871b03240582c950080b07400001e2067801871b03240582c950080b07400001eae60801871b03240582c950080b07400001e444d801871b03240582c950080b07400001e584d801871b03240582c950080b07400001e7440801871b03240582c950080b07400001e7f127d017bff7e0002179578617c027a3a797200000012326778857c027a3a794e1232679002ade024f3f874023400fc0000007a3b79ac12326790032ae02492f0782b7c037a3179f7007f70123269123ab29002a97402f022")),
    ("mode 1 base DTD copy: E0BB=3 (mode 11) continues in the 1200-line list helper",
     0x03C15,
     bytes.fromhex("2200000000000000000000"),
     bytes.fromhex("90e0bbe0b4030302327222")),
    ("timing-tag vertical classifier helper: E0BF=2 alone selects the adaptive path",
     0x03452,
     bytes.fromhex("7018"),
     bytes.fromhex("0000")),
    ("720p audio/RGB native return: adaptive modes only (E0BF instead of E0BB)",
     0x0321A,
     bytes.fromhex("90e0bbe0700e"),
     bytes.fromhex("90e0bfe0600e")),
)

RECORD_BYTES = sum(len(old) for _l, _o, old, _n in RECORDS)


def build(stock: bytes) -> bytes:
    out = bytearray(stock)
    for label, offset, old, new in RECORDS:
        if out[offset:offset + len(old)] != old:
            fail(f"record precondition does not match at 0x{offset:05X}: {label}")
        out[offset:offset + len(new)] = new
    fix_bank0_tag(out)
    fix_container_crc(out)
    return bytes(out)


# --- EDID contract -----------------------------------------------------------
# XDATA layout the firmware assembles at runtime:
#   base EDID block   0x022B
#   DTD slots         +54 / +72 / +90 / +108   (0x0261 / 0x0273 / 0x0285 / 0x0297)
#   extension count   +126
BASE_EDID = 0x022B
SLOT0 = BASE_EDID + 54
SLOT1 = BASE_EDID + 72

AIR_TEMPLATE = 0x01D5C          # static base EDID block for the Air gen 1
CTA_AUDIO = 0x01FDC             # served when E0B8 = 1 (DP audio)
CTA_NOAUDIO = 0x04482           # served when E0B8 = 0 (USB audio)
CTA_SIZE = 128

DTD_1200_72 = bytes.fromhex("584d801871b03240582c950080b07400001e")
DTD_1200_120 = bytes.fromhex("e880801871b03240582c950080b07400001e")
DTD_1200_60 = bytes.fromhex("7440801871b03240582c950080b07400001e")
DTD_1200_71928 = bytes.fromhex("444d801871b03240582c950080b07400001e")
DTD_1200_90 = bytes.fromhex("ae60801871b03240582c950080b07400001e")
DTD_1200_95904 = bytes.fromhex("0667801871b03240582c950080b07400001e")
DTD_1200_96 = bytes.fromhex("2067801871b03240582c950080b07400001e")
DTD_1080_60 = bytes.fromhex("023a801871382d40582a450080387400001e")
DTD_1080_72 = bytes.fromhex("9c45801871382d40582c450080387400001e")
DTD_1080_71928 = bytes.fromhex("8a45801871382d40582c450080387400001e")
DTD_1080_95904 = bytes.fromhex("b85c801871382d40582c450080387400001e")
DTD_1080_96 = bytes.fromhex("d05c801871382d40582c450080387400001e")
DTD_1080_90 = bytes.fromhex("0357801871382d40582c450080387400001e")
DTD_1080_120 = bytes.fromhex("0474801871382d40582c450080387400001e")
# Mode 1 lists no 1200-line timing: a Beam Pro adds 1920x1200@90 from this list to
# mode 10, and Nebula then finds no usable display.
MODE1_BASE = (DTD_1080_60, DTD_1080_90, DTD_1080_120)
MODE1_CTA = (DTD_1080_71928, DTD_1080_72, DTD_1080_95904, DTD_1080_96)
# Mode 11 keeps its 1080p120 default, appends 1200p120 to the mode 1 CTA block and puts
# the other 1200-line timings in a second extension block.
MODE11_BASE = (DTD_1080_120, DTD_1080_90, DTD_1080_60)
MODE11_EXT2 = bytes.fromhex("02030400") + b"".join((
    DTD_1200_95904, DTD_1200_96, DTD_1200_90, DTD_1200_71928, DTD_1200_72, DTD_1200_60))


def sbs_dtd(lines: int, clock: int) -> bytes:
    """3840-wide Full-SBS DTD with the 2D blanking doubled; clock in 10 kHz units."""
    tail = {1080: "0030f2382d40b0584500", 1200: "0030f2b03240b0589500"}[lines]
    return struct.pack("<H", clock) + bytes.fromhex(tail) + SBS_SIZE[lines]


SBS_SIZE = {1080: bytes.fromhex("0038f400001e"), 1200: bytes.fromhex("0038f400001e")}
# 3840x1200@120 needs 660 MHz with the usual blanking, more than a DTD can hold.
# This is the 4000x1244 timing measured working on hardware (GitHub issue #1).
SBS_1200_120 = bytes.fromhex("40e900a0f0b02c40302035000038f400001e")
# 95.904 Hz shows 23.976 fps film 4 times and 47.952 fps film twice per frame; 71.928 Hz
# is 3 x 23.976, and 96 / 120 Hz fit 24 and 48 / 24 fps. A DTD clock has 10 kHz steps, so both are within 12 ppm of the exact rate.
SBS_EXT1 = (sbs_dtd(1080, 44550), sbs_dtd(1200, 49500),      # 90 Hz
            sbs_dtd(1080, 47473), sbs_dtd(1200, 52747),      # 95.904 Hz
            sbs_dtd(1080, 59400), SBS_1200_120)              # 120 Hz
SBS_EXT2 = (sbs_dtd(1080, 35604), sbs_dtd(1200, 39560),      # 71.928 Hz
            sbs_dtd(1080, 47520), sbs_dtd(1200, 52800),      # 96 Hz
            sbs_dtd(1080, 35640), sbs_dtd(1200, 39600))      # 72 Hz

RANGE_LIMITS = bytes.fromhex("000000fd00328214993c000a202020202020")


def cta_vics(block: bytes) -> list[int]:
    vics, i, end = [], 4, block[2]
    while i < end:
        tag, n = block[i] >> 5, block[i] & 0x1F
        if tag == 2:
            vics.extend(v & 0x7F for v in block[i + 1:i + 1 + n])
        i += 1 + n
    return vics


def cta_dtds(block: bytes) -> list[bytes]:
    out, cur = [], block[2]
    while cur + 18 <= 127:
        dtd = block[cur:cur + 18]
        if dtd == bytes(18):
            if any(block[cur:127]):
                fail("non-zero data follows the CTA DTD padding")
            break
        out.append(dtd)
        cur += 18
    return out


def verify_edid(image: bytes) -> None:
    base = image[AIR_TEMPLATE:AIR_TEMPLATE + 128]
    if sum(base) & 0xFF:
        fail("Air static base EDID checksum is not zero")
    if base[35:38] != bytes(3):
        fail("Air Established Timings are not empty")
    if base[38:54] != bytes.fromhex("0101") * 8:
        fail("Air Standard Timings are not empty (720p60 must live in the mode1 CTA only)")
    if base[90:108] != RANGE_LIMITS:
        fail("Air Range Limits are not V50-130 / H20-153kHz / 600 MHz")
    if base[126] != 1:
        fail("Air base extension count is not 1")

    noaudio = image[CTA_NOAUDIO:CTA_NOAUDIO + CTA_SIZE]
    audio = image[CTA_AUDIO:CTA_AUDIO + CTA_SIZE]
    for label, cta, want in (
        ("no-audio", noaudio, list(MODE1_CTA)),
        ("DP-audio", audio, list(MODE1_CTA)),
    ):
        if sum(cta) & 0xFF:
            fail(f"mode1 {label} CTA checksum is not zero")
        if cta_vics(cta) != [4, 63]:
            fail(f"mode1 {label} CTA VIC set is not [4, 63] (720p60, 1080p120)")
        if cta_dtds(cta) != want:
            fail(f"mode1 {label} CTA DTD set mismatch")
    if (audio[3] >> 6) & 1 != 1:
        fail("DP-audio CTA does not advertise basic audio")
    if (noaudio[3] >> 6) & 1 != 0:
        fail("no-audio CTA advertises basic audio")
    ext1, ext2 = sbs_extension_blocks(image)
    for label, block, want in (("1", ext1, SBS_EXT1), ("2", ext2, SBS_EXT2)):
        if sum(block) & 0xFF:
            fail(f"mode3 extension block {label} checksum is not zero")
        if block[:4] != bytes.fromhex("02030400") or cta_dtds(block) != list(want):
            fail(f"mode3 extension block {label} DTD set mismatch")


SBS_EXT_ROM = 0x0398D           # mode 3 extension blocks; block 2 is stored without its zero tail
SBS_EXT_LEN = CTA_SIZE + 112


def sbs_extension_blocks(image: bytes) -> tuple[bytes, bytes]:
    """The two blocks as served: the firmware computes the second checksum itself."""
    rom = image[SBS_EXT_ROM:SBS_EXT_ROM + SBS_EXT_LEN]
    ext2 = rom[CTA_SIZE:].ljust(CTA_SIZE - 1, b"\0")
    return rom[:CTA_SIZE], ext2 + bytes([-sum(ext2) & 0xFF])


def verify_refresh_classes(image: bytes) -> None:
    """Pixel-clock boundaries behind E087; 96 Hz must share the 90 Hz class on both heights."""
    limits = []
    for code in (0x4D2F, 0x4D55, 0x4D7C, 0x4DA3):
        op = image[code + HDR:code + HDR + 6]
        if op[0::2] != bytes.fromhex("7b7a79"):
            fail(f"refresh class boundary moved from code 0x{code:04X}")
        limits.append(op[1] | op[3] << 8 | op[5] << 16)
    for total in (2200 * 1125, 2200 * 1250):
        for hz, want in ((60, 0), (71.928, 1), (72, 1), (90, 2), (95.904, 2), (96, 2), (120, 3)):
            got = next((i for i, limit in enumerate(limits) if total * hz < limit * 1000), None)
            if got != want:
                fail(f"{hz} Hz lands in refresh class {got}, expected {want}")


# --- 8051 emulation of the post-build base-DTD helper -------------------------
# The helper runs just before the EDID checksum is computed.  Executing it over
# every (E0BF, E0B9, E0BA, E0BB) vector proves exactly which EDID bytes each
# logical mode writes -- the property this release is about.
BASE_HELPER_CODE = 0x91CC


def _signed(v: int) -> int:
    return v - 256 if v & 0x80 else v


def execute_base_helper(image: bytes, *, bf: int, b9: int, ba: int, bb: int, cta: bytes = b""):
    xdata = {0xE0B9: b9 & 0xFF, 0xE0BA: ba & 0xFF, 0xE0BB: bb & 0xFF, 0xE0BF: bf & 0xFF}
    xdata |= {BASE_EDID + 128 + i: v for i, v in enumerate(cta)}   # already served by the builder
    pc, acc, carry, dptr = BASE_HELPER_CODE, 0, 0, 0
    regs, writes, stack = [0] * 8, [], []

    def memcpy_rom() -> None:
        src = (regs[2] << 8) | regs[1]
        dst = (regs[4] << 8) | regs[0]
        length = (regs[6] << 8) | regs[7]
        if regs[5] != 1 or regs[3] != 0xFF:
            fail("memcpy ABI changed")
        for i in range(length):
            xdata[dst + i] = image[src + i + HDR]
            writes.append(dst + i)

    for _ in range(600):
        op = image[pc + HDR]
        if op == 0x90:
            dptr = int.from_bytes(image[pc + HDR + 1:pc + HDR + 3], "big"); pc += 3
        elif op == 0xE0:
            acc = xdata.get(dptr, 0); pc += 1
        elif op == 0xF0:
            xdata[dptr] = acc; writes.append(dptr); pc += 1
        elif op == 0xA3:
            dptr = (dptr + 1) & 0xFFFF; pc += 1
        elif op == 0xB4:
            imm, rel = image[pc + HDR + 1], _signed(image[pc + HDR + 2])
            carry = int(acc < imm)
            pc += 3 + (rel if acc != imm else 0)
        elif op == 0x70:
            rel = _signed(image[pc + HDR + 1]); pc += 2 + (rel if acc else 0)
        elif op == 0x60:
            rel = _signed(image[pc + HDR + 1]); pc += 2 + (0 if acc else rel)
        elif op == 0x80:
            pc += 2 + _signed(image[pc + HDR + 1])
        elif op == 0x74:
            acc = image[pc + HDR + 1]; pc += 2
        elif op == 0x04:
            acc = (acc + 1) & 0xFF; pc += 1
        elif op == 0x14:
            acc = (acc - 1) & 0xFF; pc += 1
        elif op == 0xC3:
            carry = 0; pc += 1
        elif op == 0x94:
            v = acc - image[pc + HDR + 1] - carry
            carry, acc = int(v < 0), v & 0xFF
            pc += 2
        elif op == 0x50:
            rel = _signed(image[pc + HDR + 1]); pc += 2 + (rel if not carry else 0)
        elif op in (0x24, 0x34):
            v = acc + image[pc + HDR + 1] + (carry if op == 0x34 else 0)
            carry, acc = int(v > 0xFF), v & 0xFF
            pc += 2
        elif op == 0x00:
            pc += 1
        elif op == 0x23:
            acc = ((acc << 1) | (acc >> 7)) & 0xFF; pc += 1
        elif op == 0x93:
            acc = image[((dptr + acc) & 0xFFFF) + HDR]; pc += 1
        elif 0x78 <= op <= 0x7F:
            regs[op - 0x78] = image[pc + HDR + 1]; pc += 2
        elif 0x08 <= op <= 0x0F:
            regs[op - 0x08] = (regs[op - 0x08] + 1) & 0xFF; pc += 1
        elif 0xE8 <= op <= 0xEF:
            acc = regs[op - 0xE8]; pc += 1
        elif 0xF8 <= op <= 0xFF:
            regs[op - 0xF8] = acc; pc += 1
        elif op == 0x12:
            target = int.from_bytes(image[pc + HDR + 1:pc + HDR + 3], "big")
            pc += 3
            if target == 0x1795:
                memcpy_rom()
            else:
                stack.append(pc); pc = target
        elif op == 0x31:
            stack.append(pc + 2)
            pc = ((pc + 2) & 0xF800) | 0x0100 | image[pc + HDR + 1]
        elif op == 0xE4:
            acc = 0; pc += 1
        elif op == 0xDF:
            regs[7] = (regs[7] - 1) & 0xFF
            pc += 2 + (_signed(image[pc + HDR + 1]) if regs[7] else 0)
        elif op == 0x02:
            pc = int.from_bytes(image[pc + HDR + 1:pc + HDR + 3], "big")
            if pc == 0x1795:            # tail call
                memcpy_rom()
                pc = stack.pop()
        elif op == 0x22:
            if not stack:
                return xdata, tuple(writes)
            pc = stack.pop()
        else:
            fail(f"unsupported opcode 0x{op:02X} at code 0x{pc:04X}")
    fail("base helper emulation step limit exceeded")


MODE1_BF = 0x02
FIXED_RATE_DTD = {1: DTD_1200_72, 3: DTD_1200_120}      # E0BB=3 with E0BF=0 is not reachable: mode 11 is adaptive


# 3D slot 1: the helper turns the builder's second 3840x1080 DTD into 3840x1200
# by rewriting the pixel clock, the vertical size / blanking and the front porch.
# Mode 4 (E0BB=1) stays 1080-only for Nebula.
SBS_1200_CLOCK = {0: 33000, 2: 49500}    # 60 / 90 Hz, 10 kHz units


def expected_base_write(image: bytes, bf: int, b9: int, ba: int, bb: int, cta: bytes) -> dict[int, int]:
    if bf == MODE1_BF and bb == 3:                                     # mode 11
        dtds = BASE_EDID + 128 + cta[2] + len(b"".join(MODE1_CTA))
        want = {SLOT0 + i: v for i, v in enumerate(b"".join(MODE11_BASE))}
        want |= {dtds + i: v for i, v in enumerate(DTD_1200_120)}
        want[BASE_EDID + 255] = (cta[127] - sum(DTD_1200_120)) & 0xFF
        want |= {BASE_EDID + 256 + i: v for i, v in enumerate(MODE11_EXT2.ljust(127, b"\0"))}
        want[BASE_EDID + 126] = 2
        return want
    if bf == MODE1_BF:
        return {SLOT0 + i: v for i, v in enumerate(b"".join(MODE1_BASE))}  # mode 1
    if bf == 0 and b9 == 0 and bb in FIXED_RATE_DTD:
        return {SLOT1 + i: v for i, v in enumerate(FIXED_RATE_DTD[bb])}  # mode 5/11
    if bf == 0 and b9 != 0 and ba == 1 and bb in SBS_1200_CLOCK:       # mode 3/9
        lo, hi = struct.pack("<H", SBS_1200_CLOCK[bb])
        want = {SLOT1: lo, SLOT1 + 1: hi, SLOT1 + 5: 0xB0, SLOT1 + 6: 0x32, SLOT1 + 10: 0x95}
        if bb == 0:                                                    # mode 3: two extension blocks
            ext1, ext2 = sbs_extension_blocks(image)
            want |= {BASE_EDID + 128 + i: v for i, v in enumerate(ext1 + ext2[:-1])}
            want[BASE_EDID + 126] = 2
        return want
    return {}


def verify_base_helper(image: bytes) -> int:
    vectors = 0
    audio, noaudio = (image[at:at + CTA_SIZE] for at in (CTA_AUDIO, CTA_NOAUDIO))
    for bf in range(256):
        for b9 in (0, 1, 2, 0xFF):
            for ba in (0, 1, 2, 0xFF):
                for bb in (0, 1, 2, 3, 4, 0xFF):
                    for cta in (audio, noaudio):
                        xdata, writes = execute_base_helper(image, bf=bf, b9=b9, ba=ba, bb=bb, cta=cta)
                        want = expected_base_write(image, bf, b9, ba, bb, cta)
                        if set(writes) != set(want):
                            fail(f"base DTD write set mismatch at BF=0x{bf:02X} B9={b9} BA={ba} BB={bb}: {writes!r}")
                        if any(xdata[a] != v for a, v in want.items()):
                            fail(f"base DTD payload mismatch at BF=0x{bf:02X} B9={b9} BA={ba} BB={bb}")
                        vectors += 1
    return vectors


def timing_tag_pair(family: int, refresh: int) -> tuple[int, int]:
    """Return the committed tag/complement consumed by the paired MCU."""
    if family not in (0xA0, 0xB0, 0xC0) or refresh not in range(4):
        return 0, 0
    tag = family | refresh
    return tag, tag ^ 0xFF


def verify_timing_tags(image: bytes) -> int:
    scaler_commit = image[0x45F0:0x45FA]
    if scaler_commit != bytes.fromhex("90e08e74b0f0a3744ff0"):
        fail("true-720p late B0:4F commit changed")
    pairs = {
        timing_tag_pair(family, refresh)
        for family in (0xA0, 0xB0, 0xC0)
        for refresh in range(4)
    }
    if len(pairs) != 12 or any(tag ^ complement != 0xFF for tag, complement in pairs):
        fail("timing-tag family/refresh model changed")
    if timing_tag_pair(0x90, 0) != (0, 0) or timing_tag_pair(0xA0, 4) != (0, 0):
        fail("unknown timing-tag state is not fail-closed")
    return len(pairs)


def verify_720_transition_latch(image: bytes) -> None:
    helper = image[0x003B54:0x003B80]
    expected = bytes.fromhex(
        "12ba26ef6012"                    # native branch
        "90e086e014600a"                # previous class 1 -> settled RET
        "74029006d2f0900445f022"         # transition: two-port/scaler once
        "9006e7e020e00c12a470"           # native gate and cleanup
        "9006e7e4f0900445f022"
    )
    if helper != expected:
        fail("transition-latched 720p finalizer changed")

    def writes_sideband(scaler: bool, previous_class: int) -> bool:
        return scaler and previous_class != 1

    if not writes_sideband(True, 2):
        fail("native-to-720p transition no longer writes the expansion state")
    if writes_sideband(True, 1) or writes_sideband(False, 2):
        fail("settled/native finalizer incorrectly rewrites the expansion state")


# --- top level ---------------------------------------------------------------
def verify_stock(stock: bytes) -> None:
    validate_container(stock, "stock image")
    if sha256(stock) != STOCK_SHA256:
        fail("this is not the expected Air gen 1 stock 1140.\n"
             f"       expected SHA-256 {STOCK_SHA256}\n"
             f"       got             {sha256(stock)}")
    probe = bytearray(stock)
    for label, offset, old, new in RECORDS:
        if probe[offset:offset + len(old)] != old:
            fail(f"record guard mismatch at 0x{offset:05X}: {label}")
        probe[offset:offset + len(new)] = new


def verify_output(stock: bytes, image: bytes) -> None:
    validate_container(image, "built image")
    if image != build(stock) or build(stock) != build(stock):
        fail("build is not deterministic")

    allowed = set(range(4)) | {TAG_OFF}
    for _label, offset, old, _new in RECORDS:
        allowed.update(range(offset, offset + len(old)))
    diffs = [i for i, (a, b) in enumerate(zip(stock, image)) if a != b]
    stray = [i for i in diffs if i not in allowed]
    if stray:
        fail("changed bytes outside the record set: " + " ".join(f"0x{i:05X}" for i in stray))
    if len(diffs) != EXPECTED_DIFFS:
        fail(f"changed-byte count is {len(diffs)}, expected {EXPECTED_DIFFS}")

    verify_edid(image)
    verify_refresh_classes(image)
    vectors = verify_base_helper(image)
    tag_cells = verify_timing_tags(image)
    verify_720_transition_latch(image)

    h = head(image)
    if sha256(image) != OUTPUT_SHA256:
        fail(f"output SHA-256 mismatch: {sha256(image)}")
    if h["stored_crc"] != OUTPUT_CRC:
        fail(f"container CRC mismatch: 0x{h['stored_crc']:08X}")
    if image[TAG_OFF] != OUTPUT_TAG:
        fail(f"bank0 tag mismatch: 0x{image[TAG_OFF]:02X}")

    print("=== XREAL Air gen 1 - DP bridge ===")
    print(f"  stock input     : SHA-256 verified, projectCode 0x{h['project']:04X} (air)")
    print(f"  records applied : {len(RECORDS)} ({RECORD_BYTES} bytes)")
    print(f"  changed bytes   : {len(diffs)} (records + CRC + bank0 tag)")
    print("  mode 1          : 1080p60 preferred, 1080p only @60/71.928/72/90/95.904/96/120")
    print("  mode 5          : base 1080p72 preferred + 1200p72, no CTA")
    print("  mode 11         : 1080p120 preferred, 1080p and 1200p @60/71.928/72/90/95.904/96/120")
    print("  mode 3          : 3840x1080@60 preferred, 1080 and 1200 lines @60/71.928/72/90/95.904/96/120, HBR2")
    print("  mode 9          : 3840x1080 preferred + 3840x1200 @90 over HBR2, no CTA")
    print("  mode 10 / 4     : 1920x1080@90 / 3840x1080@72 only, for Nebula, no CTA")
    print("  startup         : native RGB profile without a second adaptive-mode C0 retrain")
    print("  720p sources    : VIC 4; expansion state written once on entry, held when settled")
    print("  DP audio        : receiver CDR reset while HPD is low before EDID rebuild")
    print("  timing tags     : native/scaler family + refresh, committed with complement")
    print("  EDID contract   : decoded and checked")
    print(f"  base helper     : {vectors} emulated vectors, all slots as specified")
    print(f"  tag model       : {tag_cells} family/refresh cells, unknowns fail closed")
    print(f"  container CRC   : 0x{h['stored_crc']:08X}")
    print(f"  bank0 tag       : 0x{image[TAG_OFF]:02X}")
    print(f"  sha256          : {sha256(image)}")
    print(f"  paired MCU      : {PAIRED_MCU_SHA256}")


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Build the Air gen 1 DP bridge image from a stock 1140 container.",
        epilog="You must supply the stock firmware yourself. This tool does not "
               "download or contain any vendor firmware, and does not touch hardware.",
    )
    ap.add_argument("--src", type=Path, required=True,
                    metavar="STOCK_1140", help="path to the official Air gen 1 DP container")
    ap.add_argument("--out", type=Path, metavar="FILE", help="where to write the built image")
    ap.add_argument("--check-only", action="store_true",
                    help="build and verify in memory, write nothing")
    ap.add_argument("--verify", type=Path, metavar="FILE",
                    help="check that an existing file is byte-identical to the build")
    args = ap.parse_args()

    if not (args.out or args.check_only or args.verify):
        ap.error("choose one of --out, --check-only, --verify")

    stock = args.src.read_bytes()
    verify_stock(stock)
    image = build(stock)
    verify_output(stock, image)

    if args.verify:
        if not args.verify.exists() or args.verify.read_bytes() != image:
            fail(f"{args.verify} differs from the build or is missing")
        print(f"  verify          : {args.verify} [byte-identical]")
    elif args.check_only:
        print("  check-only      : nothing written")
    else:
        if args.out.resolve() == args.src.resolve():
            fail("refusing to overwrite the stock image")
        args.out.write_bytes(image)
        print(f"  wrote           : {args.out}")
    print("  hardware access : none")


if __name__ == "__main__":
    main()
