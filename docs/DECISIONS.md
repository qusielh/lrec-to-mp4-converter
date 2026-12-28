# Decisions

Append-only. One entry per decision. Supersede, never delete.

## ADR-0001 - Preserve the recorder's 400 ms voice-gap rule

- **Date:** 2026-09-01 (backfilled)
- **Status:** accepted
- **Supersedes:** none
- **Context:** Linktivity voice packets are not evenly spaced. The original
  player ignores waits shorter than `m_voiceGap` so continuous speech does not
  click at every packet boundary, and preserves longer waits so pauses stay in
  sync with the screen. L2M must reproduce that timeline or the audio drifts
  against the video.
- **Options considered:**
  1. Place every packet at its raw timestamp - pros: simple; cons: audible
     clicks and unnatural gaps at every packet boundary, unlike the player.
  2. Join every gap - pros: continuous speech; cons: roughly nine minutes
     shorter than the video on the reference session, so audio and video
     diverge.
  3. Use the player's 400 ms threshold with `>=` - pros: measured parity;
     cons: requires knowing the exact comparison direction.
  4. Use a 1000 ms threshold - pros: joins more gaps; cons: a temporary build
     moved the 942 ms gap at 17:40 and was audibly wrong.
- **Decision:** `VOICE_GAP_MS = 400`; gaps `< 400 ms` are joined, gaps
  `>= 400 ms` are preserved. No packet is dropped or duplicated.
- **Why:** Loopback recordings of the real player showed 0-360 ms joined and
  480 ms, 942 ms, 1000 ms, and 1100 ms preserved. The comparison is `>=`
  because the player skips the wait only when the gap is strictly less than
  `m_voiceGap`.
- **Consequences:** Audio stays aligned with the original recording. The engine
  cannot "compress" silence to make the file shorter without retiming video.
- **What would change our mind:** A recorded counterexample from the real player
  where a gap at or above 400 ms is joined, or a gap below 400 ms is preserved.
- **Evidence:** `docs/AUDIO.md` section 4; the deferred listening test in
  `docs/ROADMAP.md`; `_audio_schedule` in `l2m_engine.py`; WAV md5
  `7ccb102ab9cf32b2c2e333baebcc3306` reproduced by the rewritten mixer.

## ADR-0002 - Write 8-bit palette frames as indexed PNGs

- **Date:** 2026-12-06
- **Status:** accepted
- **Supersedes:** none
- **Context:** Most Linktivity viewport frames are 8-bit indexed images. The
  renderer expanded each frame to RGB and compressed it, which cost CPU and
  disk without adding information.
- **Options considered:**
  1. Keep RGB PNGs - pros: one code path; cons: about 2.4x slower and 1.7x
     larger for no visual gain.
  2. Write indexed PNGs for `bpp == 1`, keep RGB for other depths - pros:
     identical decoded pixels, less CPU, less disk; cons: two output paths and
     a palette that must be preserved exactly.
  3. Switch to JPEG or another lossy format - pros: smaller; cons: visible
     artifacts around text and a change in output quality.
- **Decision:** Write indexed PNGs when `bpp == 1`; keep the RGB path for
  16/24/32-bit frames. Normalise every frame to RGB24 in the encoder filter
  (`format=rgb24,pad=...`) so palette and RGB inputs take the same conversion
  path.
- **Why:** It is a pure representation change at the pixel level. The decoded
  pixels are the same, and the encoder still receives the same image. The
  explicit RGB24 filter matters: without it, the bundled ffmpeg converts a
  palette PNG to YUV through a different path and changes a few channel values,
  which changed the MP4 by about 0.2%.
- **Consequences:** Render time and temporary disk use fall sharply. The PNG
  writer must keep the PLTE chunk in the exact palette order, and a future
  change to `_png_write` must preserve that. The filter adds a cheap RGB
  conversion before padding; it does not change the output quality target.
- **What would change our mind:** Any decoded pixel difference, or a frame
  depth where indexed output changes colour.
