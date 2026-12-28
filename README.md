# L2M

**1.3.0** — an unofficial Windows desktop app that turns Linktivity `.lrec` lecture recordings into ordinary MP4 files.

It replaces the old Linktivity/Collaboration Player workflow with a local Python and WebView2 app. Add one or more recordings, click Convert, and L2M reads each `.lrec` archive directly, rebuilds its screen changes and voice track, and writes a normal MP4 with the original timing. It works offline, needs no account or activation, runs in English or Arabic, and never modifies the source recording.

This project is unofficial and is not affiliated with, endorsed by, or connected to Linktivity or the Syrian Virtual University. Reports with the app version, what happened, and any error shown in the activity log are welcome in [Issues](https://github.com/qusielh/lrec-to-mp4-converter/issues).

## Screenshots

| English | العربية |
| --- | --- |
| ![L2M ready to convert two recordings in English](assets/screenshot.png) | ![L2M ready to convert two recordings in Arabic](assets/screenshot-ar.png) |
| ![L2M converting a lecture: stage pipeline lit, progress bar, and color-coded activity log](assets/screenshot-progress.png) | ![L2M converting a lecture in Arabic: stage pipeline lit, progress bar, and color-coded activity log](assets/screenshot-progress-ar.png) |

Shown at the default 984×741 window size with synthetic test recordings. The interface stays left-to-right in both languages; Arabic text runs right-to-left inside it.

## Download

Download only from this repository's [releases page](https://github.com/qusielh/lrec-to-mp4-converter/releases/latest). The latest release has two downloads and a checksum file:

- `L2M_Setup.exe` — recommended. Per-user install (no administrator prompt by default), Start Menu shortcut, optional desktop shortcut, and an uninstaller. If the Microsoft WebView2 Runtime is missing, it offers to open Microsoft's download page.
- `L2M.exe` — standalone. One file with the engine, interface, ffmpeg, and the TrueSpeech decoder inside; run it from any folder with no installation. Prefer the installer if WebView2 may be missing.
- `SHA256SUMS.txt` — compare it after download. The checksum proves that a download matches the published asset; it does not prove that the program is harmless.

Earlier releases stay published, so 1.2.2 remains available if a newer build misbehaves.

Windows 10 or 11 x64 and the Microsoft WebView2 Runtime are required. WebView2 is already present on most Windows 10 and Windows 11 systems. Current builds are unsigned, so SmartScreen may warn on first run. There is no in-app updater; check the releases page for new versions.

## Why it exists

SVU lectures often arrive as `.lrec` files. They play only inside an old Linktivity/Collaboration Player, which is inconvenient when you want to study on a phone, skip around in a normal video player, or keep an archive that will still open years from now.

Screen-recording the player works, but it is slow, captures notifications and window borders, and depends on your recording setup. L2M reads the archive directly and exports a clean MP4 with the original timing. It pairs with [SVU Sessions Launcher](https://github.com/qusielh/svu-sessions-launcher), which downloads recordings as `.lrec` files; L2M converts those files into video any device can play.

## What it does

- Converts one or many `.lrec` files in a single run.
- Rebuilds each screen change as a frame and keeps the original timestamp of every change.
- Decodes the TrueSpeech voice track and mixes simultaneous speakers into one track.
- Follows the recorder's own audio timing: gaps under 400 ms are joined and gaps of 400 ms or more are preserved, so real pauses stay real.
- Writes a matching `.txt` chat log next to each MP4, with the session's messages or an explicit no-messages note.
- Lights up a four-stage pipeline — Read, Frames, Audio, Encode — as each file moves through conversion, with a color-coded activity log beneath it.
- Never overwrites an existing MP4 or text file. Taken names get `_2`, `_3`, and so on.
- Stops cleanly: **Stop** or closing the window cancels ffmpeg, removes the partial file, and deletes the temporary work folder.
- Remembers the last output folder and language.
- Speaks English and Arabic with live switching. The layout stays left-to-right in both languages while Arabic text is laid out right-to-left.
- Leaves the source `.lrec` files untouched.
- Is open source under the MIT License.

## Use

1. Click **+ Add files** and choose one or more `.lrec` recordings.
2. Rename any output file if you want; the `.mp4` extension is added automatically.
3. Choose where the files go. By default they are written next to the source recordings, or in the last output folder you used. Use the folder icon next to **Open folder** to pick a different destination; **Open folder** opens the current one.
4. Click **Convert to MP4**. The stage pipeline and activity log show what the engine is doing, and the progress bar tracks the current file. **Stop** cancels the run.
5. When the run finishes, the status shows **All done**, and the MP4 and `.txt` files are in the output folder.

The log reports each file that could not be converted and why. A recording can be converted again at any time; existing outputs are never replaced.

## Scope and limits

Deliberate scope decisions, not missing pieces of the conversion flow:

- **`.lrec` conversion only.** L2M is not a player and does not download recordings. Use SVU Sessions Launcher or the university portal to obtain the `.lrec` files.
- **Screen changes, not camera video.** The MP4 follows the recording's sparse screen-change timeline instead of inventing 30 fps motion. It plays in ordinary players, phones, TVs, and editors.
- **Original voice, not restored voice.** Audio is decoded from the recording's TrueSpeech stream and placed on the recorder's timeline. L2M does not apply noise removal, loudness boosts, or speech synthesis; planned audio work is gated in [docs/ROADMAP.md](docs/ROADMAP.md).
- **H.264 and AAC.** Video uses `libx264` at `veryfast`, CRF 20, High profile, level 4.1, `yuv420p`; audio uses AAC at 128 kbit/s, 48 kHz mono. A silent recording gets a video-only MP4.
- **Windows 10 or 11 x64.** There is no Linux, macOS, or 32-bit build.
- **No code signing and no auto-update.** Builds are unsigned, and updates are a manual download from the releases page.
- **Not byte-identical between runs.** Two encodes of the same recording can differ by about 60 bytes in the MP4 container; decoded video frames and audio match. This is recorded in [docs/PERFORMANCE.md](docs/PERFORMANCE.md).
- **Damaged or unreadable recordings are rejected.** Truncated, corrupt, hostile, or frame-less files fail with a clear message in the log instead of producing a broken video. Files are parsed with explicit limits.

## Performance and quality

On the audit laptop (Intel i7-6700HQ, 4 cores / 8 threads, 16 GB RAM, Windows 10), a 53-minute, 13 MB lecture converted in about **2 minutes 40 seconds** (159.28 s end to end; 158.46 s summed across the four phases). It produced a 56 MB MP4 from 3,795 screen frames, and peak memory was about **256 MB**. Before the 1.2.2 optimizations the same session took about 4 minutes and peaked near 626 MB. The gains came from writing screen frames in a smaller lossless form, mixing audio with less memory, and releasing screen data before the audio stage — not from lowering quality.

Most of the remaining time is H.264 encoding (137.7 s of the 158.5 s phase total). The encoder is deliberately kept at a quality level that keeps lecture text readable; a faster preset would make the progress bar move sooner and the slides look worse. The MP4 uses H.264 video and AAC audio at settings that play on ordinary phones, TVs, and PCs.

The next improvements under study are audio clarity and video smoothness. Both are hard to do without hurting a lecture: a 60-minute recording has about 28.8 million audio samples and thousands of voice packets, and screen changes arrive only about 1.2 times per second, so smoothing means reconstructing motion between sparse frames. Any change must preserve text sharpness, loudness, sync, and timing on low-end laptops as well as fast desktops. The current release keeps the original audio and video untouched. The detailed plan, including the deferred speech-aware gap test, is in [docs/ROADMAP.md](docs/ROADMAP.md).

## Security and privacy

- Recordings are processed locally. They are not uploaded anywhere, and the app has no telemetry, no account, no activation, and no usage limit.
- The only network action is a link you choose to open: the GitHub button opens the repository in your default browser.
- The app loads no remote content. Its interface, fonts, and scripts are bundled locally and served to WebView2 from loopback only.
- WebView2 developer tools are off unless the development environment variable `L2M_DEBUG` is set. Never set it in a shortcut or on a shared machine.
- Local configuration is `%APPDATA%\L2M\gui.json`, which stores only the language and last folders.
- **Stop** and closing the window cancel ffmpeg, join the conversion thread, remove the `.part.mp4`, and delete the temporary work folder.
- The installer is unsigned, and the bundled `ffmpeg.exe` and `tsdecode.exe` are third-party executables that remain under their own upstream licenses.
- Do not post personal recordings, chat logs, or personal data in a public issue.

The full threat model and fixed findings are in [docs/SECURITY.md](docs/SECURITY.md).

## Technical

L2M is one Windows desktop process: Python 3.13 runs the conversion engine, and pywebview (WebView2 on Windows) hosts a local HTML/CSS/JavaScript interface with no framework, no CDN, and no JavaScript build step. The engine streams events to the page through pywebview's JS API; the page renders every status from a translation key so a language switch re-translates the current state. `VOICE_GAP_MS = 400` is the recorder-parity rule.

```text
l2m_engine.py      .lrec parser, frame reconstruction, audio decode/mix, MP4 mux
l2m_ui.py          pywebview window, Python/JS bridge, config, conversion thread
l2m_cli.py         two-argument command-line converter
ui/                index.html, app_common.js, app.js, style.css, Cairo fonts
installer/         Inno Setup script
assets/            icon and README screenshots
bin/               ffmpeg.exe and tsdecode.exe (not committed; required for builds)
tests/             regression suite
docs/              architecture, audio, security, performance, decisions, releases
```

Build from source:

```powershell
python -m pip install -r requirements.txt
python -m PyInstaller --clean --noconfirm L2M.spec
& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\L2M.iss
```

The exe is written to `dist\L2M.exe` and the installer to `dist\installer\L2M_Setup.exe`. `ffmpeg.exe` and `tsdecode.exe` must be in `bin\` before building; they are not committed. For a command-line conversion:

```powershell
python l2m_cli.py recording.lrec recording.mp4
```

Run the tests (they need no real recording, ffmpeg, or network):

```powershell
python -m unittest discover -s tests -v
```

The suite covers parser limits, filename and collision handling, chat-log exclusivity, the audio gap schedule, and indexed PNG output. Real-sample and packaged-build checks are recorded in [docs/AUDIT.md](docs/AUDIT.md) and [docs/RELEASES.md](docs/RELEASES.md).

## How it was built

The project used AI coding assistants for research, implementation, documentation, and testing. The app itself contains no AI model, calls no AI service, and sends no telemetry. Every change is built and tested against the checks in this repository, and conversions are verified against real recordings and the packaged executable before a release.

## Documentation

| Document | Contents |
| --- | --- |
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | Components, conversion pipeline, interface bridge, invariants, failure modes |
| [AUDIO.md](docs/AUDIO.md) | How voice packets become the MP4 audio track |
| [ROADMAP.md](docs/ROADMAP.md) | Planned audio and video work and why it takes time |
| [PERFORMANCE.md](docs/PERFORMANCE.md) | Measured baselines and optimization results |
| [SECURITY.md](docs/SECURITY.md) | Threat model, validation limits, and fixed findings |
| [AUDIT.md](docs/AUDIT.md) | The 2026-12-06 end-to-end audit and evidence |
| [RELEASES.md](docs/RELEASES.md) | Every release, its contents, verification, and rollback |
| [DECISIONS.md](docs/DECISIONS.md) | Durable design decisions and alternatives |
| [DEVNOTES.md](docs/DEVNOTES.md) | Experiments, bloat inventory, and cleanup log |
| [INDEX.md](docs/INDEX.md) | Documentation index and source map |

## Contributing

Issues and pull requests are welcome. Include the app version (shown in the footer), what you expected, and what happened, with the activity log text if the problem is a failed conversion. Do not include passwords, personal data, or lecture recordings unless you are sure they are safe to share. Do not report security problems in a public issue. Run the unit tests before opening a pull request.

## Credits

- The Cairo font files in `ui/fonts/` are licensed under the SIL Open Font License 1.1.
- [Microsoft Edge WebView2](https://learn.microsoft.com/microsoft-edge/webview2/) renders the interface.
- `ffmpeg` and the TrueSpeech decoder (`tsdecode.exe`) remain under their own upstream licenses; see those projects and the files you place in `bin/` for details.
- Built with Python, pywebview, numpy, PyInstaller, and Inno Setup, each under its own license.

## License

MIT License. See [LICENSE](LICENSE). The bundled `ffmpeg.exe` and `tsdecode.exe` and the Cairo font remain under their own licenses. This project is unofficial and is not affiliated with or endorsed by Linktivity or the Syrian Virtual University.

## Links

- [Repository](https://github.com/qusielh/lrec-to-mp4-converter)
- [Latest release](https://github.com/qusielh/lrec-to-mp4-converter/releases/latest)
- [Issues](https://github.com/qusielh/lrec-to-mp4-converter/issues)
- [Documentation index](docs/INDEX.md)
