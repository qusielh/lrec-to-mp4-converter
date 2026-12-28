# Releases

Newest first. Each entry matches a tag and lists the commits that were
promoted. A published release is immutable; fix forward with a higher version.

## v1.3.0 - 2026-12-28

- **Status:** built, verified, and published on 2026-12-28 at 22:00:54 UTC
  (2026-12-29 01:00 local) to the public GitHub repository
  `qusielh/lrec-to-mp4-converter` at
  https://github.com/qusielh/lrec-to-mp4-converter/releases/tag/v1.3.0.
  Release assets are `L2M_Setup.exe`, `L2M.exe`, and `SHA256SUMS.txt`.
- **Tag:** `v1.3.0`, annotated (tag object `2127d1b`), on `1d68e8d` (the
  hash-record commit that follows release commit `f16e192`).
- **Commits:** `f16e192` (release commit), `1d68e8d` (hash record; tagged
  tip), and the docs release-link commit (not tagged).
- **Changes:**
  - Redesigned the interface: vivid dark shell with layered
    indigo/cyan/violet/mint radial gradients, a spectrum top hairline, crisp
    borders, indigo brand mark, mint done state, red failure state, colored
    `.mp4` suffix chips, row state tints, a four-color progress bar, and a
    unified Activity console. The unused support CSS, strings, and `EDITION`
    stubs were removed with the support surface (ADR-0011).
  - Added a live four-stage pipeline (Read, Frames, Audio, Encode) derived
    from the existing engine log prefixes in `ui/app_common.js`; no engine or
    API changes (ADR-0012). `Done:` completes the pipeline, `ERROR:` fails the
    active stage, and Stop halts it. Every log line carries a `data-kind`
    (read, render, detail, audio, encode, ok, done, warn, error, info) that
    colors its marker and text; an empty log shows a localized hint.
  - File rows mirror their dot state with `is-active`, `is-done`, and
    `is-fail` classes that tint the row, border, and suffix chip and survive a
    language re-render. Stage labels and empty-log hints follow live language
    switches; the layout stays LTR in both languages while Arabic text runs
    RTL.
  - Recaptured all four README screenshots from the real app at 984x741:
    `assets/screenshot.png` (156,181 bytes, SHA-256
    `E6E652C193654405BFA57B991206437388DF4654C68CA9CE8379992DEFFECFA6`),
    `assets/screenshot-ar.png` (153,499 bytes, SHA-256
    `92CCFFAE7A0AA1E5C7C4C9D037849C3AC57FCFA91D7639D45A1C99679AEC6168`),
    `assets/screenshot-progress.png` (191,067 bytes, SHA-256
    `F3EFC10758A95DB10F3799BB643BDF114D938D54B756FB89989CE822E6271679`),
    and `assets/screenshot-progress-ar.png` (189,309 bytes, SHA-256
    `E772563252CB8FEEA27CD2CD7441A86AB1333DB4E5D363752D3C3D9EF6D42F7F`).
  - Rewrote `README.md` in the SVU-style layout: screenshots at the top, why
    it exists, what it does, scope and limits, performance and quality,
    security and privacy, technical notes, AI-assistant disclosure,
    documentation table, credits, MIT license, and issue guidance. Removed
    every "free edition", donation, support, and commercial-licensing mention;
    the README has zero matches for `free`, `support`, `donat`, `edition`, or
    `PolyForm`, and all relative links resolve.
  - Relicensed from PolyForm Noncommercial 1.0.0 to the MIT License
    (`LICENSE`). Removed the Support button and modal,
    `DEFAULT_SUPPORT`, `support_url` config handling, and
    `Api.open_support`; `Api` now exposes exactly 17 methods and the only
    outbound action is the hard-coded GitHub button (ADR-0011). A stale
    `support_url` key in an existing `gui.json` is ignored.
  - Bumped the version to 1.3.0 in `l2m_ui.py` (`APP_VERSION` and the UI URL
    query strings), `ui/index.html`, `version_info.txt`, and
    `installer/L2M.iss`. `boot()` now returns `version` and the footer shows
    the live `v1.3.0` value.
  - Hygiene: `hideToast()` clears a stale toast when a new conversion starts;
    `<link rel="icon" href="data:,">` removes the favicon 404; `_round_window`
    sets `DWMWA_COLOR_NONE` (attribute 34) so Windows 11 does not draw its
    default border around the frameless window (ignored on Windows 10); the
    webview background color is `#070a12`.
  - Docs: appended ADR-0011 and ADR-0012 in `docs/DECISIONS.md`, updated
    `docs/ARCHITECTURE.md` for the interface and API, and refreshed
    `docs/STATE.md`, `docs/WORKLOG.md`, `docs/SECURITY.md`,
    `docs/DEVNOTES.md`, `docs/INDEX.md`, and this entry.
