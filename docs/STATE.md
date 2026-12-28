# State

- **Profile:** product
- **Last verified:** 2026-12-28 on the 1.3.0 build (headless UI harness 356/356, real-window audit 375/375, 14 unit tests, packaged exe and installer smoke 70/70; release commit `f16e192`; not pushed or tagged)
- **Overall status:** working

Current truth only. History belongs in `WORKLOG.md`; rationale belongs in
`DECISIONS.md`; measurement details belong in `PERFORMANCE.md`; audit evidence
belongs in `AUDIT.md`.

## Works

- **Conversion pipeline.** A real 53-minute, 13 MB session converts end to end
  through the production app: parse, render 3,795 frames at 778x624, decode and
  mix audio, encode H.264/AAC, and write the MP4 plus chat log. Verified on
  2026-12-06 by the UI audit, the encoder lifecycle test, and the final phase
  benchmark. The engine and encoder settings are unchanged in 1.3.0.
- **Output fidelity.** The rewritten audio mixer produces a byte-identical WAV
  (`7ccb102ab9cf32b2c2e333baebcc3306`). The indexed-PNG renderer produces
  3,795 of 3,795 pixel-identical decoded frames against the previous RGB
  renderer. The encoder normalises frames to RGB24 so indexed and RGB inputs
  take the same FFmpeg conversion path; a five-frame test produced
  byte-identical MP4s. Verified 2026-12-06.
- **Performance.** Phase sum fell from 224.917 s to 158.459 s on the reference
  session. Render fell from 81.570 s to 18.408 s, the PNG set fell from
  236.9 MB to 141.1 MB, audio fell from 2.638 s to 1.903 s, and peak RSS fell
  from 626.0 MB to 255.8 MB. Encoding, the remaining bottleneck, stayed at the
  same quality settings (137.655 s). The final end-to-end CLI run took 159.28 s
  and produced a validated 56,010,317-byte MP4. Verified 2026-12-06.
- **Untrusted input.** The parser rejects truncated headers and payloads,
  undersized records, invalid zlib, zlib bombs, oversized decompressed records,
  excessive record counts, excessive total payloads, and oversized frame
  dimensions. 200 random-garbage cases and valid samples passed on 2026-12-06.
- **Output safety.** Existing MP4 and chat files are never overwritten. Unique
  output names are chosen, `.part.mp4` is created with `mkstemp`, and chat logs
  are created exclusively with a `_2.txt` fallback.
- **UI state.** Status text is stored as a translation key plus parameters, so
  switching English/Arabic mid-conversion re-translates the status, progress
  label, stage labels, log empty hint, and file rows. Verified in the running
  app on 2026-12-28: the real-window audit toggled the language during a
  conversion and again after completion with zero rendered
  `free`/`support`/`donate`/`edition` matches. Layout stays LTR in both
  languages while Arabic text runs RTL.
- **Interface.** The 1.3.0 UI is a vivid dark shell with layered
  indigo/cyan/violet/mint gradients, a spectrum top hairline, crisp borders,
  indigo brand mark, mint done state, red failure state, colored `.mp4` suffix
  chips, row state tints, and a four-color progress bar. A unified Activity
  console combines the four-stage pipeline (Read, Frames, Audio, Encode) with
  the color-coded log. Stage state is derived from existing engine log prefixes
  in `ui/app_common.js`; `Done:` completes the pipeline, `ERROR:` fails the
  active stage, and Stop halts it. No engine or API behavior changed
  (ADR-0012). Verified on 2026-12-28 by the headless harness (356/356 checks)
  and the real-window audit (375/375 checks); the `stopped` snapshot shows the
  Encode stage halted and remaining stages idle.
- **UI lifecycle.** Stop cancels rendering or encoding, removes the part file,
  and reports `Stopped`. Closing the window during a conversion kills ffmpeg,
  joins the conversion thread, and removes the temporary work folder. The
  2026-12-28 real-window audit stopped during Encode (status `Stopping` ->
  `Stopped`, Encode stage halted) and closed mid-conversion (one
  `.part.mp4` and ffmpeg observed before close; afterwards no ffmpeg process,
  part file, or temp folder survived; window exit code 0).
- **UI responsiveness.** Event polling is 140 ms while busy and 700 ms while
  idle; the log keeps a bounded number of lines; the busy state is applied
  immediately after Convert. The encoder runs below normal priority so the
  window stays responsive on a loaded machine. Polling, the conversion thread,
  and the encoder invocation are unchanged in 1.3.0.
