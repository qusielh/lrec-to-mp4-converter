# Audit - 2026-12-06

This audit covers the desktop app, the conversion engine, the local UI, the
installer metadata, and the release workspace. It is evidence-driven: every
fix below names the symptom, the reproduction, and the verification.

## Scope

- Parser behavior on valid, truncated, corrupt, and hostile `.lrec` input.
- Output naming, collision handling, and chat-log writing.
- Audio decoding, timeline placement, mixing, and memory.
- Frame rendering, PNG representation, temporary disk use, and ffmpeg input.
- Encoder invocation, cancellation, progress parsing, and cleanup.
- UI state, language switching, polling, log growth, drag, stop, and close.
- Config loading and the support URL.
- Real conversion through the production app, not a mock.
- Performance and peak memory on a 53-minute, 13 MB session.

Out of scope: the public website, the backend worker, the research folder, and
the old Linktivity player. They are separate projects or reference material.

## Method

- Baseline measured with `baseline_phases.py`, which calls the same engine
  functions as the app and fingerprints frames, WAV, and MP4.
- Representation changes verified by decoding both outputs and comparing
  pixels or bytes, never by trusting the file size.
- UI driven through the real pywebview window over the Chrome DevTools
  Protocol for the state audit. Only `Api.add_files` is replaced with pre-wired
  paths there, because it made the language/progress/stop sequence fast and
  repeatable. Add, Convert, Stop, language, engine, output, and close are
  production paths.
- The final release smoke uses Windows UI Automation and the packaged exe. It
  drives the real native file dialog, then Convert and Close, because pywebview
  overrides the WebView2 browser arguments and CDP cannot attach to the shipped
  build.
- The app used an isolated `APPDATA`, so the user's real configuration was not
  read or written.
- Outputs went to a disposable folder under
  `C:\Users\Qusie\AppData\Local\Temp\opencode\l2m-audit`.
- Screenshots were captured by the browser, not by hand.

## Findings

| ID | Severity | Finding | Status |
|---|---|---|---|
| A-01 | High | After an update, WebView2 ran the previous `app_common.js` from cache. The server returned the new file, but the page raised `ReferenceError: pollTimer is not defined`, so progress and events were broken. | Fixed with versioned UI URLs (`?v=1.2.2`); verified in the running app. |
| A-02 | High | The status string was stored after translation. Switching language during a conversion left the old language on screen, and the progress label did not follow. | Fixed by storing a status key plus parameters and re-rendering on language change; verified in English -> Arabic -> English mid-conversion. |
| A-03 | High | Closing the window during a conversion could leave `ffmpeg.exe` running and a temporary frame folder behind. | Fixed with a closing handler that cancels, kills the encoder, and joins the conversion thread; verified by closing mid-conversion. |
| A-04 | High | A conversion could overwrite an existing MP4, and the chat writer could overwrite a text file with the same stem. | Fixed with unique names, `mkstemp`, non-overwriting rename, and exclusive chat create; covered by tests. |
| A-05 | High | The parser trusted record sizes and offsets. A truncated or crafted file could raise an unhandled exception, loop, or exhaust memory through a compressed record. | Fixed with bounds checks, a 2M-record cap, a 64 MB decompressed-record cap, a 1 GB total cap, and zlib error normalization; 200 garbage cases rejected cleanly. |
| A-06 | Medium | The ffconcat file did not escape apostrophes and wrote the default platform line ending. A temporary path with `'` or non-ASCII text could break encoding. | Fixed with concat quoting and LF output; covered by code inspection and a path test. |
| A-07 | Medium | The chat writer checked for an existing file and then opened it for writing, leaving a race and a possible overwrite. | Fixed with `open(..., "x")` and `_2.txt` fallback; covered by a test. |
| A-08 | Medium | Audio mixing allocated one full-length float track per sender, peaking at 626 MB on the reference session. | Fixed with one master track and a two-pass schedule; WAV is byte-identical, peak fell to 355.7 MB before the viewport release. |
| A-09 | Medium | Every 8-bit frame was expanded to RGB and compressed, costing about 82.6 s of render time and 236.9 MB of temporary PNGs. | Fixed with indexed PNGs; 0 pixel differences in 3,795 frames, 19.7 s, 141.1 MB. A follow-up test found that palette PNGs took a different ffmpeg RGB-to-YUV path and changed a few channel values; forcing `format=rgb24` restored byte-identical encoding. |
| A-10 | Medium | The UI polled at a fixed 140 ms even when idle, and the log DOM grew without a bound. | Fixed with adaptive polling (140 ms busy, 700 ms idle) and a capped log; verified in the running app. |
| A-11 | Medium | The drag/rounding code fell back to a window-title lookup. Another process with the title `L2M` could be moved or rounded. | Fixed by using only the pywebview HWND for rounded corners and removing the title fallback; verified with a valid HWND. The `nativeDrag` flag was later removed with the drag-path rewrite in A-21. |
| A-12 | Medium | A `support_url` from `gui.json` was passed to the default browser without a scheme check. | Fixed to accept only `http(s)`. |
| A-13 | Low | Reserved Windows names were only checked as a whole, so `CON.txt` was not sanitized. Trailing dots and spaces could also produce an invalid name. | Fixed; covered by tests. |
| A-14 | Low | A UTF-8 BOM in `gui.json`, written by older editors, made the config unreadable and silently reset the language. | Fixed by reading with `utf-8-sig`. |
| A-15 | Medium | Cancellation was checked between phases but not inside the encoder's progress loop or during audio decoding. | Fixed with checks in the render, audio, and encode loops plus decoder timeouts. |
| A-16 | Info | The installer is not code-signed. | Accepted risk; signing is roadmap work. |
| A-17 | Info | The baseline and after-run MP4s differ by 8 bytes although the WAV and frames are identical. A same-input encode-twice check later showed a 60-byte run-to-run difference. | Known: the encoder/muxer is not byte-deterministic. The input frames and WAV are identical; the MP4 difference is encoder/muxer variation. A separate 115 KB difference came from the palette-to-YUV path and is fixed with `format=rgb24`. |
| A-18 | Info | The UI-state audit replaces the native file picker with pre-wired paths. | Test-harness distinction, not an app defect. The final source and packaged-exe smoke tests drive the real native dialog through UI Automation. |
| A-19 | Low | pywebview logs `OPEN_DIALOG is deprecated`. | Deferred; switch to `FileDialog.OPEN` in a future cleanup. |
| A-20 | Info | `tools/` contains scripts with stale absolute paths and old workspace names. | Bloat inventory; not shipped in the exe or installer. |
| A-21 | High | The packaged window did not move when dragged by its header. The window was foreground and the drag bar was found; a `WM_NCLBUTTONDOWN` posted by the external harness moved the window, but the app's own `SendMessage`/`PostMessage` did not. WebView2 keeps mouse capture during the header mousedown, so the OS move loop never received the move events, and the `app-region` native path did not drag either. The window looked stuck under the pointer. | Fixed by delegating dragging to pywebview's bundled drag region (`pywebview-drag-region`) and removing the `app-region`/`start_drag`/Win32 move-loop paths. Source and packaged-exe drags each moved 120x60 px. See ADR-0010. |

