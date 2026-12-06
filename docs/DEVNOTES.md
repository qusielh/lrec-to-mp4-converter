# Development Notes

The cleanup map. Every experiment, temporary path, and piece of bloat is listed
here with a removal condition. If it is not listed, it will be forgotten.

## Experiments

| Item | Why it exists | Location | Cleanup condition | Status |
|---|---|---|---|---|
| Full-sample render comparison | Prove indexed PNGs are pixel-identical to RGB PNGs on all 3,795 frames | `%TEMP%\opencode\l2m-audit\full_render_check.py` | Kept until the 1.2.2 release is published | `working` |
| Encode determinism check | Compare two encodes of identical frames and WAV to explain the 8-byte and 115 KB size differences | `%TEMP%\opencode\l2m-audit\determinism.py` | Result recorded: run-to-run delta is 60 bytes; the 115 KB delta was the palette path, fixed with `format=rgb24` | `working` |
| UI audit harness | Drive the real window for screenshots and lifecycle checks; replaces only the native file picker | `%TEMP%\opencode\l2m-audit\audit_launch.py`, `ui_audit.py`, `cdp.py` | Keep as a reusable audit kit; do not ship | `working` |
| Packaged-exe drag and smoke harness | Reproduce the header drag, then drive the real native dialog, convert, and close through UI Automation | `%TEMP%\opencode\l2m-audit\drag_source_probe.ps1`, `drag_exe_probe.ps1`, `nc_drag_probe.ps1`, `exe_smoke_ui.ps1` | Keep until the next UI or pywebview change needs the same reproduction; do not ship | `working` |
| Gap lab | Blind listening test for type-aware gap joining | Not built; design in `ROADMAP.md` | Becomes an experiment only after the candidate clips are cut | `planned` |
| `tools/verify_lrec.py` | Packet/timestamp comparison against a reference MP4 | `tools/verify_lrec.py` | Replace with a maintained test or remove; it currently assumes a local `ffprobe.exe` that is no longer bundled | `deprecated` |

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
- The audit harness (`audit_launch.py`, `ui_audit.py`, `enc_audit_launch.py`,
  `enc_lifecycle.py`, `cdp.py`) replaces `Api.add_files`. It must not be
  packaged.
- The packaged-exe harness (`exe_smoke_ui.ps1`, `drag_exe_probe.ps1`,
  `drag_source_probe.ps1`, `nc_drag_probe.ps1`) drives the real native dialog
  and synthetic mouse input. It is a test tool, not part of the app.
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
