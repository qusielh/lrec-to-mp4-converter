# Architecture

## Overview

L2M is a single-process Windows desktop app with a local web front end. The
conversion engine is headless Python; the UI is a pywebview window that loads
local HTML/CSS/JavaScript and talks to Python through pywebview's JS API. A
recording moves through four phases: parse, render, audio, and encode. Each
phase writes into a per-conversion temporary folder, and the finished MP4 is
moved into the destination folder next to a chat log.

There is no server component, account system, database, or network dependency
in the conversion path. The bundled `ffmpeg.exe` and `tsdecode.exe` are the only
external programs.

## Components

| Component | Responsibility | Location |
|---|---|---|
| `l2m_engine.py` | Parse `.lrec`, render frames, decode/mix voice, write chat log, run ffmpeg, choose safe output names | `l2m_engine.py` |
| `l2m_ui.py` | pywebview window, JS API, config, clipboard, window rounding and drag-region wiring, conversion thread, shutdown | `l2m_ui.py` |
| `l2m_cli.py` | Two-argument converter for scripts and manual checks | `l2m_cli.py` |
| Front end | Bilingual UI, file list, progress, stage pipeline, activity log, language switch | `ui/index.html`, `ui/app_common.js`, `ui/app.js`, `ui/style.css` |
| Tests | Parser, naming, chat, audio schedule, PNG regression | `tests/test_engine.py` |
| Installer | Inno Setup packaging and WebView2 prerequisite | `installer/L2M.iss` |
| Bundled tools | TrueSpeech decoder and ffmpeg | `bin/tsdecode.exe`, `bin/ffmpeg.exe` |

## Data flow

```text
.lrec file
   |
   v
parse_lrec()  ->  [(timestamp, control, payload), ...]
   |
   +--> render_frames()  ->  frames/f%06d.png + frames.ffconcat
   |
   +--> build_audio()    ->  audio_full.wav (8000 Hz mono s16)
   |
   +--> write_chat_txt() ->  <name>.txt (after the MP4 is in place)
   |
   v
encode_mp4()  ->  <name>.part.mp4  ->  <name>.mp4
```

### Parse

`parse_lrec` reads the whole file. Each record has an 8-byte timestamp, a
24-bit size, a 16-bit control type, a 16-bit flag field, and a payload. The
parser applies the XOR mask when the buffer-encrypted flag is set, inflates
compressed payloads with a hard output limit, and validates every offset. It
returns tuples of `(timestamp_ms, control, payload_bytes)`. Control types used
by the converter are `CHAT` (1), `VOICE` (2), and `VIEWPORT` (3); `MANAGER` (0)
and `SUPERVISOR` (8) are ignored by the renderer.

### Render

`render_frames` replays viewport records in order. A viewport payload is a
sequence of commands:

| Type | Meaning |
|---|---|
| 11 | Screen header: width, height, bits per pixel, RGB masks |
| 2 | 256-entry palette (BGRA) |
| 0 | Dirty rectangle: x, y, width, height, byte count, pixel bytes |
| 33 | No-op / marker |

Dirty rectangles are copied into a full framebuffer. A frame is written only
when the visible bytes changed, so the output is a sparse timeline of screen
changes, not 30 fps. Each frame becomes a PNG; the durations are written to an
`ffconcat` file with the timestamp of the next change.

For 8-bit frames the PNG is indexed: the palette is written as PLTE and the
framebuffer as one byte per pixel. For 16-bit frames the RGB masks are applied;
for 24/32-bit frames the channel order is reversed. The encoder later pads odd
dimensions to even numbers for `yuv420p`.

### Audio

`build_audio` groups voice packets by connection, decodes each sender with
`tsdecode.exe` (falling back to a raw TrueSpeech WAV plus ffmpeg), removes the
22-sample decoder prime, and places 240 ms packets on a timeline using the
recorder's 400 ms gap rule. All senders are summed into one float32 master
track, clipped to 16-bit, and written as `audio_full.wav`. Details are in
`docs/AUDIO.md`.

### Encode

`encode_mp4` runs ffmpeg with the concat demuxer for the frames and the WAV as
the second input. It uses `-fps_mode vfr`, normalises every frame to RGB24
before padding to even dimensions, encodes H.264 with `libx264` (`veryfast`,
CRF 20, high profile, level 4.1, `yuv420p`), and AAC at 128 kbit/s, 48 kHz
mono, trimming the audio at the first frame timestamp. The RGB24 step keeps
palette PNGs on the same conversion path as RGB PNGs. Progress is parsed from
`-progress pipe:1`. The encoder runs below normal priority with no console
window.