## UI audit evidence

The audit ran the real window with two files: the 53-minute English session and
the small `hbj.lrec` sample.

| Stage | Observation | Evidence |
|---|---|---|
| Ready, Arabic | Two files listed, dots idle, Convert enabled, Stop disabled, splash hidden | `ready-ar.png` (333,496 bytes) |
| Ready, English | Same state, English labels | `ready-en.png` (336,666 bytes) |
| Progress, English | `Converting 1 of 2`, 7%, first dot active, Convert disabled, Stop enabled | `progress-en.png` (351,366 bytes) |
| Progress, Arabic | Status re-translated to Arabic, same 8% and active dot | `progress-ar.png` (348,719 bytes) |
| Back to English | Status returned to `Converting 1 of 2` | `ui-audit.json` stage `progress_en_again` |
| Completion | `All done`, 100%, both dots done, 53.3 MB and 1.5 MB outputs logged, 182.0 s for both files | `done-en.png` (366,156 bytes); `ui-audit.json` stage `done` |
| Stop | `Stopped`, no new output, no `.part.mp4` left behind | `stopped-en.png` (342,965 bytes); `files_before` equals `files_after` |
| Close mid-conversion | Window closed; no `ffmpeg.exe`, no conversion process, no `l2m_*` temporary folder survived | Process and temp-folder check after 02:53:57 |

The Arabic status text in the JSON evidence is stored as UTF-8. It appears
mojibake in some PowerShell console dumps, but the screenshot and the harness
check (`"جار"` in the status) confirm the real rendering.

## Output validation