- **Evidence:** Full 3,795-frame comparison on 2026-12-06: 0 differences, max
  channel delta 0, render 82.596 s -> 19.720 s, PNGs 236.9 MB -> 141.1 MB.
  A five-frame encode of indexed frames without the filter was 280,336 bytes
  versus 282,895 for RGB; with `format=rgb24` the indexed encode was
  byte-identical to RGB (md5 `3bf06b6cc18f922fe28f666bbc26601c`).
  `tests/test_engine.py::PngTests`.

## ADR-0003 - Mix audio in one master track

- **Date:** 2026-12-06
- **Status:** accepted
- **Supersedes:** none
- **Context:** The previous mixer allocated one full-length float track per
  sender, then summed them. On a long session with several senders this
  duplicated memory and made the audio phase the memory peak.
- **Options considered:**
  1. Keep per-sender tracks - pros: simple; cons: peak memory grows with
     speakers and session length.
  2. Compute schedules first, allocate one master track, and add each decoded
     sender into it - pros: same arithmetic order per sender, much lower peak;
     cons: slightly more bookkeeping.
  3. Stream and mix on the fly - pros: lowest memory; cons: more complex, and
     cancellation/seek behavior needs rework.
- **Decision:** Two-pass mix: compute every sender's schedule and the master
  length, allocate one float32 master, add each sender's decoded samples, then
  write the WAV in chunks.
- **Why:** It preserves the exact sum and the same float32 arithmetic while
  removing the per-sender full-length allocations. The WAV is byte-identical,
  which is the strongest possible check.
- **Consequences:** Peak memory no longer scales with the number of senders.
  The master still scales with session length, which is unavoidable for a
  single WAV output.
- **What would change our mind:** A byte difference in the WAV, or a session so
  long that the master itself no longer fits in memory.
- **Evidence:** WAV md5 `7ccb102ab9cf32b2c2e333baebcc3306` before and after;
  audio phase 2.638 s -> 1.903 s in the final benchmark; peak 626.0 MB ->
  355.7 MB with this change alone, then 255.8 MB after the viewport release;
  `tests/test_engine.py::AudioTests`.

## ADR-0004 - Never overwrite an existing output or chat log

- **Date:** 2026-12-06
- **Status:** accepted
- **Supersedes:** none
- **Context:** A conversion could silently replace an MP4 the user already had,
  and the chat writer could replace a text file with the same stem. Users keep
  notes and re-convert the same lecture under the same name.
- **Options considered:**
  1. Overwrite - pros: predictable name; cons: data loss.
  2. Ask before overwriting - pros: explicit; cons: a dialog per file in a batch
     is hostile, and the engine is also used headless.
  3. Choose a unique name (`_2`, `_3`) - pros: no data loss, no prompts; cons:
     the filename can differ from the requested one, so the UI must report it.
  4. Fail - pros: safe; cons: a batch stops for a trivial reason.
- **Decision:** Pick the first free `<name>.mp4` / `<name>.txt` pair, create the
  partial file with `mkstemp`, move it into place without replacing an existing
  file, and create the chat log with exclusive create.
- **Why:** Data loss is irreversible; a suffix is a visible, harmless
  inconvenience. Exclusive create also closes the race between the existence
  check and the write.
- **Consequences:** Repeated conversions accumulate numbered files. The UI logs
  "Saved as ..." when the final name differs from the planned one.
- **What would change our mind:** A product decision to add an explicit
  overwrite mode with confirmation.
- **Evidence:** `_unique_output`, `write_chat_txt`, and `convert_one` in
  `l2m_engine.py`; `tests/test_engine.py::NamingTests`.

## ADR-0005 - Cache-bust local UI assets with the app version

- **Date:** 2026-12-06
- **Status:** accepted
- **Supersedes:** none
- **Context:** After an update, WebView2 kept executing the previous
  `app_common.js`. The local server returned the new file, but the browser
  answered from its disk cache. The symptom was `ReferenceError: pollTimer is
  not defined`, which broke progress updates in a build that contained the fix.
- **Options considered:**
  1. Disable the WebView2 cache - pros: always fresh; cons: slower startup and
     no control over the user-data folder.
  2. Send `Cache-Control: no-store` - pros: standard; cons: pywebview's internal
     server owns the headers, and the browser may still reuse an entry.
  3. Add `?v=<version>` to the page and every asset - pros: deterministic,
     works with the existing server; cons: the version must be kept in sync in
     two places.
  4. Clear the cache on startup - pros: no URL changes; cons: heavier startup
     and it can delete unrelated state.
