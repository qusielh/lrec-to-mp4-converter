# Development Notes

The cleanup map. Every experiment, temporary path, and piece of bloat is listed
here with a removal condition. If it is not listed, it will be forgotten.

## Experiments

| Item | Why it exists | Location | Cleanup condition | Status |
|---|---|---|---|---|
| UI state harness | Serve the real `ui/` assets to headless Edge/Chromium and assert computed colors, stage transitions, log kinds, row classes, language re-render, layout edges, and reduced-motion behavior (356/356 on 2026-12-28) | `tmp/ui-harness/check_ui.py` | Keep as the fast UI regression harness; delete `edge-profile/`, logs, and `__pycache__` after each run. Do not ship | `working` |
| Real-window UI audit | Launch the production `l2m_ui.main()` through `launch_source.py` with an isolated profile and drive the real window for English/Arabic snapshots, drag, Stop, close, outputs, and ffprobe checks (375/375 on 2026-12-28; 0 CDP/JS errors) | `tmp/real-audit/launch_source.py`, `tmp/real-audit/real_audit.py` | Keep both scripts as the reusable real-window audit kit; delete `run-main/`, logs, `real_audit_report.json`, and `__pycache__` after recording evidence. Do not ship | `working` |
| Packaged-build smoke harness | Silent-install `dist\installer\L2M_Setup.exe` into `tmp/pkg-smoke/run`, launch the installed exe with isolated APPDATA/LOCALAPPDATA/TEMP, then check install metadata, footer version, window size, synthetic header drag, the real native Open dialog, conversion, outputs, close cleanup, and silent uninstall (70/70 on 2026-12-28) | `tmp/pkg-smoke/smoke_pkg.ps1` | Keep for the next release or installer/pywebview change; delete `run/`, `report.json`, and logs after recording evidence. Do not ship | `working` |
| Sample fixtures | Two real recordings used by the real-window audit and packaged smoke | `tmp/samples/CS301 - Lecture 01 - Introduction.lrec`, `tmp/samples/CS301 - Lecture 02 - Data Link Layer.lrec` | Keep while the harnesses run; gitignored, never commit | `working` |
| Gap lab | Blind listening test for type-aware gap joining | Not built; design in `ROADMAP.md` | Becomes an experiment only after the candidate clips are cut | `planned` |
| `tools/verify_lrec.py` | Packet/timestamp comparison against a reference MP4 | `tools/verify_lrec.py` | Replace with a maintained test or remove; it currently assumes a local `ffprobe.exe` that is no longer bundled | `deprecated` |

Completed experiments removed on 2026-12-28, with their conclusions kept in
`PERFORMANCE.md` and `STATE.md`: the full-sample render comparison (3,795 of
3,795 frames pixel-identical), the encode determinism check (60-byte run-to-run
delta; the 115 KB delta was the palette path, fixed with `format=rgb24`), and
the 1.2.2 `%TEMP%` audit and drag harnesses (`full_render_check.py`,
`determinism.py`, `audit_launch.py`, `ui_audit.py`, `cdp.py`,
`drag_source_probe.ps1`, `drag_exe_probe.ps1`, `nc_drag_probe.ps1`,
`exe_smoke_ui.ps1`). The 1.3.0 harnesses above replace them under `tmp/`.

## Bloat inventory

| Item | Origin | Why it is still here | Removal condition |
|---|---|---|---|
| `tools/bulk_test.py`, `tools/run_bg_convert.py`, `tools/verify_lrec.py` | Earlier workspace and bulk-test workflow | Useful reference for packet-level checks; not shipped | Move to an external scratch folder or rewrite before the next release cycle |
| `AGENTS.md` | Project-local agent rules | Gitignored by design; still useful locally | Update its doc map when docs move; never ship it |
| `bin/ffmpeg.exe`, `bin/tsdecode.exe` | Bundled runtime | Required by the exe build; gitignored because of size | Keep; record hashes in the release notes |
| `__pycache__/` | Python import cache | Regenerated automatically | Delete before archiving the source tree |
| `notes/PLAN.md`, `notes/AUDIO.md` (workspace) | Original design notes outside the repo | Source material for `docs/ROADMAP.md` and `docs/AUDIO.md` | Keep as private notes; do not link from the public README |
| `research/` (workspace) | Decompiled Linktivity classes and analysis | Reference for format questions | Keep outside the app repository |
| `platform/` (workspace) | Website, worker, backend | Separate git repository | Do not mix with the app repository |
| `tmp/` | Gitignored harnesses and scratch (`ui-harness`, `real-audit`, `pkg-smoke`, `samples`, build logs, test output) | Testing and release evidence only | Retain the harness scripts and sample fixtures listed under Experiments; delete run outputs, browser profiles, logs, and build logs after recording evidence |

## TODO / FIXME