- **Cache safety.** Local UI assets carry `?v=1.3.0`, so WebView2 cannot keep
  running last version's JavaScript after an upgrade. The real-window audit and
  the packaged smoke test both observed the target URL
  `http://127.0.0.1:<port>/index.html?v=1.3.0` on 2026-12-28.
- **Window handling.** Rounded corners use the real pywebview HWND; the
  window-title fallback was removed because another window can share the
  title. `_round_window` also sets `DWMWA_COLOR_NONE` (attribute 34) so
  Windows 11 does not draw its default system border around the dark gutter;
  Windows 10 ignores the unknown attribute. Dragging is delegated to
  pywebview's bundled drag region (the header carries
  `pywebview-drag-region`), which moves the window with `SetWindowPos` on each
  pointer move. Verified on 2026-12-28: the source window moved from
  `(208,208)` to `(328,268)` (dx=120, dy=60) in the real-window audit, and the
  packaged 1.3.0 exe moved from `(182,182)` to `(302,242)` (dx=120, dy=60) in
  the packaged smoke test. The previous WebView2 `app-region` non-client path
  and the `WM_NCLBUTTONDOWN` fallback remain removed: WebView2 keeps mouse
  capture during the header mousedown, so the OS move loop never receives the
  move events and the window froze under the pointer.
- **Licensing and outbound surface.** `LICENSE` is the MIT License. The
  Support button and modal, `support_url` config handling, `DEFAULT_SUPPORT`,
  and `Api.open_support` were removed (ADR-0011). `Api` exposes only 17 methods:
  `add_files`, `boot`, `cancel`, `choose_output_dir`, `clear_files`, `close`,
  `copy_text`, `get_clipboard`, `minimize`, `on_window_closing`, `open_folder`,
  `open_github`, `poll_events`, `remove_file`, `rename_file`, `set_lang`,
  `start`. The only outbound action is the title-bar GitHub button, which opens
  the hard-coded repository URL. A stale `support_url` key in an existing
  `gui.json` is never read. `README.md` contains none of the words `free`,
  `support`, `donation`, or `edition`, and both the real-window audit and the
  packaged smoke test assert zero rendered matches for them.
- **Packaged build.** `dist/L2M.exe` is 26,907,231 bytes, version `1.3.0.0`,
  SHA-256 `D54698C5C273743385E762FAB29FF18F4ABB2AF7DDB96EACB7B8D48D62C63895`.
  The canonical `C:\Users\Qusie\Desktop\L2M\L2M.exe` is the same file (it
  replaced the 1.2.2 exe, SHA-256
  `567914674A0C9D40B0328392352F2F896FC30E76689657563E69134506549EB7`). The
  packaged smoke test passed 70/70 checks on 2026-12-28: silent install,
  installed exe hash match, launch in 3.5 s, footer `v1.3.0`, window 984x741,
  header drag dx=120 dy=60, real native Open dialog adding
  `CS301 - Lecture 02 - Data Link Layer.lrec`, conversion reaching `All done`
  in 2.64 s with all phase log lines, chat line, and the
  `1 file(s) converted` toast, MP4 402,044 bytes / 20.053 s / H.264 + AAC,
  54-byte chat log with the no-messages note, no `.part` files, `gui.json`
  valid with `lang: "en"` and `add_dir` and no `support_url`, close via the
  Close button with launcher exit code 0 and no ffmpeg/tsdecode, no `l2m_*`
  work dirs, and no `_MEI*` extraction dirs left in isolated temp.
- **Installer.** `dist/installer/L2M_Setup.exe` is 28,739,756 bytes, version
  `1.3.0.0`, SHA-256
  `0F620B41C273BA487DC8BED2A5D69DC4DBC2CE29A400F5BEB0D922972B41C032`.
  Silent install to a scratch folder produced the exact same exe hash,
  installed `l2m.ico` and `unins000.exe`, created the Start Menu shortcut
  `%APPDATA%\Microsoft\Windows\Start Menu\Programs\L2M\L2M.lnk`, did not create
  a desktop shortcut by default, and registered
  `HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F3B2C41-2E9A-4A55-9C7D-7B4A11E2C001}_is1`
  with `DisplayVersion 1.3.0`. The silent uninstaller removed the installed
  files, Start Menu shortcut, registry key, and install folder.
- **Tests.** `tests/test_engine.py` covers parser limits, record-size handling,
  decompression limits, frame dimension limits, reserved filenames, trailing
  dots/spaces, collision avoidance, chat exclusivity, the audio gap schedule,
  and indexed PNG structure. 14 tests pass.

## Broken / known issues