- **Decision:** `APP_VERSION = "1.2.2"` in `l2m_ui.py` versions the page URL;
  `ui/index.html` versions `style.css`, `app_common.js`, and `app.js` with the
  same value.
- **Why:** A URL that changes with the release cannot resolve to a stale cache
  entry. It needs no server cooperation and no destructive cache clearing.
- **Consequences:** Every release must bump the version in `l2m_ui.py`,
  `ui/index.html`, `version_info.txt`, and `installer/L2M.iss`. This is now part
  of the release checklist.
- **What would change our mind:** A packaging change that removes the internal
  HTTP server, or a server that reliably sends immutable no-store headers.
- **Evidence:** The stale run raised `ReferenceError: pollTimer is not defined`
  while `http://127.0.0.1:42001/app_common.js` contained `pollTimer`; after the
  change the target was `.../index.html?v=1.2.2` and `typeof pollTimer` was
  defined.

## ADR-0006 - Trust only the real pywebview HWND for drag and rounding

- **Date:** 2026-12-06
- **Status:** accepted; drag behavior superseded by ADR-0010
- **Supersedes:** none
- **Context:** The window lookup fell back to `FindWindowW(None, "L2M")` when
  the native handle was unavailable. Any other process, including a second
  instance, can own a window with that title; dragging or rounding the wrong
  window is worse than doing neither.
- **Options considered:**
  1. Keep the title fallback - pros: works when pywebview does not expose the
     handle; cons: can target the wrong window.
  2. Use only `window.native.Handle` - pros: correct identity; cons: drag and
     rounding silently do nothing if pywebview has not created the handle yet.
  3. Enumerate windows by process ID and class - pros: no title dependency;
     cons: more code and still a guess about which top-level window is right.
- **Decision:** Use only the pywebview handle; return 0 when it is not
  available, and let the JS drag path remain disabled.
- **Why:** Correctness beats a cosmetic fallback. The handle is created before
  the delayed rounding/drag setup runs in normal launches.
- **Consequences:** On an unusual pywebview failure the window is square and
  cannot be dragged by the header, but the app never moves another window.
- **What would change our mind:** A supported pywebview API that exposes the
  top-level handle earlier, or evidence that the handle is unavailable on a
  supported configuration.
- **Evidence:** `_window_hwnd` in `l2m_ui.py`; the UI audit recorded a valid
  HWND on 2026-12-06. The `nativeDrag` flag it also recorded was removed by
  ADR-0010.
- **Note:** The drag half of this decision was superseded the same day by
  ADR-0010. The HWND rule still applies to rounded corners.

## ADR-0007 - Accept only http(s) support URLs from config

- **Date:** 2026-12-06
- **Status:** accepted
- **Supersedes:** none
- **Context:** `gui.json` is a local text file. A `support_url` value was passed
  to `webbrowser.open`, which can hand `file:`, `javascript:`, or a registered
  custom scheme to the shell.
- **Options considered:**
  1. Trust the config - pros: none; cons: an edited or synced file can open an
     arbitrary local file or protocol handler.
  2. Validate the scheme against `http(s)` - pros: small and sufficient; cons:
     none for the intended use.
  3. Remove the config key - pros: simplest; cons: loses the ability to point a
     build at a different support page without a rebuild.
- **Decision:** Use the configured URL only when it starts with `http://` or
  `https://`; otherwise fall back to `DEFAULT_SUPPORT`.
- **Why:** The support button only needs a web page. Restricting the scheme
  removes a shell-injection surface at no product cost.
- **Consequences:** A malformed support URL silently uses the default, which is
  the safe behavior.
- **What would change our mind:** A legitimate non-web support target with a
  documented, reviewed handler.
- **Evidence:** `Api.__init__` in `l2m_ui.py`; `docs/SECURITY.md`.

## ADR-0008 - Optimize only paths with identical output

