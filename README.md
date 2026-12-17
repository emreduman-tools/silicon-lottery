# Silicon Lottery - per-core voltage check for AMD Ryzen CPUs (Curve Optimizer helper)

*Türkçe: [README.tr.md](README.tr.md)*

Every CPU is a little different. Inside one processor, some cores need less voltage than others to run at the same speed. This small Windows tool measures that, core by core, and shows you which of your cores are the best and which is the weakest.

It is **read-only**: it only reads sensor values and runs a normal single-core load for a few seconds per core. It changes no BIOS, drivher or Windows setting.

> **Beta.** Early research project, shared for testing. **AMD Ryzen is the supported path. Intel support is experimental and has not been tested on real Intel hardware yet: if you have an Intel CPU, we would especially like your result and feedback.** On Ryzen the method is reproducible on Ryzen 5 5600X, weaker on 5700X3D, first data on 7600X, and **not verified yet** against real overclocking/undervolting headroom. See [Limits](#limits).

## Download

**[Download SiliconLottery.exe (v0.4.2-beta)](https://github.com/emreduman-tools/silicon-lottery/releases/tag/v0.4.2-beta)**. On that page, scroll to *Assets* and click `SiliconLottery.exe` (about 20 MB). No installer, no account needed. Windows SmartScreen may warn because the .exe is not code-signed yet: click *More info > Run anyway*, or first compare the SHA-256 (see Troubleshooting below). The source code is published here for inspection.

## How it works

1. The tool pins a short single-thread load to one core at a time (core 0, 1, 2, ... then again in reverse order).
2. While a core is loaded, it records the peak core voltage that the processor requests, using AMD's official *Ryzen Master Monitoring SDK* (Ryzen), or HWiNFO's sensor readings (Intel, experimental; also available for Ryzen).
3. A core that runs at the same frequency with a **lower voltage** is a better core ("factory quality ranking"). This is *not* a stability limit and says nothing about how far you can overclock.
4. Every core is measured twice. The difference between the two runs is the measurement noise. If the differences between cores are much larger than the noise, the ranking is reliable. The tool tells you which case you are in.

## What you need

- Windows 10 or 11, an AMD Ryzen processor (desktop), or an Intel processor (experimental).
- Administrator rights (the tool asks Windows for permission itself).
- For Ryzen: the free **AMD Ryzen Master Monitoring SDK** from AMD: <https://www.amd.com/en/developer/ryzen-master-monitoring-sdk.html>. The tool opens this page and explains the steps if the SDK is missing. We cannot include the SDK; you install it yourself and accept AMD's licence.
- For Intel (experimental): the free **HWiNFO** with *Shared Memory Support* switched on and the sensors window running. HWiNFO must stay open during the measurement; the tool explains the steps.

## How to use

1. Copy `SiliconLottery.exe` to your **Desktop** (do not run it from inside a ZIP).
2. Close games, browsers, Discord and Ryzen Master. Close HWiNFO too, unless you measure through HWiNFO (Intel), where it must stay open.
3. Double-click the .exe, say **Yes** to the Windows administrator prompt.
4. Pick your language, answer the quick questions (or just press Enter).
5. Wait without touching the computer: about 6 minutes, longer (up to 15 or so) if the tool re-tests cores whose first result looked unstable.
6. Read your result. Sending it to us is optional (see Privacy).

## Reading the result

```
 Core      Rating   Voltage    vs. median
 0         [#####]   1.270 V    -42 mV
 2         [#####]   1.285 V    -27 mV
 ...
 5         [#....]   1.355 V    +44 mV
```

- Cores are listed best to weakest. `[#####]` is the best and `[#....]` the weakest **among the cores of your own processor**. The core ratings do not compare you with other CPUs. If you share your result, the tool also shows a community percentile (how your chip compares with other chips of the same model and the same Curve Optimizer setting) once at least 10 different chips are in your group; until then it tells you how many chips your group has so far.
- *Reliability* says how much to trust the order. LOW means the differences are close to the noise.
- If the tool warns that the system was not idle at the start, close background programs and run it again.

## Privacy

Sending is optional. In the window version the "Share result anonymously" switch is **on by default** on the start screen and you can switch it off before you begin; in the text version the default answer is "No". If sharing is on, the tool sends:

- processor, motherboard and BIOS name, RAM size, type and speed,
- your answers about Curve Optimizer and PBO, and the nickname you typed,
- per-core voltage and frequency measurements, Windows core class, program version,
- a random submission ID and a random ID of this installation (stored in `kurulum_id.txt` in the results folder; it links measurements from the same computer, and a new one is created if you delete the file).

It does **not** send your name, serial numbers, Windows user name or computer name. While connecting, your IP address is technically visible to the receiving server. Please do not use your real name as nickname.

The data is received in a private Google Sheet and used only to study core quality across processors. Aggregated statistics may be published; individual rows will not be. Submissions are kept indefinitely (no fixed retention period) unless you ask for yours to be deleted, as described below.

To have your submission deleted, send us your submission ID (shown on screen after sending). Contact: open an issue on this project's GitHub page and write only the submission ID (no personal data).

## Troubleshooting

| Problem | What to do |
|---|---|
| Windows SmartScreen / antivirus warns about the .exe | The .exe is not code-signed (yet). Click *More info > Run anyway*, or compare the SHA-256 below, or build it yourself from source. |
| SDK installer says "Access Denied" | Right-click the installer > *Run as administrator*. |
| "AMD's measurement program closed immediately" | Your processor is probably not supported by the AMD SDK (especially Ryzen 1000/2000). You can still send this information. |
| Results saved under a Temp folder | You ran the .exe from inside a ZIP. Copy it to the Desktop first. |
| "System did not look idle" warning, or "re-testing" many cores | Background programs (games, browsers, video) disturb the measurement. Close them, wait a minute, run again. |
| Upload fails (no internet / blocked) | A copy of the result file is placed on your Desktop; you can send it to us by hand. |

## Limits

- Tested only on single-CCD Zen 3 (5600X, 5700X3D) and one Zen 4 result (7600X). Other models are marked "experimental".
- On low-voltage-spread processors (5700X3D) only the best two cores could be identified reliably.
- The ranking is voltage based. We have **not yet tested** whether it predicts real overclocking or undervolting results.
- Ryzen 1000/2000 are probably not supported by AMD's SDK.
- Intel support is experimental (HWiNFO based) and has only been tested with synthetic data, not on real Intel hardware yet.
- Results from a busy computer are not reliable. The tool warns you, but it cannot clean your system for you.
- The community percentile ("how lucky is my chip compared to others") only appears if you share your result and at least 10 different chips with the same CPU model and Curve Optimizer setting have been shared. Until then you get the ranking of your own cores and the number of chips in your group so far.

## Build from source

For your own personal, non-commercial use only (see `LICENSE`).

```
python -m pip install pyinstaller
build_exe.bat
```

`build_exe.bat` creates `dist\SiliconLottery.exe` and prints its SHA-256. Official beta release hash: `7db7ad49ddeec4af1549f15949943bfbe5fe3727dbf9021e691c163e5754f017`

The measurement logic is in `ryzen_cekirdek_deney.py` (it can be used on its own); `silikon_piyango.py` is the friendly wrapper (languages, result screen, upload).

## Disclaimer

This is an independent hobby project. It is not related to Silicon Lottery, the US company that sold pre-binned CPUs and closed in 2021; "silicon lottery" is just the common enthusiast term for chip-to-chip quality variation. Not affiliated with or endorsed by AMD. "AMD", "Ryzen" and "Ryzen Master" are trademarks of Advanced Micro Devices, Inc. "Intel" is a trademark of Intel Corporation; HWiNFO is a product of its respective author. The tool is provided as is, without warranty. Licence: all rights reserved, see the `LICENSE` file. Free to use for personal, non-commercial purposes; copying, modification, redistribution and commercial use need written permission. The source is published for inspection only (it is not open source). Third-party components bundled in the .exe and their licences: see `THIRD_PARTY_NOTICES.md`.
