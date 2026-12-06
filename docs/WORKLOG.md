# Worklog

Newest first. Append-only. Never rewrite history. One entry per meaningful
change.

## 2026-12-06 - Window drag root cause and 1.2.2 release build

- **Goal:** Find out why the packaged window did not move when dragged by its
  header, fix it without reintroducing a stuck window, then finish the 1.2.2
  exe and installer.
- **Root cause:** The header relied on WebView2's `app-region: drag` support and
  a `WM_NCLBUTTONDOWN` fallback that was skipped when the native path reported
  success. On the packaged exe the window stayed put. UI Automation found the
  drag bar, the window was foreground, and a `WM_NCLBUTTONDOWN` posted by the
  external test harness moved the window 120x60 px. The app's synchronous
  `SendMessage` from pywebview's HTTP API thread returned True but did not move
  it, and posting the same message from the app's own thread also failed.
  WebView2 keeps mouse capture during the header mousedown, so the OS move loop
  starts but never receives the move events. The native `app-region` path did
  not perform a drag either.
- **Changes:**
  - The header now carries `pywebview-drag-region`; pywebview's bundled handler
    moves the window with `SetWindowPos` on each pointer move. `easy_drag`
    stays off, so only the header drags.
  - Removed the `app-region` CSS, the `start_drag` API, `_native_drag`,
    `_WM_NCLBUTTONDOWN`, `_HTCAPTION`, `_NATIVE_DRAG_OK`,
    `_enable_drag_region`, and `_install_drag_region`. The small `mousedown`
    listener only toggles the `.dragging` paint suppression.
  - Rebuilt `dist/L2M.exe` and `dist/installer/L2M_Setup.exe` at 1.2.2 and
    replaced the canonical `C:\Users\Qusie\Desktop\L2M\L2M.exe`.
- **Why:** The OS move loop cannot work while WebView2 owns the capture. The
  pywebview drag region is the supported path and the only one that moved the
  packaged window under the same synthetic input that reproduced the failure.
  It avoids a second drag implementation and does not touch conversion.
- **Files:** `ui/index.html`, `ui/app_common.js`, `ui/style.css`, `l2m_ui.py`,
  `dist/L2M.exe`, `dist/installer/L2M_Setup.exe`, `docs/*`.
- **Commits:** `8f0162b` (release commit; local, not pushed or tagged). This
  hash line is recorded by a docs-only follow-up commit.
- **Verification:**
  - Source drag: window moved from `130,130` to `250,190` (dx=120, dy=60).
  - Packaged-exe drag: from `26,26` to `146,86` (dx=120, dy=60); the full UI
    Automation smoke test then added `hbj.lrec` through the real native file
    dialog, converted in 11.3 s, reached `All done`, and closed with no ffmpeg,
    part file, or temp folder left behind (`exe-smoke-ui.json`, `ok: true`).
  - Output: 1,550,119 bytes, 107.522 s, 38 video frames, audio PCM md5
    `5bf402ef7f535484688a132d35d2cd93`, matching the source-UI run. The byte
    difference from the 1,550,139-byte source output is the documented
    encoder/muxer nondeterminism.
  - Exe: 26,903,001 bytes, version `1.2.2.0`, SHA-256
    `567914674A0C9D40B0328392352F2F896FC30E76689657563E69134506549EB7`.
  - Installer: 28,736,687 bytes, version `1.2.2.0`, SHA-256
    `0FC607194C53934F1B070C0094746BA4E83683B243380647036424C9476D4FE1`.
    A silent install to a temporary folder produced the exact same exe hash;
    the uninstaller removed the folder.
  - Build environment: the first build failed with `No module named 'textwrap'`
    because the local CPython `Lib\textwrap.py` was corrupted. It was restored
    from CPython 3.13.15 (SHA-256
    `30F3D833950D53E168CC021961574B553F56AED84458712B2EB29C6495843D46`); the
    rebuilt exe launches and its PyInstaller warning file no longer mentions
    `textwrap`.
  - `python -m unittest discover -s tests -v` (14 pass), `py_compile`,
    `node --check`, and `git diff --check` pass.
- **Follow-ups:** push and tag only after explicit instruction.
- **Source:** direct session work, 2026-12-06 [verified]

## 2026-12-06 - End-to-end audit, hardening, and 1.2.2

- **Goal:** Reproduce the reported window and UI problems, verify a real
  conversion, measure performance and memory, fix confirmed defects without
  changing output quality, capture English/Arabic/progress evidence, and leave
  the repository and documentation in a releasable state.
- **Changes:**
  - Parser hardened against truncated files, undersized records, invalid zlib,
    zlib bombs, oversized records, excessive record counts, excessive total
    payload, and oversized frame dimensions.
  - Output handling no longer overwrites an existing MP4 or chat log. Unique
    names are chosen, the partial file is created with `mkstemp`, and chat logs
    use exclusive create with a `_2.txt` fallback.
  - Audio rewritten from per-sender full-length float tracks to one master mix,
    with chunked WAV writing and bounded PCM reads. The WAV is byte-identical.
  - Viewport payloads are released before the audio mix to lower peak memory.
  - 8-bit palette frames are written as indexed PNGs instead of RGB PNGs, with
    identical decoded pixels. The encoder normalises frames to RGB24 because a
    palette PNG otherwise takes a different FFmpeg RGB-to-YUV path and changes
    a few channel values; with the filter, indexed and RGB frames encode
    byte-identically.
  - ffmpeg runs with `-nostdin`, below-normal priority, guaranteed kill/wait,
    closed pipes, and `CURRENT["proc"]` cleared in `finally`.
  - ffconcat paths are quoted for apostrophes and non-ASCII paths; the file is
    written with LF.
  - Audio decode has timeouts; render, audio, and encode paths check
    cancellation.
  - UI status is stored as a key plus parameters and re-translates on language
    switch. Polling is adaptive (140 ms busy, 700 ms idle), the log is capped,
    the busy state is immediate, file marks survive a language switch, and the
    JS drag fallback is disabled when native drag is active.
  - Drag and rounding use only the real pywebview HWND.
  - Config accepts a UTF-8 BOM, writes atomically, and restricts a
    config-supplied support URL to `http(s)`.
  - Closing the app cancels ffmpeg and joins the conversion thread.
  - Local assets carry `?v=1.2.2`; `APP_VERSION` is the single source for the
    app URL, mirroring the query strings in `ui/index.html`.
  - Version metadata and installer bumped to 1.2.2.
  - `tests/test_engine.py` added; `docs/` created.