| Location | Text | Owner | Next action |
|---|---|---|---|
| `l2m_ui.py` `add_files` | `webview.OPEN_DIALOG` is deprecated | maintainer | Switch to `webview.FileDialog.OPEN` when the minimum pywebview version is confirmed |
| `docs/AUDIO.md` | `m_voiceLimit` is not modeled | maintainer | Measure only if a real session drifts |
| `installer/L2M.iss` | Installer is unsigned | maintainer | Decide whether to buy a signing certificate |
| `docs/PERFORMANCE.md` | MP4 output is not byte-deterministic | maintainer | Keep comparing decoded content; do not add a hash-equality gate |

There are no `TODO` or `FIXME` comments in the production Python or JavaScript
source at the time of this audit. The entries above are documentation-level
follow-ups.

## Not for production

- `L2M_DEBUG=1` enables WebView2 developer tools and browser accelerators. It
  must never be set in a shipped shortcut or installer. Remote debugging is a
  separate WebView2 browser argument; do not ship that either.
- The 1.3.0 harnesses (`tmp/ui-harness/check_ui.py`,
  `tmp/real-audit/real_audit.py`, `tmp/real-audit/launch_source.py`,
  `tmp/pkg-smoke/smoke_pkg.ps1`) are test tools, not part of the app. They
  must not be packaged. The real-window audit replaces only `Api.add_files`;
  the packaged smoke harness drives the real native Open dialog through
  Win32 messages (`WM_CHAR` into the filename Edit, `BM_CLICK` on Open) and
  records the drag check as skipped only when the interactive desktop is
  locked.
- `tools/` scripts contain absolute paths from older workspaces and are not
  part of the build.
- The `notes/` and `research/` folders are outside the repository and must not
  be copied into a release archive.

## Cleanup log

- 2026-12-06 - Moved paid/trial archives to the Recycle Bin because the free
  edition is the only supported build; verified the workspace no longer lists
  them.
- 2026-12-06 - Removed old release folders and the unused `bin/ffprobe.exe`
  because the current build uses the minimal bundled ffmpeg and PyAV is
  available for audit-time inspection. The app never needed ffprobe.
- 2026-12-06 - Restored the old Linktivity Collaboration Player to
  `C:\CollaborationPlayer\recorder.exe` because it is reference material for
  format questions and was removed too aggressively earlier.
- 2026-12-06 - Deleted the corrupted `.git` directory and re-cloned the
  repository, preserving the clean working tree. `git fsck --full` reports no
  errors after the repair.
- 2026-12-06 - Restored the local CPython `Lib\textwrap.py`, which had been
  corrupted by 20,455 random bytes with NULs and blocked the exe build with
  `No module named 'textwrap'`. The replacement came from CPython 3.13.15 and
  hashes to
  `30F3D833950D53E168CC021961574B553F56AED84458712B2EB29C6495843D46`. The
  corrupt backup is at `%TEMP%\opencode\l2m-audit\textwrap.py.corrupt`; delete
  it once the release commit is in place.
- 2026-12-06 - Removed the silent-install test folder after the uninstaller
  succeeded, and kept the isolated `APPDATA` folders only under
  `%TEMP%\opencode\l2m-audit` so the real user config is untouched.
- 2026-12-06 - Rebuilt `dist/L2M.exe` and `dist/installer/L2M_Setup.exe` after
  the drag fix. They are build outputs, not committed. The canonical
  `C:\Users\Qusie\Desktop\L2M\L2M.exe` now matches the verified exe.
- 2026-12-28 - Recorded the 1.3.0 UI redesign evidence: headless harness
  356/356, real-window audit 375/375 with zero CDP/JS errors, packaged smoke
  70/70, and four fresh 984x741 README captures promoted to `assets/`
  (`screenshot.png` 156,181 B SHA-256
  `E6E652C193654405BFA57B991206437388DF4654C68CA9CE8379992DEFFECFA6`;
  `screenshot-ar.png` 153,499 B SHA-256
  `92CCFFAE7A0AA1E5C7C4C9D037849C3AC57FCFA91D7639D45A1C99679AEC6168`;
  `screenshot-progress.png` 191,067 B SHA-256
  `F3EFC10758A95DB10F3799BB643BDF114D938D54B756FB89989CE822E6271679`;
  `screenshot-progress-ar.png` 189,309 B SHA-256
  `E772563252CB8FEEA27CD2CD7441A86AB1333DB4E5D363752D3C3D9EF6D42F7F`).
- 2026-12-28 - Removed the stale `%TEMP%\opencode\l2m-audit` scratch tree
  left from the 1.2.2 sessions (it held only 667 empty directories and no
  files). The 1.3.0 harnesses live under `tmp/` instead.
- 2026-12-28 - Replaced the canonical `C:\Users\Qusie\Desktop\L2M\L2M.exe`
  with the verified 1.3.0 build (previous 1.2.2 exe SHA-256
  `567914674A0C9D40B0328392352F2F896FC30E76689657563E69134506549EB7`).
