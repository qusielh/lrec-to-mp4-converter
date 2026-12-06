# L2M

**L2M turns Linktivity `.lrec` lecture recordings into normal MP4 files.**

It is a free Windows app for students at the Syrian Virtual University (SVU)
who want to keep, review, and share recorded lectures without depending on the
old Linktivity player. It works offline, has no account or activation, and
processes recordings on your own computer.

<p align="center">
  <img src="assets/screenshot.png" alt="L2M ready to convert two recordings in English" width="820">
</p>

<p align="center">
  <img src="assets/screenshot-ar.png" alt="L2M interface in Arabic" width="400">
  <img src="assets/screenshot-progress.png" alt="L2M converting a lecture with progress and log" width="400">
</p>

## Why L2M exists

SVU lectures often arrive as `.lrec` files. They play inside an old
Linktivity/Collaboration Player, which is inconvenient when you want to study
on a phone, skip around in a normal video player, or keep an archive that will
still open years from now.

Screen-recording the player works, but it is slow, captures notifications and
window borders, and depends on your recording setup. L2M reads the archive
directly, rebuilds the screen changes and the voice, and exports a clean MP4
with the original timing. The result plays in any normal video player.

## What it does

- Converts one or many `.lrec` files in a single run.
- Rebuilds the original screen frames and their timing.
- Decodes the voice track and keeps simultaneous speakers mixed together.
- Follows the recorder's own audio timing, so real pauses stay real.
- Exports a matching chat log next to each MP4 when the recording contains one.
- Remembers the last folders and language.
- Has a bilingual Arabic/English interface, including right-to-left layout.

## Install

1. Download the latest `L2M_Setup.exe` from the
   [Releases page](https://github.com/qusielh/lrec-to-mp4-converter/releases).
2. Run the installer. If WebView2 is missing, the installer offers to open
   Microsoft's download page.
3. Open **L2M** from the Start menu or the desktop shortcut.

The app does not require Python. WebView2 is included with most Windows 10 and
Windows 11 systems.

## Use

1. Click **Add files** and choose one or more `.lrec` recordings.
2. Rename the output files if you want; the `.mp4` extension is added
   automatically.
3. Click **Convert to MP4**.
4. The finished files are written next to the source recordings, or in the last
   output folder you used. Use the folder icon next to **Open folder** to choose
   a different destination.

Existing MP4 or text files are never replaced. If a name is already taken, L2M
adds `_2`, `_3`, and so on. The log at the bottom shows what the engine is doing
and reports any file that could not be converted.

## Performance and quality

On the audit laptop (Intel i7-6700HQ, 4 cores / 8 threads, 16 GB RAM, Windows
10), a 53-minute lecture converted in about **2 minutes 40 seconds** measured
across the four conversion phases. The same session took about 4 minutes before
this release, and peak memory fell from roughly 626 MB to 256 MB. The
improvement came from writing screen frames in a smaller lossless form,
mixing audio with less memory, and releasing screen data before the audio
stage, not from lowering the video quality.

Most of the remaining time is H.264 encoding. The encoder is deliberately kept
at a quality level that keeps lecture text readable; a faster preset would make
the progress bar move sooner and the slides look worse. The MP4 uses H.264
video and AAC audio at settings that play on ordinary phones, TVs, and PCs.

## What is coming, and why it takes time

The next improvements are audio clarity and video smoothness. Both are harder
than they sound for a one-hour lecture.

A 60-minute recording contains about 28.8 million audio samples and thousands
of voice packets. Any enhancement has to be applied packet by packet, checked
for clipping and artifacts, and kept in sync with the screen. Video is stored
as screen changes, roughly 1.2 per second in the reference lecture, so
smoothing means reconstructing motion between sparse frames rather than
filtering a normal camera video. It must preserve text sharpness and the
original timing; a filter that blurs a one-pixel letter stroke makes a lecture
harder to study.

The app also has to work on the machines students actually use. Hardware
encoders and filters behave differently across Intel, AMD, and NVIDIA systems,
and older laptops have only two to four cores. A feature that looks good on a
fast desktop can stutter or produce different quality on a low-end laptop.
That is why audio and video enhancements are tested on several devices, with
listening and viewing checks, before they become default behavior. The current
release keeps the original audio and video intact. Improvements will ship when
they are proven to preserve legibility, loudness, and sync.

The detailed plan, including the deferred speech-aware gap test, is in
[`docs/ROADMAP.md`](docs/ROADMAP.md).

## Privacy

Recordings are processed locally. They are not uploaded anywhere. The app has
no telemetry, no account, and no usage limit. The only network action is the
optional support or GitHub link you choose to open.

## Build from source

Requirements:

- Windows 10 or later
- Python 3.13
- [Inno Setup](https://jrsoftware.org/isinfo.php) for the installer
- `ffmpeg.exe` and `tsdecode.exe` in `bin/` (not committed; add them before
  building)

```powershell
python -m pip install -r requirements.txt
python -m PyInstaller --clean --noconfirm L2M.spec
& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\L2M.iss
```

The desktop shell is `l2m_ui.py`; the conversion engine is `l2m_engine.py`; the
interface lives in `ui/`. The installer output is
`dist\installer\L2M_Setup.exe`.

For a command-line conversion:

```powershell
python l2m_cli.py recording.lrec recording.mp4
```

## Tests

```powershell
python -m unittest discover -s tests -v
```

The suite covers parser limits, filename and collision handling, chat-log
exclusivity, the audio gap schedule, and indexed PNG output. It does not need a
real recording, ffmpeg, or a network connection. Real-sample checks are
documented in [`docs/AUDIT.md`](docs/AUDIT.md) and
[`docs/PERFORMANCE.md`](docs/PERFORMANCE.md).

## Project layout

```text
l2m_ui.py          desktop shell and Python/JS bridge
l2m_cli.py         command-line converter
l2m_engine.py      .lrec parser, frame reconstruction, audio decode, MP4 mux
ui/                HTML/CSS/JS interface
installer/         Inno Setup script
assets/            icon and screenshots
bin/               ffmpeg and TrueSpeech decoder (not committed)
tests/             regression suite
docs/              architecture, decisions, performance, audit, roadmap
```

## License

L2M is source-available under the
[PolyForm Noncommercial License 1.0.0](LICENSE). You may use, study, modify, and
share it for noncommercial purposes. Commercial redistribution, resale, or
bundling into a paid product requires a separate license. Institutional
deployment and support can be arranged through the project page.

The bundled ffmpeg and TrueSpeech decoder remain under their own licenses. See
the files you place in `bin/` and their upstream projects for details.

The Cairo font files in `ui/fonts/` are licensed under the SIL Open Font
License 1.1.

## Links

- [Repository](https://github.com/qusielh/lrec-to-mp4-converter)
- [Latest release](https://github.com/qusielh/lrec-to-mp4-converter/releases/latest)
- [Issues](https://github.com/qusielh/lrec-to-mp4-converter/issues)
- [Documentation index](docs/INDEX.md)
