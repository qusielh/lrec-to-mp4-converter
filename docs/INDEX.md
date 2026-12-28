# L2M - Documentation Index

- **Profile:** product
- **Status:** working
- **Last verified:** 2026-12-28 @ `f16e192` plus the 1.3.0 audit and packaged build; release commit `f16e192`, hash record `1d68e8d`; published as tag `v1.3.0`
- **Repository:** `C:\Users\Qusie\Desktop\L2M\lrec-to-mp4-converter` - https://github.com/qusielh/lrec-to-mp4-converter
- **Audience:** the maintainer, contributors, and anyone reviewing a release

## What this is

L2M is an unofficial Windows desktop app that converts Linktivity `.lrec`
lecture recordings into ordinary MP4 files. It exists because students at the Syrian
Virtual University receive recordings that only play inside an old Linktivity
Collaboration Player, which is inconvenient on phones, in normal video players,
and for long-term archiving. L2M reads the archive directly, rebuilds the
screen changes and the TrueSpeech audio, and muxes them with ffmpeg. Everything
runs locally; the app has no account, activation, telemetry, or usage limit.

## Reading order

1. `STATE.md` - what is true right now.
2. `WORKLOG.md` - what changed recently and why.
3. `DECISIONS.md` - why the current design exists.
4. `DEVNOTES.md` - experiments, bloat, and cleanup conditions.
5. `ARCHITECTURE.md` - how the pipeline and the UI fit together.
6. `AUDIO.md` - how voice packets become the MP4 audio track.
7. `ROADMAP.md` - planned audio and video improvements, and why they are slow.
8. `PERFORMANCE.md` - measured baselines and optimization results.
9. `SECURITY.md` - threat model and fixed findings.
10. `AUDIT.md` - the 2026-12-06 end-to-end audit with evidence.
11. `RELEASES.md` - what shipped and how it was verified.

The 1.3.0 changes are recorded in `DECISIONS.md` (ADR-0011 for the MIT
relicense and removed support surface, ADR-0012 for the stage pipeline),
`STATE.md`, `WORKLOG.md`, `RELEASES.md`, and `ARCHITECTURE.md`.

## Document map

| Document | Purpose | Status |
|---|---|---|
| `STATE.md` | Current truth, known issues, next actions | current |
| `WORKLOG.md` | Chronological history | current |
| `DECISIONS.md` | Durable rationale (append-only ADRs) | current |
| `DEVNOTES.md` | Experiments, bloat inventory, cleanup log | current |
| `ARCHITECTURE.md` | Components, data flow, invariants, failure modes | current |
| `AUDIO.md` | Audio decoding, timeline rules, mixing, limits | current |
| `ROADMAP.md` | Planned work and its constraints | current |
| `PERFORMANCE.md` | Baselines, before/after measurements, method | current |
| `SECURITY.md` | Threat model, findings, residual risk | current |
| `AUDIT.md` | Scope, findings, fixes, verification of the 2026-12-06 audit | current |
| `RELEASES.md` | Release contents, verification, rollback | current |

## Source layout

| Path | Contents |
|---|---|
| `l2m_engine.py` | Headless parser, renderer, audio mixer, encoder wrapper |
| `l2m_ui.py` | pywebview shell, API bridge, window lifecycle, config |
| `l2m_cli.py` | Two-argument command-line converter |
| `ui/` | Local HTML/CSS/JS front end, bilingual English/Arabic |
| `bin/` | Bundled `ffmpeg.exe` and `tsdecode.exe` (not tracked by git) |
| `tests/` | Regression suite for parser, naming, audio schedule, PNG output |
| `installer/` | Inno Setup script |
| `assets/` | Icon and README screenshots |

## Conventions

- The engine is the production path for both the desktop app and the CLI.
  Changes to conversion behavior belong in `l2m_engine.py`, not in the UI.
- The UI must never block the webview thread. Long work runs in the conversion
  thread and reports through `poll_events`.
- Output quality is a product promise. Performance work may only change a path
  when the decoded output is proven identical, or when the change is a pure
  responsiveness improvement.
- Documentation changes in the same commit as the code they describe.