### UI bridge

The front end calls Python through `window.pywebview.api`. The API exposes 17
methods: `add_files`, `boot`, `cancel`, `choose_output_dir`, `clear_files`,
`close`, `copy_text`, `get_clipboard`, `minimize`, `on_window_closing`,
`open_folder`, `open_github`, `poll_events`, `remove_file`, `rename_file`,
`set_lang`, and `start`. There is no support or donation endpoint. The API
pushes events into a `queue.Queue`; the front end polls `poll_events` every
140 ms while busy and every 700 ms while idle. Events are dictionaries with a
`type`: `status`, `progress`, `log`, `fstate`, `busy`, `outdir`, `filetitle`,
`clear-log`, `toast`. Status events carry a translation key and parameters, not
a rendered string, so the front end can re-translate the current state when the
language changes.

### Interface

The window is a frameless 1000x780 pywebview window (984x741 outer size at
96 DPI) loading the bundled local page `ui/index.html?v=<APP_VERSION>`. The
layout stays LTR in both languages; Arabic text runs RTL inside it. The
interface has four areas: a title bar with the brand mark, GitHub, language,
minimize, and close buttons; a recordings list whose rows hold a state dot, an
editable output name, a colored `.mp4` chip, and a remove button; a convert
action row with the Convert, Stop, Open folder, and output-folder buttons plus
the status text; and a single `.console` card that combines the four-stage
pipeline with the activity log, above a footer with the version.

The stage pipeline (`Read`, `Frames`, `Audio`, `Encode`) is display-only. The
front end derives its state from the engine's existing log lines, which remain
the single source of truth: `Reading ` resets and activates Read; `Saving
screen changes` advances to Frames; `Decoding audio` to Audio; `Writing MP4`
to Encode; `Done:` marks every stage done; `ERROR:` marks the active stage
failed; and the `st.stopped` status halts the active stage with amber pause
bars. Completed stages show a check, the active stage gets a glowing node and
an expanding ring, connector rails light between completed stages, and the
stage labels keep their per-stage hue (`read` cyan, `render` violet, `audio`
amber, `encode` pink). The stage labels, the console aria label, and the
empty-log hint are localized and re-render on a language switch mid-run.

Each log line is appended as a `.logline` element with a `data-kind` attribute
(`read`, `render`, `detail`, `audio`, `encode`, `done`, `ok`, `warn`,
`error`, `info`) so phase lines, detail lines, the chat-log result, saved-name
warnings, and errors are visually distinct. The log keeps at most 400 lines
and stays pinned to the bottom only when the user has not scrolled up. File
rows carry `is-active`, `is-done`, or `is-fail` in addition to the dot state,
and the classes survive a language re-render because `markFile` reads
`state.marks`.

## Invariants

- **The engine never writes a rendered string into status state.** It emits a
  key plus parameters; the front end renders it. Breaking this freezes the
  status in the old language after a switch.
- **A frame file is written only after the framebuffer actually changed.**
  Breaking this inflates the render and encode time without adding information.
- **Packet placement is monotonic.** `_audio_schedule` never moves a packet
  earlier than the current cursor; a change that does would desynchronize
  speech from the screen.
- **The audio timeline starts at the first video frame after muxing.** The WAV
  may contain earlier silence; `atrim=start=t0` removes it.
- **An existing MP4 or chat log is never replaced.** Every output path is
  chosen to be free, and the final rename does not overwrite.
- **The temporary folder is removed on every exit path.** Cancellation, parse
  failure, encoder failure, and normal completion all pass through the same
  `finally` block.
- **Closing the window stops ffmpeg.** The closing handler sets `cancelled`,
  kills `CURRENT["proc"]`, and joins the conversion thread.
- **UI assets are versioned.** The page and every asset carry the same `?v=`
  value, so a browser cache cannot mix two releases.
- **Stage state follows the engine log.** `noteStageFromLog` and `logKind` in
  `ui/app_common.js` are the only mapping from engine log lines to the stage
  pipeline and log colors. Changing a phase prefix in `l2m_engine.py` without
  updating that mapping leaves the pipeline stuck on an earlier stage.