- **Why:** The audit found real defects: WebView2 kept running stale JavaScript
  after an update, Arabic status text did not re-translate, a close during a
  conversion could leave ffmpeg and temp files behind, and the parser accepted
  hostile inputs. The optimizations were limited to paths proven byte- or
  pixel-identical, because output quality is a product promise.
- **Files:** `l2m_engine.py`, `l2m_ui.py`, `ui/app_common.js`, `ui/index.html`,
  `version_info.txt`, `installer/L2M.iss`, `tests/test_engine.py`, `README.md`,
  `assets/*`, `docs/*`, `AGENTS.md`.
- **Commits:** uncommitted. HEAD is `6ad60e8`.
- **Verification:**
  - Real 53-minute session: 242.54 s baseline, 53.42 MB output, 3,795 frames.
  - Final phase benchmark: 0.493 s parse, 18.408 s render, 1.903 s audio,
    137.655 s encode (158.459 s phase sum), 255.8 MB peak RSS.
  - Final end-to-end CLI: 159.28 s, 56,010,317-byte MP4, 3,190.71 s duration,
    3,796 video frames, 149,565 AAC packets. Decoded audio PCM MD5
    `dc377ad78836268af6ef8850ef870ff5` matches the earlier UI output.
  - Audio WAV md5 `7ccb102ab9cf32b2c2e333baebcc3306` before and after.
  - RGB frames md5 `dfff14ffeebab21ebe87e8bbabd6b587` before and after the
    audio/output changes; the indexed renderer's decoded pixels have 0
    differences.
  - Full render comparison: 0 pixel differences in 3,795 frames; 82.596 s to
    19.720 s; 236.9 MB to 141.1 MB of PNGs.
  - Five-frame encode: indexed frames without RGB normalisation were 280,336
    bytes vs 282,895 for RGB; with `format=rgb24`, the indexed encode was
    byte-identical to RGB (md5 `3bf06b6cc18f922fe28f666bbc26601c`).
  - Same-input encode twice: 55,894,613 vs 55,894,673 bytes (60-byte delta);
    the encoder/muxer is not byte-deterministic. The final 56,010,357-byte
    output is within that run-to-run variation.
  - Memory: peak 626.0 MB to 255.8 MB after the viewport-release edit.
  - Parser: 200 random-garbage cases rejected cleanly; valid samples pass.
  - UI: real conversion, Arabic/English screenshots, mid-conversion language
    switch, stop, and close-mid-conversion staged in `ui-audit.json`.
  - Encoder lifecycle: Stop and close were repeated during the `Writing MP4`
    phase; both ended with no ffmpeg process, no part file, and no work folder
    (`enc-lifecycle.json`).
- **Follow-ups:** rebuild the 1.2.2 exe and installer, smoke-test the built exe,
  replace the canonical `L2M.exe`, and commit. Do not push or tag without
  explicit instruction.
- **Source:** direct session work, 2026-12-06 [verified]

## 2026-10-30 - Output folder picker and chat logs [backfilled]

- **Goal:** Let users choose where MP4 files go, and export the session chat.
- **Changes:** Added the output-folder picker and chat-log writing; made the
  picker icon-only.
- **Why:** Users converting course archives wanted output next to their notes,
  and chat text was otherwise lost when the Linktivity player was removed.
- **Files:** `l2m_ui.py`, `ui/app_common.js`, `ui/index.html`, `l2m_engine.py`.
- **Commits:** `96442d5`, `6ad60e8` (tag `v1.2.0`, `v1.2.1`).
- **Verification:** Recorded in the release history; not re-run for this entry.
- **Follow-ups:** none.
- **Source:** git log [inferred]

## 2026-10-25 - UI refresh and conversion queue lock [backfilled]

- **Goal:** Refresh the interface, remove the help surface, and prevent a
  second conversion from starting while one is running.
- **Changes:** New UI styling, support dialog, queue lock.
- **Why:** The first-run experience was confusing, and concurrent conversions
  competed for CPU and produced unclear progress.
- **Files:** `l2m_ui.py`, `ui/*`, `README.md`.
- **Commits:** `fa76be1`, `a68dd94` (tag `v1.1.0`).
- **Verification:** Recorded in the release history; not re-run for this entry.
- **Follow-ups:** none.
- **Source:** git log [inferred]

## 2026-10-24 - First free student release [backfilled]

- **Goal:** Ship a free Windows app that converts `.lrec` recordings to MP4.
- **Changes:** Initial engine, pywebview UI, bundled ffmpeg/tsdecode, installer.
- **Why:** The Linktivity player is inconvenient and the recordings are otherwise
  tied to it.
- **Files:** repository root.
- **Commits:** `eea57b6`.
- **Verification:** Recorded in the release history; not re-run for this entry.
- **Follow-ups:** none.
- **Source:** git log [inferred]
