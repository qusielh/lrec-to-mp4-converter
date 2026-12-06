# State

- **Profile:** product
- **Last verified:** 2026-12-06 on the 1.2.2 build (source, packaged exe, and installer tested; release commit `8f0162b`; published as tag `v1.2.2`)
- **Overall status:** working

Current truth only. History belongs in `WORKLOG.md`; rationale belongs in
`DECISIONS.md`; measurement details belong in `PERFORMANCE.md`; audit evidence
belongs in `AUDIT.md`.

## Works

- **Conversion pipeline.** A real 53-minute, 13 MB session converts end to end
  through the production app: parse, render 3,795 frames at 778x624, decode and
  mix audio, encode H.264/AAC, and write the MP4 plus chat log. Verified on
  2026-12-06 by the UI audit, the encoder lifecycle test, and the final phase
  benchmark.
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
  switching English/Arabic mid-conversion re-translates both the status and the
  progress label. Verified in the running app on 2026-12-06.
- **UI lifecycle.** Stop cancels rendering or encoding, removes the part file,
  and reports `Stopped`. Closing the window during a conversion kills ffmpeg,
  joins the conversion thread, and removes the temporary work folder. Both
  paths were exercised during the **encoder** phase on 2026-12-06: ffmpeg was
  running, and afterwards no ffmpeg process, part file, or temp folder
  survived.
- **UI responsiveness.** Event polling is 140 ms while busy and 700 ms while
  idle; the log keeps a bounded number of lines; the busy state is applied
  immediately after Convert. The encoder runs below normal priority so the
  window stays responsive on a loaded machine.
- **Cache safety.** Local UI assets carry `?v=1.2.2`, so WebView2 cannot keep
  running last version's JavaScript after an upgrade. Verified by observing the
  real target URL, `pollTimer`, and `booted` in the running app on 2026-12-06.
- **Window handling.** Rounded corners use the real pywebview HWND; the
  window-title fallback was removed because another window can share the
  title. Dragging is delegated to pywebview's bundled drag region
  (the header carries `pywebview-drag-region`), which moves the window with
  `SetWindowPos` on each pointer move. The previous WebView2 `app-region`
  non-client path and the `WM_NCLBUTTONDOWN` fallback were removed: WebView2
  keeps mouse capture during the header mousedown, so the OS move loop never
  received the move events and the window froze under the pointer. Verified on
  the packaged 1.2.2 exe: a synthetic drag moved the window 120 px right and
  60 px down.
- **Packaged build.** `dist/L2M.exe` is 26,903,001 bytes, version `1.2.2.0`,
  SHA-256 `567914674A0C9D40B0328392352F2F896FC30E76689657563E69134506549EB7`.
  The canonical `C:\Users\Qusie\Desktop\L2M\L2M.exe` is the same file. It passed
  the full exe smoke test: drag, add `hbj.lrec` through the real native file
  dialog, convert, `All done`, close with no ffmpeg, part file, or temp folder
  left behind. The 11.3 s output is 1,550,119 bytes, 107.522 s, 38 video frames,
  and audio PCM md5 `5bf402ef7f535484688a132d35d2cd93`, matching the source-UI
  run. `dist/installer/L2M_Setup.exe` is 28,736,687 bytes and SHA-256
  `0FC607194C53934F1B070C0094746BA4E83683B243380647036424C9476D4FE1`; a silent
  install to a temporary folder produced the exact same exe hash, and the
  uninstaller removed the folder.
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
  paths. The final source and packaged-exe smoke tests do drive the real native
  file dialog through UI Automation; they are the authoritative end-to-end
  evidence. This is a test-harness distinction, not an app defect.

## Published

- Version 1.2.2 is built, verified, committed (`8f0162b`, `3d1b1ff`), pushed
  to `origin/main`, tagged `v1.2.2`, and published as a GitHub release with
  the installer and standalone exe attached on 2026-12-06:
  https://github.com/qusielh/lrec-to-mp4-converter/releases/tag/v1.2.2

## Next actions

1. No release-blocking work remains. Future audio/video work is gated by the
   gap lab and validation plan in `ROADMAP.md`.
2. Keep the published 1.2.2 release immutable; fix forward with a higher
   version if a defect appears.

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
- The installer is not code-signed. Windows SmartScreen may warn on first run.
- The audit machine (i7-6700HQ, 4 cores / 8 threads, 16 GB) is a useful low-end
  reference, not the whole student device matrix.

## Known inconsistencies

- `AGENTS.md` in the project root now points at `docs/ROADMAP.md` and
  `docs/AUDIO.md`. It is gitignored by design.
- `notes/AUDIO.md` and `notes/PLAN.md` in the workspace remain as source
  material outside the repository. The copies in `docs/` are authoritative.

## Resume here

- **Read first:** `INDEX.md`, then this file, then `PERFORMANCE.md` and
  `AUDIT.md`.
- **Next command:** `python -m unittest discover -s tests -v`
- **Blocked by:** nothing. The 1.2.2 release is published and immutable.