- **Date:** 2026-12-06
- **Status:** accepted
- **Supersedes:** none
- **Context:** The audit was asked to make conversion faster without ruining
  output. The encoder is the largest phase (about 140 s of a 242 s baseline),
  so the tempting change is a faster x264 preset or a higher CRF.
- **Options considered:**
  1. Lower quality (faster preset, higher CRF, lower resolution) - pros: large
     speedup; cons: visible text artifacts and a broken quality promise.
  2. Optimize representation and memory only (indexed PNG, master mix, viewport
     release) - pros: measurable speed and memory gains with identical decoded
     output; cons: encoder remains the bottleneck.
  3. Add hardware encoding (NVENC/QSV/AMF) - pros: potentially much faster;
     cons: device-dependent quality and availability, not verifiable on all
     target machines in this audit.
- **Decision:** Keep `libx264`, `veryfast`, CRF 20, high profile, level 4.1,
  `yuv420p`, AAC 128k, 48 kHz mono. Optimize only paths proven pixel- or
  byte-identical. Treat hardware encoding as roadmap work with per-device
  validation.
- **Why:** Students archive lectures for years; text legibility and predictable
  output matter more than shaving seconds. The proven optimizations cut the
  phase sum by 29.6%, render time by 77%, and peak memory by 59% (626.0 MB to
  255.8 MB).
- **Consequences:** Encoding stays the dominant cost. The README must explain
  why a one-hour recording is not instant.
- **What would change our mind:** A blind comparison on real lecture frames
  where a faster preset is indistinguishable, or a hardware encoder that
  produces equivalent quality on the supported device matrix.
- **Evidence:** `encode_mp4` in `l2m_engine.py`; `docs/PERFORMANCE.md`.

## ADR-0009 - Defer packet-type-aware gap classification

- **Date:** 2026-12-06
- **Status:** proposed
- **Supersedes:** none
- **Context:** Voice packets carry a type byte. Type 4 appears on 156 of 162
  packets that follow a gap of 400 ms or more, which suggests it marks the
  start of a new talk spurt. Joining the remaining type-1 gaps could remove
  unnatural pauses, but the evidence is statistical, not perceptual.
- **Options considered:**
  1. Implement the type rule now - pros: less silence; cons: risk of cutting
     real pauses and desynchronizing audio from video.
  2. Run a listening test (gap lab) first - pros: evidence before behavior
     change; cons: manual work and time.
  3. Leave the gap rule unchanged - pros: safe; cons: keeps some long pauses.
- **Decision:** Do not change `VOICE_GAP_MS` or add type-aware joining until a
  blind listening test labels the candidate gaps. The test design is in
  `docs/ROADMAP.md`.
- **Why:** A statistical correlation is not proof that a gap is inaudible or
  unwanted. The current behavior is verified recorder parity.
- **Consequences:** Audio keeps the original pauses for now. Any future change
  must keep the timeline anchored and re-run the WAV/video sync checks.
- **What would change our mind:** Gap-lab labels that agree with the type rule,
  or a recorded counterexample from the player.
- **Evidence:** `docs/ROADMAP.md`; the pulse-type counts and the 17:40 example
  in the deferred plan; ADR-0001.

## ADR-0010 - Use pywebview's drag region instead of the Win32 move loop

- **Date:** 2026-12-06
- **Status:** accepted
- **Supersedes:** ADR-0006 (the drag behavior only; the HWND rule remains for
  rounded corners)
- **Context:** The header previously used WebView2's `app-region: drag` support
  and a `WM_NCLBUTTONDOWN` fallback that was disabled whenever the native path
  reported success. On the packaged 1.2.2 exe the header did not move: the
  window was foreground, the drag bar was found, and a direct
  `WM_NCLBUTTONDOWN` posted by the test harness moved the window 120x60 px, but
  a normal drag did not. The app's synchronous `SendMessage` from pywebview's
  HTTP API thread returned True without moving the window; posting the same
  message from the app's own HTTP thread also failed. The common factor is
  WebView2's mouse capture during the header mousedown: the OS move loop starts
  but never receives the move events, leaving the window stuck under the
  pointer. The native `app-region` path also did not perform a real drag.
