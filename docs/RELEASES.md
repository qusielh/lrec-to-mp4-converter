# Releases

Newest first. Each entry matches a tag and lists the commits that were
promoted. A published release is immutable; fix forward with a higher version.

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