- **MP4 is not byte-deterministic.** Two encodes of the same frames and WAV
  produced 55,894,613 and 55,894,673 bytes (60-byte delta). The final benchmark
  output is 56,010,357 bytes versus the 56,010,325-byte baseline, which is
  within that variation. The input frames and WAV are unchanged; the variation
  is in the encoder/muxer, not in the source content. A separate 115 KB
  difference was a real palette-to-YUV conversion path and is fixed by
  normalising frames to RGB24 before encoding. Users are not affected.
  Tracked in `DEVNOTES.md`.
- **The native Windows file picker is not part of the automated UI-state
  audit.** The screenshot/state audit replaces only `Api.add_files` with
  pre-wired paths so it can drive language, progress, stop, and close quickly.
  Add, conversion, engine, output, language, stop, and close remain production
  paths. The packaged-exe smoke test drives the real native Open dialog: it
  types the path into the dialog's filename Edit with per-character `WM_CHAR`
  messages (so the common dialog's ComboBox sees the edit notifications) and
  clicks Open with `BM_CLICK`, then asserts the recording row appears and the
  conversion produces the expected outputs. That is the authoritative
  end-to-end evidence for the dialog. This is a test-harness distinction, not
  an app defect.

## Published

- Version 1.2.2 remains published and immutable: release commit `8f0162b`,
  docs commits `3d1b1ff` and `29aa74b` (tag `v1.2.2`), with `b00de76` linking
  the published release. Release URL:
  https://github.com/qusielh/lrec-to-mp4-converter/releases/tag/v1.2.2
- Version 1.3.0 is built, verified, and committed locally as `f16e192` on
  `main` as of 2026-12-28. Nothing is pushed or tagged yet; this hash line is
  recorded by a docs-only follow-up commit. The tag, push, and release
  publication wait for explicit approval.

## Next actions

1. Push `main`, tag `v1.3.0` on the hash-record docs commit, and publish the
   GitHub release with `L2M_Setup.exe`, `L2M.exe`, and `SHA256SUMS.txt` after
   explicit approval; update the GitHub repository description to drop "Free".
2. Ask the owner to visually confirm the redesigned UI, the four recaptured
   screenshots, and the packaged app; automated checks do not replace that.
3. Keep the published 1.2.2 release immutable; fix forward with a higher
   version if a defect appears. Future audio/video work is gated by the gap lab
   and validation plan in `ROADMAP.md`.

## Risks and constraints

- `VOICE_GAP_MS = 400` with `>=` is recorder parity verified by listening
  tests. It must not change without the gap-lab described in `ROADMAP.md`.
- TrueSpeech is an 8 kHz codec. Audio enhancement can improve clarity and
  loudness but cannot recover detail that was never encoded.
- Video "smoothing" is not a filter that can be applied blindly: Linktivity
  frames are sparse screen changes, and temporal filtering can blur text or
  break the original timing. It needs validation on real lectures.
- The app must stay usable on weak machines. Encoder settings are a deliberate
  speed/quality balance (`veryfast`, CRF 20); faster presets would change the
  output and are not an acceptable optimization by themselves.
- The stage mapping is now a UI contract with the engine log prefixes:
  `Reading `, `Saving screen changes`, `Decoding audio`, `Writing MP4`,
  `Done:`, `Chat log:`, `Saved as `, `ERROR:`, and the indented detail line.
  Changing those strings in `l2m_engine.py` requires updating
  `noteStageFromLog` and `logKind` in `ui/app_common.js` and the UI checks
  (ADR-0012).
- The installer is not code-signed. Windows SmartScreen may warn on first run.
- The audit machine (i7-6700HQ, 4 cores / 8 threads, 16 GB) is a useful low-end
  reference, not the whole student device matrix.

## Known inconsistencies

- `AGENTS.md` in the project root now points at `docs/ROADMAP.md` and
  `docs/AUDIO.md`. It is gitignored by design.
- `notes/AUDIO.md` and `notes/PLAN.md` in the workspace remain as source
  material outside the repository. The copies in `docs/` are authoritative.
- `docs/AUDIT.md`, `docs/PERFORMANCE.md`, and the historical entries in
  `docs/WORKLOG.md` describe the 1.2.2 build; they are history, not current
  truth.

## Resume here

- **Read first:** `INDEX.md`, then this file, then `DECISIONS.md` (ADR-0011 and
  ADR-0012 for the 1.3.0 changes).
- **Next command:** `python -m unittest discover -s tests -v`
- **Blocked by:** nothing for development. The 1.3.0 push, tag, and release
  publication await explicit approval and are the remaining steps.