- **Options considered:**
  1. Keep `app-region` plus the Win32 fallback - cons: the packaged exe did not
     move, and the window looked stuck; a synthetic test cannot prove the
     native path works.
  2. Post `WM_NCLBUTTONDOWN` from the app thread and wait for the button - cons:
     tested; still no movement, for the capture reason above.
  3. Write a custom JS drag that calls a new `move_window` API on every pointer
     move - pros: full control; cons: duplicates a supported pywebview feature,
     more code, more edge cases (mouseup outside the window, DPI).
  4. Use pywebview's bundled drag region (`pywebview-drag-region`) with
     `easy_drag=False` - pros: supported path, moves the window with
     `SetWindowPos` on each pointer move, only the header drags; cons: one API
     call per pointer move while dragging, and the behavior must be re-tested
     after a pywebview upgrade.
- **Decision:** Mark only the header with `pywebview-drag-region`, keep
  pywebview's `easy_drag` off so the rest of the window stays interactive,
  remove the `app-region` CSS, remove the Win32 move loop and the `start_drag`
  API, and keep a small `mousedown` listener only to toggle the `.dragging`
  paint suppression.
- **Why:** It is the only drag path that moved the packaged window under the
  same synthetic input that reproduced the failure. It avoids the WebView2
  capture conflict entirely and uses pywebview's tested `window.move`, so the
  app does not carry a second drag implementation.
- **Consequences:** Window dragging now depends on pywebview's drag region. The
  release smoke test must drag the packaged exe by its header. The `.dragging`
  class can remain if a mouseup is lost outside the window; it only disables
  transitions and backdrop filters, so the cost is cosmetic until the next
  mouseup. Per-move IPC is acceptable for a drag; it is not on the conversion
  path.
- **What would change our mind:** A pywebview/WebView2 release where
  `app-region: drag` is proven on the packaged exe without swallowing the move
  events, or measurements showing the per-move IPC lags on the low-end target
  hardware.
- **Evidence:** Source and packaged-exe drag probes both moved the window
  120x60 px on 2026-12-06; `ui/index.html` (drag region), `ui/app_common.js`
  (class toggle only), `l2m_ui.py` (no `start_drag`); `docs/AUDIT.md`.

## ADR-0011 - Relicense under MIT and remove the support surface

- **Date:** 2026-12-28
- **Status:** accepted
- **Supersedes:** ADR-0007 (the config support URL is removed, so its
  validation rule no longer applies)
- **Context:** 1.2.2 shipped under the PolyForm Noncommercial License with a
  "free edition" label and an optional Support button. The button opened a
  `support_url` from `gui.json` or the `DEFAULT_SUPPORT` platform page, and the
  README mentioned donations and commercial licensing. By 1.3.0 the hosted
  platform was gone, and the app is a single-purpose offline converter with
  no paid tier to separate from a "free edition".
- **Options considered:**
  1. Keep PolyForm and the support button - pros: no license change; cons:
     a dead external link, confusing "free edition" wording, and noncommercial
     restrictions on a small local utility.
  2. Keep PolyForm, remove only the support button - pros: smaller diff; cons:
     the licensing mismatch stays.
  3. Relicense under MIT and remove the support surface - pros: simple,
     permissive license that matches the project's intent; no outbound link
     the user did not ask for; less code; cons: commercial reuse is allowed and
     the support entry point is gone.
- **Decision:** Replace the PolyForm license with the MIT License. Delete
  `DEFAULT_SUPPORT`, the `support_url` config handling, `Api.open_support`,
  the Support button and its modal, related CSS and translation strings, and
  the "(free edition)" wording in the installer script, spec docstring, and
  README. The only outbound action left is the title-bar GitHub button, which
  opens the hard-coded `GITHUB_URL`. Inno Setup's `AppSupportURL` metadata
  still points at the GitHub issues page; it is installer metadata, not an
  app surface.
- **Why:** MIT is the simplest honest license for a local utility. Removing
  the support surface also removes a config-dependent outbound URL and the
  last place the app claimed an edition or a paid tier. No conversion feature
  or output changes.