- **Breaking changes / migration:** the license changes from PolyForm
  Noncommercial 1.0.0 to MIT. Existing `gui.json` files with `support_url`
  still load and the key is ignored; conversion output, encoder settings
  (`veryfast`, CRF 20, High 4.1, AAC 128 kbit/s 48 kHz mono), the audio gap
  rule, and output naming are unchanged.
- **Verification:**
  - **Static checks (2026-12-28):** `python -m unittest discover -s tests -v`
    passed 14 tests; `python -m py_compile l2m_engine.py l2m_ui.py l2m_cli.py`,
    `node --check ui\app_common.js`, `node --check ui\app.js`, and
    `git diff --check` exited 0.
  - **Headless UI harness:** 356/356 checks passed
    (`tmp/ui-harness/check_ui.py`), covering computed colors, stage states,
    log kinds, row classes, language re-render, layout edges, and
    reduced-motion behavior.
  - **Real-window audit:** 375/375 checks passed on the production
    `l2m_ui.main()` window with zero CDP errors and zero JavaScript errors
    (`tmp/real-audit/real_audit.py`). Snapshots covered initial, English and
    Arabic ready, progress, done, and stopped states; layout edges matched at
    left 29 / right 955; the header drag moved the window from `(208,208)` to
    `(328,268)` (dx=120, dy=60). Outputs in `tmp/real-audit/run-main/out`:
    `CS301 - Lecture 01 - Introduction.mp4` 1,550,151 bytes, 107.522 s,
    H.264 High + AAC LC 48 kHz mono, 38 video frames, SHA-256
    `2b3ab792bc4eae835bdfa5b42169d4f09aca9aac71530e6d34287aba480cbc84`;
    `CS301 - Lecture 02 - Data Link Layer.mp4` 402,044 bytes, 20.053 s,
    H.264 + AAC, SHA-256
    `b8bf91f8a018ef841e35735ca7891854a442548f541fc3cb03cc6ef41be84996`;
    both chat logs 54 bytes with the "No chat messages in this recording."
    note; no `free`/`support`/`donate`/`edition` text in any snapshot. Stop
    during Encode showed `Stopping` immediately, then `Stopped` with the
    Encode stage halted; closing mid-encode removed the `.part.mp4`, killed
    ffmpeg, left no temp folder, and exited 0.
  - **Packaged exe:** 26,907,231 bytes, version `1.3.0.0`, SHA-256
    `D54698C5C273743385E762FAB29FF18F4ABB2AF7DDB96EACB7B8D48D62C63895`.
    The packaged smoke test passed 70/70 checks on 2026-12-28
    (`tmp/pkg-smoke/smoke_pkg.ps1`): silent install of `L2M_Setup.exe` into a
    scratch folder produced an installed `L2M.exe` with the same SHA-256;
    the installed app launched in 3.5 s, showed footer `v1.3.0`, opened at
    984x741, moved 120x60 by its header, added
    `CS301 - Lecture 02 - Data Link Layer.lrec` through the real native Open
    dialog, converted in 2.64 s to `All done`, logged Reading / Saving screen
    changes / Decoding audio / Writing MP4 / Chat log / Done and the
    `1 file(s) converted` toast, wrote a 402,044-byte MP4 (20.053 s,
    H.264 + AAC) and a 54-byte chat log, left no `.part` files or `l2m_*`
    temp dirs, wrote a clean `gui.json` (`lang: "en"`, `add_dir`, no
    `support_url`), closed via the Close button with launcher exit code 0 and
    no ffmpeg/tsdecode processes, and left no `_MEI*` extraction dirs in the
    isolated temp. The silent uninstaller removed the installed exe, icon,
    uninstaller, Start Menu shortcut, and HKCU uninstall key, and the install
    folder was empty or removed.
  - **Installer:** 28,739,756 bytes, version `1.3.0.0`, SHA-256
    `0F620B41C273BA487DC8BED2A5D69DC4DBC2CE29A400F5BEB0D922972B41C032`.
    Silent install created the expected Start Menu shortcut, did not create a
    desktop shortcut by default, and registered the uninstall key with
    `DisplayVersion 1.3.0`.
  - **Published assets:** GitHub reports the uploaded files with sizes and
    digests matching the local files: `L2M_Setup.exe` 28,739,756 bytes
    `sha256:0f620b41c273ba487dc8bed2a5d69dc4dbc2ce29a400f5beb0d922972b41c032`,
    `L2M.exe` 26,907,231 bytes
    `sha256:d54698c5c273743385e762fab29ff18f4abb2af7ddb96eacb7b8d48d62c63895`,
    and `SHA256SUMS.txt` 154 bytes
    `sha256:feb83472b1a86194c8faa3d0cdedaf9adf9664d9787d02a76f506eddc933b1f7`.
    Direct `gh release upload` stalled on the slow uplink (HTTP 408 /
    connection reset), so the assets were uploaded with `curl --http1.1`
    through the Proton VPN egress (`masked vpn`); the installer landed on the
    2026-12-29 00:39 round, attempt 2 (697 s). The draft was published with
    `gh release edit v1.3.0 --draft=false --latest --verify-tag`, and the
    GitHub repository description was changed to drop "Free".
  - **Canonical copy:** `C:\Users\Qusie\Desktop\L2M\L2M.exe` replaced with the
    same 1.3.0 build (SHA-256
    `D54698C5C273743385E762FAB29FF18F4ABB2AF7DDB96EACB7B8D48D62C63895`,
    26,907,231 bytes). The previous 1.2.2 exe was 26,903,001 bytes, SHA-256
    `567914674A0C9D40B0328392352F2F896FC30E76689657563E69134506549EB7`.
  - **Build environment:** PyInstaller 6.22.3 built `dist/L2M.exe`; its log
    (`tmp/build-1.3.0.log`) carried only the known `pycparser.lextab` /
    `pycparser.yacctab` warnings. Inno Setup 6 (`ISCC.exe`) built
    `dist/installer/L2M_Setup.exe` with exit code 0.