- **A new conversion clears the previous toast.** `hideToast()` runs when
  `start` accepts a run, so an earlier "converted" or failure toast cannot be
  mistaken for the new run's result.

## Failure modes

| Failure | Symptom | Detection | Recovery |
|---|---|---|---|
| Truncated or corrupt `.lrec` | "This file is not a valid Linktivity recording." | Parser raises `ValueError`; conversion catches it | User re-downloads or re-exports the recording |
| No viewport frames | "No screen frames found in this recording." | `render_frames` returns `None` | File is audio-only or damaged; unsupported |
| No voice packets | Video without audio | `build_audio` returns `None`; encoder adds `-an` | Expected for silent sessions |
| ffmpeg missing or fails | Error log with the last ffmpeg lines | Non-zero return code | Reinstall; the exe bundles ffmpeg |
| Encoder killed by Stop or close | `Stopped`, part file removed | `Cancelled` exception and `finally` cleanup | Re-run when ready |
| Existing output name | `Saved as <name>_2.mp4` in the log | `_unique_output` / rename loop | None needed |
| WebView2 stale cache | Old JS runs after an update; a `ReferenceError` in the console | Versioned URLs; verify the target URL | Reinstall or bump `APP_VERSION` |
| WebView2 missing | Installer offers the Microsoft download page | Installer check | Install WebView2 Runtime |
| Invalid config JSON / BOM | Defaults used; no crash | `_load_config` catches `OSError`/`ValueError`, reads `utf-8-sig` | Delete or fix `gui.json` |

## External dependencies

| Dependency | Why it is needed | Version | Risk |
|---|---|---|---|
| Python | Runtime for the source build | 3.13 in this workspace | MIT/PSF license; not shipped as a separate install in the exe |
| pywebview | Native window plus JS bridge | `>=5.0` | BSD-3; WebView2 runtime required |
| WebView2 Runtime | Chromium rendering on Windows | Evergreen | Microsoft license; usually present on Windows 10/11 |
| numpy | Framebuffer and audio math | `>=2.0` | BSD-3; bundled into the exe |
| ffmpeg | H.264/AAC muxing and TrueSpeech fallback | Bundled `bin/ffmpeg.exe` | LGPL/GPL depending on build; must keep license notices |
| tsdecode | TrueSpeech decoder | Bundled `bin/tsdecode.exe` | Local binary; provenance recorded in `docs/SECURITY.md` |
| PyInstaller | One-file exe | `>=6.0` | GPL with exception; build-time only |
| Inno Setup | Installer | Local install | Freeware; build-time only |

## Security boundaries

- `.lrec` files are untrusted input and are parsed with explicit limits.
- `gui.json` is a local file and is validated before use. It stores only the
  language and last folders; a legacy `support_url` key is ignored.
- The local HTTP server serves the bundled UI only. The app does not load
  remote pages in the webview, and developer tools are disabled unless
  `L2M_DEBUG` is set for development. The only outbound action is the GitHub
  button, which opens the hard-coded repository URL in the default browser.
- Output paths are constructed from sanitized names and never overwrite an
  existing file.
- The bundled binaries are the only executable code invoked by the engine, and
  they are invoked with argument lists, not a shell.

## Performance characteristics

- The encoder dominates a conversion: about 139 s of a 161 s run on the
  53-minute reference session. Rendering is about 20 s; parsing and audio are
  each under 2 s.
- Peak RSS is about 356 MB before the viewport-payload release, driven by the
  parsed records and the full-length float32 audio master. The viewport release
  lowers it further.
- Disk use during a conversion is dominated by the PNG frame set (141 MB on the
  reference session) plus the WAV and the growing MP4.
- The UI stays responsive because conversion runs off the webview thread, the
  encoder is below normal priority, and polling is adaptive.

## Testing strategy

- `python -m unittest discover -s tests -v` covers parser limits, naming,
  collision behavior, chat exclusivity, audio scheduling, and indexed PNG
  structure.
- Real-sample checks compare WAV and frame fingerprints before and after a
  change. A representation change must produce identical decoded output.
- UI checks run against the real window through the Chrome DevTools Protocol;
  only the native file picker is replaced, because automating a Windows dialog
  is unreliable.
- A release is smoke-tested from the built exe, not only from source.