| File | Size | Container | Video | Audio |
|---|---|---|---|---|
| `ENG_L1_C7_F25_S2_20261001191505954.mp4` (UI run) | 55,894,581 B | 3,190.71 s, 140 kbit/s | H.264, 778x624, 3,796 frames | AAC, 48 kHz, 149,565 packets, 3,190.71 s |
| `hbj.mp4` (state audit, pre-RGB24) | 1,548,070 B | 107.52 s, 115 kbit/s | H.264, 400x400, 38 frames | AAC, 48 kHz, 5,041 packets, 107.52 s |
| `hbj.mp4` (source UI, final code) | 1,550,139 B | 107.522 s, 115 kbit/s | H.264, 400x400, 38 frames | AAC, 48 kHz, 5,041 packets, PCM md5 `5bf402ef7f535484688a132d35d2cd93` |
| `hbj.mp4` (packaged exe, final) | 1,550,119 B | 107.522 s, 115 kbit/s | H.264, 400x400, 38 frames | AAC, 48 kHz, 5,041 packets, PCM md5 `5bf402ef7f535484688a132d35d2cd93` |
| `final.mp4` (final code, CLI) | 56,010,317 B | 3,190.71 s, 140 kbit/s | H.264, 778x624, 3,796 frames | AAC, 48 kHz, 149,565 packets, 153,154,080 samples |
| `ENG...txt` | 59,047 B | Chat log with timestamps | - | - |
| `hbj.txt` | 54 B | `No chat messages in this recording.` | - | - |

The state-audit MP4s were produced before the `format=rgb24` encoder edit. That
edit changes only the encoder input normalisation; the UI code itself did not
change, so those screenshots remain valid. The source-UI and packaged-exe runs
use the final production code. Their decoded audio PCM MD5
(`5bf402ef7f535484688a132d35d2cd93`) matches exactly; the 20-byte file-size
difference is the documented encoder/muxer nondeterminism. The final CLI run
uses the final production code and validates cleanly. Its decoded audio PCM MD5
(`dc377ad78836268af6ef8850ef870ff5`) is identical to the earlier state-audit
UI-run MP4, which confirms the soundtrack did not change on the full session.

The extra video frame is the final hold frame that the concat list repeats so
the last screen change stays visible until the end of the recording. The frame
count matches the renderer's 3,795 changes plus that hold.

## Verification runs

| Check | Result |
|---|---|
| `python -m unittest discover -s tests -v` | 14 tests, all pass (2026-12-06) |
| Full render comparison, old RGB vs indexed PNG | 0 differences in 3,795 frames, max channel delta 0 |
| WAV fingerprint | `7ccb102ab9cf32b2c2e333baebcc3306` before and after |
| Parser garbage corpus | 200 cases rejected with `ValueError`, no crash or hang |
| Encode determinism | Two encodes of identical frames and WAV: 55,894,613 vs 55,894,673 bytes (60-byte delta). MP4 output is not byte-deterministic; the files have the same duration and stream layout. |
| Palette conversion parity | Indexed frames with `format=rgb24` encode byte-identically to RGB frames in a five-frame test (`3bf06b6c...`) |
| Final phase benchmark | 158.459 s phase sum, 255.8 MB peak RSS, 56,010,357-byte MP4 |
| Final end-to-end CLI | 159.28 s, 56,010,317-byte MP4, 3,796 frames, 149,565 AAC packets, decoded audio PCM MD5 matches the UI run |
| Real UI conversion | 2 files, 182.0 s, both outputs valid |
| Stop during render | `Stopped`, no new files, no part file |
| Close during render | no surviving process or temp folder |
| Stop during encode | ffmpeg PID 19860 was running; afterwards `Stopped`, no ffmpeg, no part file, no work folder |
| Close during encode | ffmpeg PID 9584 was running; afterwards no UI process, no ffmpeg, no part file, no work folder |
| Versioned UI URL | `index.html?v=1.2.2`, `pollTimer` defined, `booted: true` |
| Source window drag | moved `130,130` -> `250,190` (dx=120, dy=60) |
| Packaged-exe window drag | moved `26,26` -> `146,86` (dx=120, dy=60) |
| Packaged-exe smoke | real native file dialog, `hbj.lrec`, 11.3 s, `All done`, 1,550,119-byte MP4, 107.522 s, 38 video frames, PCM md5 `5bf402ef7f535484688a132d35d2cd93`, close left no ffmpeg/part/temp |
| Installer silent install | temporary-folder install produced the exact exe hash `56791467...`; uninstaller removed the folder |
| Version metadata | exe and installer `1.2.2.0`; canonical `L2M.exe` replaced |

## Not verified in this audit

- A physical hand drag on the final student hardware. Dragging was verified
  with synthetic relative mouse input on both the source app and the packaged
  exe; that is the same Win32 input path a real mouse uses, but it is not a
  human hand on a touchpad.
- The installer's graphical wizard. It was silent-installed to a temporary
  folder, the installed exe hash was checked, and the uninstaller removed the
  folder; the wizard pages and branding were not re-reviewed.
- Multi-monitor and high-DPI layout behavior. The window was audited at its
  normal size on a single display.