- **Consequences:** Anyone may use, modify, and redistribute L2M under MIT,
  including commercially, provided the copyright and license notice stay.
  Existing `gui.json` files may still contain a `support_url` key; it is never
  read and is harmless. The API surface is fixed at 17 methods, and the real
  UI audit asserts that `free`, `support`, `donate`, and `edition` do not
  appear in the rendered window. `README.md` contains none of those words.
- **What would change our mind:** A hosted service or paid offering attached
  to the app, or a reason to restrict redistribution again.
- **Evidence:** `LICENSE` (MIT); `l2m_ui.py` (`Api` methods); `ui/index.html`,
  `ui/app_common.js`, `ui/style.css`; `README.md`; `installer/L2M.iss`;
  `L2M.spec`; `version_info.txt`; 2026-12-28 UI audit `apiKeys` list and
  `words` snapshot.

## ADR-0012 - Derive the live stage pipeline from the engine log

- **Date:** 2026-12-28
- **Status:** accepted
- **Supersedes:** none
- **Context:** The 1.2.2 interface was one dark flat window with a plain log
  box under a static "LOG" header. Nothing told the user which conversion
  phase was running except the changeless busy status and the raw log text.
  The owner asked for the interface to be slightly more colorful, sharper,
  and cleaner, including the log, with stages that light up in a creative
  way. The engine already emits a fixed set of phase lines, and the change
  was meant to stay UI-only.
- **Options considered:**
  1. Add structured stage events to the engine and bridge - pros: exact
     phase state and sub-step progress; cons: changes the engine and API
     surface, larger test matrix, and risks touching the conversion path for
     a presentation feature.
  2. Derive stage state in the front end from the existing log prefixes -
     pros: zero engine and IPC changes, the log is already the single source
     of truth, works for every failure and stop path the engine reports;
     cons: the mapping is coupled to the log wording.
  3. CSS-only decoration - pros: smallest diff; cons: no real state, stages
     would not reflect progress or failure.
- **Decision:** Put four fixed stages (Read, Frames, Audio, Encode) and the
  activity log in one `.console` card. The front end maps existing log lines
  to stage transitions and log kinds:
  `Reading ` -> `read` active; `Saving screen changes` -> `render`;
  `Decoding audio` -> `audio`; `Writing MP4` -> `encode`;
  `Done:` -> all done; `ERROR:` -> active stage failed; the `st.stopped`
  status halts the active stage. Every log line gets `data-kind` (`read`,
  `render`, `detail`, `audio`, `encode`, `done`, `ok`, `warn`, `error`,
  `info`) that colors its marker and text. File rows mirror their dot state
  with `is-active`, `is-done`, or `is-fail` classes that tint the row,
  border, and `.mp4` chip and survive a language re-render.
- **Why:** The engine log lines already drive every conversion outcome, so
  deriving stage state keeps the engine and bridge untouched and cannot
  disagree with the log. The design stays LTR in both languages with Arabic
  text laid out RTL, re-translates stage labels and the empty-log hint when
  the language changes, and respects `prefers-reduced-motion`.
- **Consequences:** The log prefixes in `l2m_engine.py` are now a UI
  contract. Any change to `Reading `, `Saving screen changes`, `Decoding
  audio`, `Writing MP4`, `Done:`, `Chat log:`, `Saved as `, `ERROR:`, or the
  indented detail line requires updating `noteStageFromLog` and `logKind` in
  `ui/app_common.js`, plus the UI checks. The palette uses layered
  indigo/cyan/violet/mint gradients, crisp borders, and a spectrum top
  hairline instead of flat panels, with a four-color progress bar.
- **What would change our mind:** The engine starts emitting structured phase
  events, or a stage needs its own sub-step progress that cannot be inferred
  from one log line.
- **Evidence:** `ui/index.html` (`.console`, `.stages`, `.stage`),
  `ui/app_common.js` (`STAGE_ORDER`, `noteStageFromLog`, `logKind`,
  `STAGE` transitions), `ui/style.css` (stage hues, `.logline[data-kind]`,
  row state tints, reduced-motion block); headless harness 356/356 and
  real-window audit 375/375 on 2026-12-28 with English and Arabic snapshots;
  recaptured 984x741 screenshots in `assets/`.
