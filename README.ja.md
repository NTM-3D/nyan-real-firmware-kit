# nyan Real / Firmware Kit

メガネ型ディスプレイや周辺機器の公式ファームウェアを、手元で検証付きイメージへ改修するツール。

*[English version](README.md)*

## About this fork

*[日本語の説明](#このフォークについて)*

This is a fork of [8796n/nyan-real-firmware-kit](https://github.com/8796n/nyan-real-firmware-kit).

**On the XREAL Air (gen 1), this fork keeps Nebula working on a Beam Pro and adds higher
refresh rates and resolutions in both 2D and 3D:**

- **Nebula:** the AR space starts on a Beam Pro. With the original kit it does not.
- **2D:** up to `1920x1200` at 120 Hz.
- **3D (Full-SBS):** up to `3840x1200` at 120 Hz. Official firmware stops at `3840x1080` at 72 Hz.
- **Movie rates:** 71.928, 72, 95.904 and 96 Hz in 2D and 3D, for smooth 24 fps playback.

You do not have to choose between them: one build does all of this. Nebula keeps its own
1080p modes, and the extra modes are for PCs and other players. All of this was tested on
real Air (gen 1) glasses, see [What was tested](#what-was-tested).

Most changes are for the **XREAL Air (gen 1)**. The Air 2 / Air 2 Pro build only gets the
same refresh rates, in 2D (`1920x1080`) and in 3D (`3840x1080`). For 3D this includes new
code that sets up the panels. **None of the Air 2 / Air 2 Pro changes were tested on real
glasses.** The MOKIN build is the same as in the original kit.

### What is different from the original kit

| Area | Original kit | This fork |
|---|---|---|
| Nebula on a Beam Pro | Does not start | **Works:** the AR space starts |
| Default picture | `1920x1200` | `1920x1080@60`, as on official firmware |
| 2D refresh rates (`1920x1080`) | 60 / 90 / 120 Hz | 60 / 71.928 / 72 / 90 / 95.904 / 96 / 120 Hz |
| 2D `1920x1200` | In the normal mode, 60 / 90 / 120 Hz | 60 / 71.928 / 72 / 90 / 95.904 / 96 / 120 Hz, after running one command, see below |
| 3D (Full-SBS) sizes | `3840x1200` | `3840x1080` (default) and `3840x1200` |
| 3D refresh rates | 60 Hz. 72 and 90 Hz only after running a command from the kit | 60 / 71.928 / 72 / 90 / 95.904 / 96 / 120 Hz, chosen in the display settings of the PC as with any monitor |
| Changing modes | Can drop the connection twice | Drops it once |

### Refresh rates for 3D movies

| Movie | Best rate | Each picture is shown |
|---|---|---|
| 23.976 fps | 95.904 Hz (or 71.928 Hz) | 4 times (or 3) |
| 47.952 fps | 95.904 Hz | 2 times |
| 24.000 fps | 96 Hz (or 120 Hz) | 4 times (or 5) |
| 48.000 fps | 96 Hz | 2 times |

Hold the brightness-up button for about 2 seconds and let go to switch the glasses
between 2D and 3D. Then choose the resolution and the rate on the PC. Windows shows
95.904 and 96 Hz as one "96 Hz" entry. On the PC tested, that entry sent 95.904 Hz in 3D.
With the desktop at `3840x1080`, an NVIDIA card may still send `3840x1200`; "No scaling"
on the "Display" in the NVIDIA Control Panel should prevent that.

For LibreELEC Hades / Kodi, set this once, with the glasses in 3D:

1. In the display settings, choose `3840x1080` at 95.904 Hz.
2. In the player settings, turn "Adjust display refresh rate" off.

Movies at 23.976 and 47.952 fps then match exactly. Movies at 24.000 or 48.000 fps slip
by one refresh about every 10 seconds; choose 96 Hz instead if you mostly watch those.
Left on, that setting plays 24.000 fps at 60 Hz, which is uneven. The setup
above was tried on LibreELEC Hades and works great.

### How to use 1920x1200 in 2D on a PC

The normal 2D mode lists only 1080p. If it also lists `1920x1200`, a Beam Pro adds
that size to the mode Nebula uses, and Nebula does not start. To use `1920x1200`:

1. Connect the glasses directly to the PC.
2. Run this in the kit folder:

   ```bash
   python xreal/display.py 11
   ```

3. Choose `1920x1200` and any of the refresh rates in the display settings of the PC.

4. To go back to the normal 2D mode, run this, or unplug the glasses and plug them in again:

   ```bash
   python xreal/display.py 1
   ```

The glasses always start in the normal mode, so repeat step 2 each time you plug them in.
In 3D, `3840x1200` is in the list without any command.

### What was tested

The published build was tested on real XREAL Air (gen 1) glasses:

- Flashing both chips, and going back to official firmware
- Nebula's AR space on one Beam Pro, replugs included
- 2D at `1920x1080` at every listed rate, and `1920x1200` at every rate through `display.py 11`
- 3D at every listed rate, picture quality included, and smooth 3D movie playback on Windows

96 and 95.904 Hz use the panel settings for 90 Hz.

**The Air 2 / Air 2 Pro changes are untested:** they were only checked in emulation, on
neither model.

---

## このフォークについて

[8796n/nyan-real-firmware-kit](https://github.com/8796n/nyan-real-firmware-kit) のフォークです。

**XREAL Air（第1世代）で、Beam ProのNebulaを使えるまま、2Dと3Dの両方に、より高いリフレッシュレートと解像度を追加します。**

- **Nebula：** Beam ProでAR空間が起動します（元のキットでは起動しません）。
- **2D：** 最大 `1920x1200` 120 Hz。
- **3D（Full-SBS）：** 最大 `3840x1200` 120 Hz。純正は `3840x1080` 72 Hzまでです。
- **映画用：** 2Dと3Dで 71.928 / 72 / 95.904 / 96 Hz。

これらは1つのビルドですべて使えます。Nebulaは専用の1080pモードを使い、追加のモードはPCなどで選べます。
Air（第1世代）では、すべて実機で確認済みです。

変更は主に **XREAL Air（第1世代）** 用です。Air 2 / Air 2 Pro には同じリフレッシュレートを2D（`1920x1080`）と
3D（`3840x1080`）に加えました。3D用にはパネル設定を切り替える新しいコードも含みますが、
**Air 2 / Air 2 Proの変更はすべて実機では未確認です**。MOKIN は元のキットと同じです。

- 既定の表示を、純正と同じ `1920x1080@60` に戻しました。2Dの通常モードは1080pを 60 / 71.928 / 72 / 90 / 95.904 / 96 / 120 Hzで提示します。
- 3D（Full-SBS）は `3840x1080`（既定）と `3840x1200` を、同じリフレッシュレートで選べます。
  95.904 Hzは23.976 / 47.952 fps、96 Hzは24 / 48 fpsの映像用です。
- モード変更時の映像の切断が、2回から1回に減りました。

**PCの2Dで `1920x1200` を使うには**、次を実行し、PCの画面設定で `1920x1200` と好きなリフレッシュレート
（60 / 71.928 / 72 / 90 / 95.904 / 96 / 120 Hz）を選びます。

```bash
python xreal/display.py 11
```

**通常モードに戻すには**、次を実行するか、グラスを抜き差しします。

```bash
python xreal/display.py 1
```

グラスは常に通常モードで起動するので、1200pを使うときは接続するたびに最初のコマンドを実行してください。

**公開するビルドで実機確認したこと（Air 第1世代）：** 書き込みと純正への復帰、Beam Pro 1台でのNebulaのAR空間の起動（差し直しを含む）、
2Dの `1920x1080` の全リフレッシュ、`display.py 11` での `1920x1200` の全リフレッシュ、3Dの全リフレッシュと画質、Windowsでの3D動画の滑らかな再生。
**エミュレーションだけのもの：** Air 2 / Air 2 Proへの変更は、どちらの実機でも未確認です。

---

メガネ向けには、パネル本来の解像度、表示モード、音声などを **nyan Real / Spatial Wall** で
快適に使うための改修を収録しています。周辺機器向けには、実機で再現・検証した互換性修正を
収録します。現在はXREAL Air系メガネとMOKIN UC6101B搭載ドックに対応しています。
Spatial Wallを使わない場合でも各ビルダーは単体で利用できます。

> **nyan Real / Spatial Wall** は電気メガネで空間ディスプレイを扱うためのアプリケーションです
> （Windows / macOS / GNOME / Raspberry Pi）。現在はマニュアルのみ先行公開で、本体は未公開です。
> → [nyan-real-spatial-wall](https://github.com/8796n/nyan-real-spatial-wall)

**本プロジェクトは XREAL（旧 Nreal）、Rokid、MOKINをはじめとするいかなるメーカーとも関係がなく、
承認も後援も受けていません。** 各社の製品名・ブランド名は、このツールが対象とする
ハードウェアを特定する目的でのみ使用しています。メーカーのコード・ブランド・
ファームウェアはここでは一切配布しません。

---

## 最初に読んでください

**このツールで生成したイメージは対象機器のファームウェアを書き換えます。壊れる可能性があります。
そのリスクを全面的に引き受けられない場合は使わないでください。**

次の3点は同時に成り立っていて、3つとも理解する必要があります。

1. **ファームウェアは一切配布しません。ベンダーのものも、パッチ済みのものもです。**
   パッチ済みイメージは 99% 以上がベンダーのコードです。公式ファームウェアはあなた自身が
   用意し、このリポジトリはそれをあなたの手元でパッチ済みイメージに変換します。

2. **入手した公式ファームウェアのファイルは、あなたの復旧手段です。**
   保管してください。1年後にも手元にある場所へバックアップしてください。それを失った状態で
   書き込みに失敗した場合、このリポジトリにできることはありません。

3. **本体から吸い出せるかは機種によります。当てにしないでください。**
   XREAL Air（第1世代）については、純正 MCU アプリケーションの静的解析で
   **読み出し不可を確認済み**です。ホストがアドレスと長さを指定してアプリ領域や
   ブート領域を読み出せる message id は存在せず、ツール側でバックアップを取ることは
   原理的にできません。Air 2 / Air 2 Proは完全なファームウェア読み出しの可否を未確認で、
   本ツールはいずれの機種にもバックアップ機能を提供しません。

**XREAL Air（第1世代）をBeam ProのNebulaで使う場合、書き込み後に
Beam Proを再起動してください。**
詳細は[XREAL純正アプリについて](#xreal純正アプリについて)を参照してください。

ベンダーのファームウェアの提供・ホスティング・ミラー・入手方法の説明は行いません。
入手方法を尋ねる質問にも回答しません。ファームウェアのバイナリやダウンロードリンクを含む
Issue および Pull Request は削除します。

---

## 公式ファームウェアから変わること

対応しているのはXREAL Air（第1世代）、Air 2、Air 2 Pro、およびMOKIN UC6101B搭載ドックです。
XREAL Air系はいずれもDPブリッジとMCUを**対で更新**します。Air 2とAir 2 Proは公式イメージと
本キットの出力を共有します。

### XREAL Air（第1世代）

| 項目 | 公式ファームウェア | このビルド |
|---|---|---|
| native RGB | not RGBのOLED経路 | native 2DとFull-SBSをRGBで表示 |
| native解像度 | `1920x1080` | `1920x1080@60`が既定。mode 1は`1920x1080`だけを60 / 71.928 / 72 / 90 / 95.904 / 96 / 120 Hzで提示。`1920x1200`は`display.py 11`で同じ7種のリフレッシュから選択可能（`1920x1080@120`がpreferred）。固定72 Hzモード（`display.py 5`）も`1920x1200`を持ち、固定90 Hzモードは`1920x1080`のみ |
| 720p | EDIDで提示しない | mode 1でtrue `1280x720@60`を広告し、公式YCbCr scaler経路でパネル全面へ拡大。固定72 / 90 / 120 Hzモードでは広告しない |
| Full-SBS | `3840x1080` @ 60 / 72 Hz。90 Hzモードはあるが、帯域不足で正常動作しない | mode 3は`3840x1080@60`が既定で、`3840x1080`と`3840x1200`を60 / 71.928 / 72 / 90 / 95.904 / 96 / 120 Hzで選択可能（95.904 Hzは23.976 fpsの4倍、47.952 fpsの2倍）。mode 4 / 9は72 / 90 Hz固定で、mode 4は`3840x1080`のみ。すべて実機で確認済み |
| USBデータなしの音声 | 手動切替または対応Adapter通知 | 約5秒後にLPCM対応EDIDを再公告し、保存音量でDP音声へ自動切替（暗転あり） |
| 給電維持HDMI抜き差し | 変換器によって映像が復帰しない場合がある | 一時的な表示乱れの後、数秒で映像を自動復旧 |
| 消費電力 | 同一timing・最低輝度（設定値0）での基準 | 約0.18–0.19 W増（+13–16%） |

モード別の広告内容、タイミング、音声切替などの実装詳細は
[`xreal/air/docs/design.md`](xreal/air/docs/design.md)、実機結果は
[`xreal/air/docs/verification.md`](xreal/air/docs/verification.md)を参照してください。
自動DP音声とHDMI抜き差し復旧は実機試験した変換器での結果で、すべての変換器との互換性は
保証しません。またNVIDIAでpreferredより小さい解像度を真の線上信号として出すには、EDID構成
ごとにdisplay scalingを「なし」に設定する必要があります。

### XREAL Air 2 / Air 2 Pro

| 項目 | 公式ファームウェア | このビルド |
|---|---|---|
| native RGB | not RGBのOLED経路 | native 2DとFull-SBSをRGBで表示 |
| native解像度 | `1920x1080` | パネル自体が1080pのため`1920x1080`のまま |
| 720p | EDIDで提示しない | mode 1でtrue `1280x720@60`を広告し、公式YCbCr scaler経路でパネル全面へ拡大。固定72 / 90 / 120 Hzモードでは広告しない |
| Full-SBS | `3840x1080` @ 60 / 72 Hz。90 Hzモードはあるが、帯域不足で正常動作しない | `3840x1080` @ 60 / 72 / 90 Hz。90 Hzも正常動作 |
| 2Dリフレッシュ | 60 / 90 / 120 Hz（mode 1） | mode 1に71.928 / 72 / 95.904 / 96 Hzを追加（実機未確認） |
| 3Dリフレッシュ | 60 Hz（mode 3） | mode 3に71.928 / 72 / 90 / 95.904 / 96 / 120 Hzを追加。既定は60 Hzのまま（実機未確認） |
| USBデータなしの音声 | 手動切替または対応Adapter通知 | 約5秒後にLPCM対応EDIDを再公告し、保存音量でDP音声へ自動切替（暗転あり） |
| 給電維持HDMI抜き差し | 変換器によって映像が復帰しない場合がある | 復旧処理を追加。Air 2 Pro実機では一時的な表示乱れの後、数秒で自動復旧 |
| 消費電力 | 同一timing・最低輝度（設定値0）での基準 | Air 2実測で約0.17–0.18 W増（約+14%）。Air 2 Proは未測定 |

Air 2 / Air 2 Pro共通設計は[`xreal/air2/docs/design.md`](xreal/air2/docs/design.md)、
実機確認範囲は[`xreal/air2/docs/verification.md`](xreal/air2/docs/verification.md)にあります。音声と
hotplugの互換性は実機試験したHDMI変換器の範囲です。給電維持HDMI抜き差しのend-to-end確認は
Air 2 Proで行い、Air 2では未確認です。

両表の消費電力は、Airでは`1920x1080@90`、Air 2では`1920x1080@60`をidentity出力し、
最低輝度（設定値0）で全面black / whiteを表示したときのグラス全体のUSB入力電力です。内部回路単体の測定値ではありません。
native RGB化を含むこのビルドのトレードオフとして、公式より消費電力が増えます。増加した入力電力の
大部分は最終的に熱になるため、同じ使用条件では発熱も増えると想定されます。ただし、表面温度や
内部温度の上昇量は直接測定していません。

### native RGB化の見え方

公式ファームウェアにはYCbCrと名付けられたパネル経路がありますが、内部のsubsamplingまでは
確定していません。ここでは詳細を推定せず**not RGB**と表記します。このキットはnative 2Dと
Full-SBSをRGB888のままOLEDへ送り、not RGBへの変換を避けます。

| このビルド：native RGB | 公式ファームウェア：not RGB |
|---|---|
| ![滑らかなnative RGBグラデーション](docs/assets/gradient-rgb.png) | ![斜めに鱗状の階調境界が見えるnot RGBグラデーション](docs/assets/gradient-yuv.png) |

画像は見え方の違いを示す模式図で、パネルを撮影したものではありません。緩やかな色
グラデーションでは斜めに連なる階調境界が減り、より滑らかに見えます。

### MOKIN UC6101B搭載ドック

| 項目 | 公式ファームウェア | このビルド |
|---|---|---|
| Switch 2システムバージョン21.x | TVモードへ移行しない | 従来版でTVモード、USB-C上のDisplayPort映像の2台同時出力を実機確認 |
| Nintendo VDM | 未認識commandを無応答で破棄 | 種別`0x20`の応答と状態リセット時パルスを追加 |
| 23.0の純正ドックアップデートへの追従 | コマンド`0x02`への応答値`0003005F` | `0003006E`へ変更。23.0で変更後の起動を確認 |
| VRR | 未確認 | **実動作未確認**。外部ディスプレイVRR設定の有効化のみ確認 |
| 充電・復帰 | 基準 | 従来版で15 V / 2.6 A契約とスリープ復帰を実機確認 |

この更新はドック応答値の変更であり、VRR実装の追加ではありません。応答値の変更がVRR設定の
可否に影響したかも未確認です。

このビルダーはIntel HEXを生成するだけで、書き込み機能は含みません。変更内容は
[`peripherals/mokin/uc6101b/docs/design.md`](peripherals/mokin/uc6101b/docs/design.md)、実機確認範囲は
[`peripherals/mokin/uc6101b/docs/verification.md`](peripherals/mokin/uc6101b/docs/verification.md)を参照してください。

---

## 書き込み前の準備

### 1. 機種と公式ファイルを確認する

ビルダーが受け付ける公式入力と、生成する固定出力は次のとおりです。ハッシュはファイルの
入手先を示すものではなく、手元のファイルが検証済みの基準と同一か確認するためのものです。

| 機種 | 対象 | 公式ファイル | 公式入力SHA-256 | 出力SHA-256 |
|---|---|---|---|---|
| Air（第1世代） | DP | `firmware/1140` | `66A28C7BE1842D6837C68A5586CB0465099787F421427BE0CBE9691C858837DA` | `E642426F9FEA716D253817E91FA3ED78C520421B70BC185DCDAA5381F6B6DA87` |
| Air（第1世代） | MCU | `firmware/07.1.02.387_20240428.bin` | `B1784C6D618D3CF6F03D77A93442C3267A425CB2BE415E8912539E165645A3E7` | `BF9BF1D76425B347C582463BAB98BEFD1406C662A4E409090D94EA1EEE94E211` |
| Air 2 / Air 2 Pro | DP | `firmware/air2/1140` | `350BACE369A83823D8EF867AE04AD07CF64D724C10EC7CEECFB83861AC9672F3` | `B95CC419AFC45D7D140422E160A8C53EEAB21720B7608DDBD63D67E204E83132` |
| Air 2 / Air 2 Pro | MCU | `firmware/air2/09.1.00.180_20240507.bin` | `C07633E97215346468A18F5306A10F800388A80CCD7DCFE800D468F4AB1BFD49` | `2B2877740AFB5431158E5082EF0499FDB1C9FA9DACEDB0EF8597E7347D45D3FD` |
| MOKIN UC6101B | Intel HEX | `firmware/peripherals/mokin/uc6101b/XL_UC6101B_LT8712SX_Cto2DP+PD_V000612__20250724_CKS_0x1152B5C_WithPDtoC.HEX` | `BE3C7FD831B7D3C1C6D822D70C72EACF2DA21958E03C6448A9857DB6D762AA7D` | `AD718ED4B90948414EA24D3D1FAD77CE16493BF343B283B8FD76E212737FE108` |

公式ファイルは上表の場所へ置き、別の安全な場所にもバックアップしてください。`firmware/`は
gitignoreされており、中身がこのリポジトリへコミットされることはありません。

### 2. Pythonと依存パッケージを用意する

Python 3.10以降を使います。ビルダーは標準ライブラリだけで動きます。書き込み、表示モード操作、
VSYNC、レジスタ診断などUSB HIDを使うツールには`hidapi`が必要です。

```bash
pip install -r requirements.txt
```

PyPIには`import hid`を提供する別パッケージもあります。必要なのはコンパイル済みbindingを含む
`hidapi`です。別の`hid`パッケージを同時に入れないでください。

### 3. 対応OSとUSB接続を確認する

実機書き込みを検証したOSはWindowsです。純粋なPythonのビルダーはLinux / macOSでも動きます。
HIDツールも動作する見込みですが未検証です。Windows専用の表示診断もあります。

| 処理 | Windows | Linux / macOS |
|---|---|---|
| DP / MCUイメージのビルド | 対応 | 対応 |
| UC6101B Intel HEXのビルド | 対応 | 対応 |
| DP / MCUの書き込み | 対応・実機確認済み | 未検証 |
| HID表示・レジスタ診断 | 対応 | 未検証 |
| EDID取得、Windows線上信号の確認 | 対応 | 非対応 |

`xreal/display.py --probe`はWindows専用の`edid_dump.py`を呼ぶため、Linux / macOSでは使えません。
通常のモード取得・切替はHID表示ツールとして未検証です。

書き込み時は対象グラスをPCへ直接USB接続し、他のXREAL / Nreal HID機器を外してください。
Linuxではrootを使うか、次のudev ruleなどで`hidraw`へのアクセスを許可します。

```text
# /etc/udev/rules.d/70-xreal.rules
SUBSYSTEM=="hidraw", ATTRS{idVendor}=="3318", MODE="0666"
```

---

## スクリプトの役割

### イメージを作る

| スクリプト | 対象 | ハードウェアへの書き込み |
|---|---|---|
| `xreal/air/build_dp.py` | Air（第1世代）のDPイメージ | しない |
| `xreal/air/build_mcu.py` | Air（第1世代）のMCUイメージ | しない |
| `xreal/air2/build_dp.py` | Air 2 / Air 2 Pro共通DPイメージ | しない |
| `xreal/air2/build_mcu.py` | Air 2 / Air 2 Pro共通MCUイメージ | しない |
| `peripherals/mokin/uc6101b/build.py` | UC6101B Intel HEX | しない |

各ビルダーは公式入力のSHA、全パッチ位置のbefore byte、生成後のSHA、機器固有のCRCまたは
checksum、変更範囲を検査します。想定外の入力や結果は拒否し、`--force`はありません。

### XREAL Air系のイメージを書き込む

| スクリプト | 役割 | 書き込み条件 |
|---|---|---|
| `xreal/dp_flash.py` | DPブリッジの確認・書き込み・純正復旧 | `--flash`を付けた場合だけ送信 |
| `xreal/mcu_flash.py` | MCUの検証・書き込み・純正復旧 | `--flash`を付けた場合だけ送信 |

両ツールは接続中のUSB PIDと機種、既知イメージの正確なSHA、project code、コンテナ検査、
対応する純正復旧ファイルを照合します。Air 2とAir 2 Proはproject codeを共有しますが、USB PIDは
別々に確認します。判定を無効化するオプションはありません。

### 状態を確認する

| スクリプト | 内容 | 純正ファームウェア |
|---|---|---|
| `common/display_signal.py` | Windowsのデスクトップ解像度と線上信号を分けて表示 | 使用可 |
| `xreal/edid_dump.py` | ホストが受け取ったEDIDを取得・デコード | 使用可 |
| `xreal/display.py` | Air系の論理表示モードを取得・切替 | 使用可 |
| `xreal/vsync.py` | パネルVSYNCを実測 | 使用可 |
| `xreal/dpreg.py` | DPブリッジのレジスタを読む | 本キットのMCUが必要 |
| `xreal/panelreg.py` | パネルレジスタを読み書きする | 本キットのMCUが必要 |

`display.py`はモード切替時にHPDをトグルするため数秒暗転します。`panelreg.py`の書き込み先は
パネルのRAMで、電源を入れ直すと元へ戻ります。

---

## MOKIN UC6101Bイメージを作る

```bash
python peripherals/mokin/uc6101b/build.py \
  --src firmware/peripherals/mokin/uc6101b/XL_UC6101B_LT8712SX_Cto2DP+PD_V000612__20250724_CKS_0x1152B5C_WithPDtoC.HEX \
  --out uc6101b-switch2.hex
```

この処理はハードウェアへアクセスしません。書き込み前に出力SHAが準備表と一致することを確認し、
公式イメージを復旧用に保管してください。詳しい使い方と書き込み時の注意は
[`peripherals/mokin/uc6101b/README.md`](peripherals/mokin/uc6101b/README.md)にあります。

---

## XREAL Air系のビルドから書き込みまで

DPとMCUは必ず同じ機種向けの組を使ってください。以下はリポジトリのルートで実行します。

### 1. パッチ済みイメージを生成する

Air（第1世代）：

```bash
python xreal/air/build_dp.py  --src firmware/1140                     --out air-dp.bin
python xreal/air/build_mcu.py --src firmware/07.1.02.387_20240428.bin --out air-mcu.bin
```

Air 2 / Air 2 Pro：

```bash
python xreal/air2/build_dp.py  --src firmware/air2/1140                         --out air2-dp.bin
python xreal/air2/build_mcu.py --src firmware/air2/09.1.00.180_20240507.bin     --out air2-mcu.bin
```

生成せず検証だけ行う場合は`--check-only`を使います。

```bash
python xreal/air/build_dp.py --src firmware/1140 --check-only
```

既に生成したファイルが決定論的な出力と完全一致するかは`--verify`で確認できます。

```bash
python xreal/air/build_dp.py --src firmware/1140 --verify air-dp.bin
```

### 2. 書き込み前にイメージを検査する

DPツールを引数なしで実行すると、接続中の機種と動作中のDP版数だけを読みます。何も書きません。

```bash
python xreal/dp_flash.py
```

生成したイメージも`--flash`なしで検査できます。

```bash
python xreal/dp_flash.py  --image air-dp.bin
python xreal/mcu_flash.py --image air-mcu.bin --verify-only
```

Air 2 / Air 2 Proではファイル名を`air2-dp.bin`、`air2-mcu.bin`へ読み替えてください。ここで表示される
機種、SHA、CRC、DP bank tagが準備表と一致しなければ書き込みへ進まないでください。

### 3. 機種ごとの順序で書き込む

#### Air（第1世代）：DP → MCU

```bash
python xreal/dp_flash.py  --image air-dp.bin  --flash
python xreal/mcu_flash.py --image air-mcu.bin --flash
```

#### Air 2 / Air 2 Pro：MCU → DP

```bash
python xreal/mcu_flash.py --image air2-mcu.bin --flash
python xreal/dp_flash.py  --image air2-dp.bin  --flash
```

`--flash`を付けた呼び出しだけが実際に送信します。転送中はケーブルを抜かず、PCをスリープさせないで
ください。DPはFINISH後に自分で再起動し、MCUはbootloader経由でAPPへ復帰するため、正常終了後の
抜き差しは不要です。

### 4. 書き込み後を確認する

もう一度`python xreal/dp_flash.py`を実行し、DP版数が`1140`であることを確認します。`1109`なら
fallbackへ落ちているため、[うまくいかなかったとき](#うまくいかなかったとき)を参照してください。

表示は普段使う解像度、リフレッシュ、Full-SBS、音声経路で確認してください。表示信号やEDIDを
記録する場合は前節の診断スクリプトを使います。コンテナの版数文字列は公式のままなので、
改造済みかどうかは生成SHAと手元の記録で管理してください。

---

## XREAL Air系を純正へ戻す

最初に保存した純正ファイルが準備表の場所に必要です。対応グラスだけを直接USB接続し、MCUを先、
DPを後の順に戻します。

```bash
python xreal/mcu_flash.py --restore --flash
python xreal/dp_flash.py  --restore --flash
```

純正復旧イメージのSHAと接続中のPIDも、通常の書き込みと同じ基準で検査されます。

---

## XREAL純正アプリについて

**Air（第1世代）用ビルドはNebula向けに、接続直後の2Dモードで1080pだけを提示します。Beam Pro 1台で、
差し直してもNebulaのAR空間が毎回起動することを確認しました。** 1200pも提示していた版では、Beam Proが自分で`1920x1200@90`を
モード10へ加え、AR空間は再起動直後の1回しか起動しませんでした。

Nebulaのようにグラスへ映像を出すアプリは、レンズの歪みを打ち消す補正をかけて描画します。
その補正データは1080p分しかありません。以前のAir用ビルドは1200pをpreferred timingにしていたため、
Beam Pro版Nebulaは起動画面から先へ進みませんでした。このビルドは純正と同じく、2Dモードで
`1920x1080`、3Dモードで`3840x1080`をpreferredにし、モード変更時の
二度目のリンク切断もなくしました。Nebulaが使うモード10と4は1080ラインだけを提示します。再起動しても動かない場合は純正へ戻してください。
通常の外部ディスプレイとして使う場合は問題ありません。

このビルドはコンテナヘッダの版数を変えないため、NebulaやBeam Proが自動的に純正へ戻すことも
ありません。

Air 2 / Air 2 Proはpreferred timingを`1920x1080`から変更せず、どちらもXREAL Beam Proで
通常動作することを実機確認済みです。

USBデータを運ばないHDMI変換経路では、自動DP音声の完全切替後にUSB複合デバイスが閉じます。
対象接続には最初からUSBデータ経路がないためHID制御はできません。USB対応ホストへつなぎ直すと
戻ります。

---

## なぜ生成結果を確認できるのか

ビルダーは単にパッチを当てるだけでなく、次を毎回検証します。

- 公式入力のSHA-256、project code、コンテナCRC
- ラベル付き変更レコードのbefore byteと変更範囲
- 決定論的な出力SHA-256、コンテナCRC、DP bank0 commit tag、変更バイト数
- 生成EDIDのchecksum、DTD / VIC、論理モードごとの広告内容
- Air DPの8051 helper全状態ベクタ、Air 2系DPのEDID / RGB profile contract
- MCU側の表示・復旧policy model
- UC6101BのIntel HEX record、Block 1 CRC-8、image checksum、変更アドレス集合

実機の詳細は各機種の`docs/verification.md`にあります。
共通仕様は[コンテナ形式](docs/container-format.md)と
[HIDプロトコル](docs/hid-protocol.md)を参照してください。

---

## XREAL Air系でうまくいかなかったとき

**別機種イメージを選んだ。** フラッシャーはUSB PIDと固定SHAの組が一致しなければ送信を拒否します。
判定を回避せず、接続中の機種とファイル名を確認してください。

**DPがfallbackイメージで起動した。** 症状はDP版数`1109`、モニタ名`nreal air`、60 Hz固定、
モード切替不能です。bank0が拒否されていますが復旧可能です。正常な対応DPイメージ、または
`--restore`で純正DPを書き直してください。

**MCU APPが起動しない。** USBの接続と切断を繰り返す場合は、ボタンを保持しながらUSB接続して
bootloaderへ入り、保存した純正MCUを`--restore --flash`で戻してください。

**転送が中断した、FINISHが異常statusを返した。** 同じ電源状態で再試行せず、一度抜き差しして
MCUをリセットしてからやり直してください。正常に完了した場合は抜き差し不要です。

---

## リポジトリ構成

```text
xreal/          XREAL Air系のHID、書き込み、診断ツール
  air/          Air（第1世代）のビルダーと設計・検証文書
  air2/         Air 2 / Air 2 Pro共通のビルダーと設計・検証文書
peripherals/    ドック、変換器など周辺機器のビルダーと設計・検証文書
common/         機種非依存の表示診断
docs/           コンテナ形式、HIDプロトコル、共通資料
firmware/       利用者が用意した公式ファイルの置き場所（gitignore）
```

表にない機種とファームウェア版は対象外です。似た型番や同じVIDを持つ別系統の機種へ流用しないでください。

---

## ライセンス

本リポジトリのコードとドキュメントは[Apache License 2.0](LICENSE)の下で提供されます。

このライセンスは、ツールが操作対象とするベンダーのファームウェアには及びません。当該
ファームウェアは権利者に帰属し、いかなる形でも本リポジトリには含まれていません。

---

## コントリビュート

対応機種でのバグ報告と実機検証結果、および検証可能な新機種対応を歓迎します。とくに未検証の
OS・ホスト環境からの報告と、各機種の`docs/verification.md`と違う値が出たケースは貴重です。

**ファームウェアのバイナリ、ダウンロードリンク、およびそれらを求める投稿はしないでください。**
該当するIssueやコメントは議論なく削除します。

詳細は[CONTRIBUTING.md](CONTRIBUTING.md)を参照してください。