- **Known issues:** MP4 output is not byte-deterministic between encodes
  (decoded video and audio unchanged; compare content, not file hashes). The
  installer is unsigned, so Windows SmartScreen may warn on first run.
- **Docs updated:** `README.md`, `docs/STATE.md`, `docs/WORKLOG.md`,
  `docs/DECISIONS.md`, `docs/ARCHITECTURE.md`, `docs/SECURITY.md`,
  `docs/DEVNOTES.md`, `docs/INDEX.md`, and `docs/RELEASES.md`.
- **Rollback:** restore `v1.2.2` (tag commit `29aa74b`; release commit
  `8f0162b`, docs `3d1b1ff`, link `b00de76`) and its installer (28,736,687
  bytes, SHA-256
  `0FC607194C53934F1B070C0094746BA4E83683B243380647036424C9476D4FE1`) and
  exe (26,903,001 bytes, SHA-256
  `567914674A0C9D40B0328392352F2F896FC30E76689657563E69134506549EB7`). The
  1.3.0 release adds `SHA256SUMS.txt` alongside `L2M_Setup.exe` and `L2M.exe`
  as release assets.

## v1.2.2 - 2026-12-06

- **Status:** built, verified, and published on 2026-12-06 to the public
  GitHub repository `qusielh/lrec-to-mp4-converter` at
  https://github.com/qusielh/lrec-to-mp4-converter/releases/tag/v1.2.2.
  Release assets are the installer and the standalone exe listed below.
- **Tag:** `v1.2.2`, annotated, on the docs-publication commit that follows
  `3d1b1ff`.
- **Commits:** `8f0162b` (release commit) and `3d1b1ff` (hash record). This
  docs-publication commit is the tagged tip.
- **Changes:**
  - Hardened the parser against truncated, corrupt, and hostile recordings.
  - Prevented output and chat-log overwrites.
  - Rewrote audio mixing to one master track; WAV output is byte-identical.
  - Released viewport payloads before the audio mix.
  - Wrote 8-bit frames as indexed PNGs; pixels are identical.
  - Normalised encoder input to RGB24 so palette and RGB frames take the same
    FFmpeg conversion path.
  - Ensured ffmpeg is killed, waited for, and detached on cancel/close.
  - Quoted ffconcat paths and wrote LF line endings.
  - Fixed the stale-WebView2-cache bug with versioned UI URLs.
  - Re-translated status text on language switch.
  - Made polling adaptive and capped the log DOM.
  - Replaced the WebView2 `app-region`/Win32 move-loop drag path with
    pywebview's bundled drag region. WebView2 kept mouse capture during the
    header mousedown, so the OS move loop never received the moves and the
    window froze under the pointer. The packaged exe now drags reliably.
  - Used only the real HWND for rounded corners and removed the window-title
    fallback.
  - Restricted the config support URL to `http(s)`.
  - Accepted a UTF-8 BOM in the config and wrote it atomically.
  - Added a 14-test regression suite.
  - Added this documentation set and refreshed the README.
- **Breaking changes / migration:** none. The output format and filename
  pattern are unchanged; existing files are preserved with numbered suffixes
  instead of being overwritten.
- **Verification:** Source verification passed on 2026-12-06: 14 unit tests,
  parser garbage corpus, full-sample pixel comparison, byte-identical WAV,
  five-frame palette-path parity, real UI conversion, and Stop/close during
  both render and encode. Final phase benchmark: 158.459 s phase sum, 255.8 MB
  peak RSS. Final end-to-end CLI: 159.28 s, validated 56,010,317-byte MP4 with
  3,796 video frames and 149,565 AAC packets.
  - **Packaged exe:** 26,903,001 bytes, version `1.2.2.0`, SHA-256
    `567914674A0C9D40B0328392352F2F896FC30E76689657563E69134506549EB7`.
    The full UI Automation smoke test drove the real native file dialog, added
    `hbj.lrec`, converted in 11.3 s to a 1,550,119-byte MP4 (107.522 s, 38
    video frames, audio PCM md5 `5bf402ef7f535484688a132d35d2cd93`), reached
    `All done`, and closed with no ffmpeg process, part file, or temp folder
    left behind. The same footprint moved the window 120x60 px by its header.
    The audio fingerprint matches the source-UI run (`1,550,139` bytes; the
    byte difference is the documented encoder/muxer nondeterminism).
  - **Installer:** 28,736,687 bytes, version `1.2.2.0`, SHA-256
    `0FC607194C53934F1B070C0094746BA4E83683B243380647036424C9476D4FE1`.
    A silent install to a temporary folder produced the exact same exe hash;
    the uninstaller removed the folder.
  - **Canonical copy:** `C:\Users\Qusie\Desktop\L2M\L2M.exe` replaced with the
    same 1.2.2 build (previous 1.2.1 exe SHA-256
    `CFE618CE335E01160676D50B46D639DC4D185E39570A4107A0FD2C212C08CFB3`).
  - **Build environment:** the first exe build failed with
    `No module named 'textwrap'` because the local CPython
    `Lib\textwrap.py` was corrupted (20,455 random bytes with NULs). The file
    was restored from CPython 3.13.15 (19,958 bytes, SHA-256
    `30F3D833950D53E168CC021961574B553F56AED84458712B2EB29C6495843D46`).
    After the repair the PyInstaller warning file no longer mentions
    `textwrap`, and the rebuilt exe launches.
- **Known issues:** MP4 output is not byte-deterministic (60-byte encode-to-
  encode delta; decoded content unchanged). The installer is unsigned.
- **Docs updated:** `README.md`, `docs/STATE.md`, `docs/WORKLOG.md`,
  `docs/DECISIONS.md`, `docs/PERFORMANCE.md`, `docs/SECURITY.md`,
  `docs/AUDIT.md`, `docs/DEVNOTES.md`, `docs/RELEASES.md`.
- **Rollback:** restore `v1.2.1` (`6ad60e8`) and its installer. The 1.2.1
  canonical exe was SHA-256
  `CFE618CE335E01160676D50B46D639DC4D185E39570A4107A0FD2C212C08CFB3`.

## v1.2.1 - 2026-10-30

- **Tag:** `v1.2.1` (commit `6ad60e8`)
- **Commits:** `6ad60e8`
- **Changes:** Made the output-folder picker icon-only.
- **Breaking changes / migration:** none.
- **Verification:** Recorded in the original release; not re-run for this
  backfilled entry.
- **Known issues:** none recorded.
- **Docs updated:** `README.md` at the time.
- **Rollback:** `v1.2.0` (`96442d5`).

## v1.2.0 - 2026-10-30

- **Tag:** `v1.2.0` (commit `96442d5`)
- **Commits:** `96442d5`
- **Changes:** Added chat-log export and the output-folder picker.
- **Breaking changes / migration:** none.
- **Verification:** Recorded in the original release; not re-run for this
  backfilled entry.
- **Known issues:** none recorded.
- **Docs updated:** `README.md` at the time.
- **Rollback:** `v1.1.0` (`a68dd94`).

## v1.1.0 - 2026-10-25

- **Tag:** `v1.1.0` (commit `a68dd94`)
- **Commits:** `fa76be1`, `a68dd94`
- **Changes:** Refreshed the UI, added the optional support dialog, removed the
  help surface, and locked the conversion queue so only one run can be active.
- **Breaking changes / migration:** none.
- **Verification:** Recorded in the original release; not re-run for this
  backfilled entry.
- **Known issues:** none recorded.
- **Docs updated:** `README.md` at the time.
- **Rollback:** the initial release commit `eea57b6`.

## Initial free student release - 2026-10-24

- **Tag:** none recorded in the current clone
- **Commits:** `eea57b6`
- **Changes:** First free Windows app: engine, pywebview UI, bundled
  ffmpeg/tsdecode, installer.
- **Breaking changes / migration:** not applicable.
- **Verification:** Recorded in the original release; not re-run for this
  backfilled entry.
- **Known issues:** none recorded.
- **Docs updated:** `README.md` at the time.
- **Rollback:** not applicable.

## Backfill note

The entries before v1.2.2 were reconstructed from `git log` and tag metadata on
2026-12-06. They record what shipped, not a new verification. Where a release
claim cannot be checked from the current tree, the entry says so instead of
inventing evidence.
