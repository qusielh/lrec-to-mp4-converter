# Performance

Measured results for the conversion pipeline. Every number below names the run
that produced it; unmeasured claims are not included.

## Machine and sample

| Item | Value |
|---|---|
| CPU | Intel Core i7-6700HQ, 4 cores / 8 threads, 2.6 GHz |
| RAM | 16 GB |
| OS | Windows 10 Home Single Language 19045, 64-bit |
| Disk free during audit | 101.9 GB of 511.4 GB on `C:` |
| Python | 3.13, numpy, psutil for sampling |
| Sample | `ENG_L1_C7_F25_S2_20261001191505954.lrec`, 13 MB |
| Session length | 3,190.47 s (53 min 10 s) |
| Records | 16,409 |
| Frames | 3,795 screen changes, 778x624 |
| Audio | 8 kHz mono TrueSpeech |

Peak RSS was sampled every 20 ms in a background thread. Wall-clock phase
times come from `time.perf_counter()` around the same engine functions the app
calls. Disk and CPU contention from Windows updates, antivirus, or a browser
can move these numbers; the relative results were stable across runs.

## Baseline (v1.2.1, before the audit fixes)

Source: `%TEMP%\opencode\l2m-audit\baseline-result.json`, 2026-12-06.

| Phase | Time |
|---|---|
| Parse | 0.536 s |
| Render | 81.570 s |
| Audio | 2.638 s |
| Encode | 140.173 s |
| Phase sum | 224.917 s |
| End-to-end baseline (with fingerprinting and cleanup) | 242.54 s |

| Result | Value |
|---|---|
| Peak RSS | 626.0 MB |
| Frames fingerprint | `dfff14ffeebab21ebe87e8bbabd6b587` |
| WAV fingerprint | `7ccb102ab9cf32b2c2e333baebcc3306` |
| MP4 | 56,010,325 bytes, md5 `197db22e2456f617fd9f640d1cf7b9d1` |

The encoder dominated: 140 s of the 225 s phase sum. Rendering was the second
cost at 82 s, almost all of it expanding 8-bit palette frames to RGB and
compressing the result.

## Change 1 - one master audio mix

Source: `%TEMP%\opencode\l2m-audit\after-result.json`, 2026-12-06. This run
contains the audio rewrite but not the indexed PNG renderer or the viewport
release.

| Phase | Before | After |
|---|---|---|
| Parse | 0.536 s | 0.540 s |
| Render (unchanged at this point) | 81.570 s | 84.092 s |
| Audio | 2.638 s | 1.941 s |
| Encode | 140.173 s | 138.782 s |
| Peak RSS | 626.0 MB | 355.7 MB |
| WAV | `7ccb102a...` | `7ccb102a...` (identical) |

The render difference is run-to-run noise; that code had not changed. The
audio phase fell by 0.7 s and the peak fell by 270 MB because the mixer no
longer allocates one full-length float track per sender. The WAV is
byte-identical, which is the strongest available correctness check.

## Change 2 - indexed PNG frames

Source: `%TEMP%\opencode\l2m-audit\full_render.out.log`, 2026-12-06. The same
3,795 frames were rendered by both implementations into separate folders, then
decoded and compared pixel by pixel.

| Measure | RGB PNG (old) | Indexed PNG (new) |
|---|---|---|
| Render time | 82.596 s | 19.720 s |
| PNG set size | 236.9 MB | 141.1 MB |
| Pixel differences | - | 0 of 3,795 |
| Maximum channel delta | - | 0 |

The output metadata (`w`, `h`, frame count, `t0`, `tlast`) was identical. This
is a representation change, not a quality change.

### Why the encoder filter is required

Palette PNGs and RGB PNGs decode to the same pixels in a normal decoder, but
the bundled ffmpeg converts them to YUV through different paths. A five-frame
sequence encode exposed the difference:

| Input | MP4 bytes | MD5 |
|---|---|---|
| Indexed PNG, no filter | 280,336 | `d6c690e907920ea4ba7e126d16a3ad1a` |
| RGB PNG | 282,895 | `3bf06b6cc18f922fe28f666bbc26601c` |
| Indexed PNG + `format=rgb24` | 282,895 | `3bf06b6cc18f922fe28f666bbc26601c` |

A lossless single-frame check showed the unfiltered palette path changed 313
of 485,472 pixels by up to 4/255 after decode. The difference is invisible in
practice, but it is still a change, so the encoder now normalises every frame
to RGB24 before padding and YUV conversion. With that filter, indexed and RGB
inputs produce byte-identical MP4s in the test.

## Final benchmark (production code after all fixes)

Source: `%TEMP%\opencode\l2m-audit\final-result.json`, 2026-12-06. This run
mirrors `convert_one`: parse, render, release viewport payloads, build audio,
encode with the RGB-normalised filter. Peak RSS is sampled across the whole
process, so it includes the frame-hash pass.

| Phase | Baseline | Final | Change |
|---|---|---|---|
| Parse | 0.536 s | 0.493 s | -0.043 s |
| Render | 81.570 s | 18.408 s | -77% |
| Audio | 2.638 s | 1.903 s | -28% |
| Encode | 140.173 s | 137.655 s | -1.8% |
| Phase sum | 224.917 s | 158.459 s | -29.6% |
| Peak RSS | 626.0 MB | 255.8 MB | -59% |
| MP4 bytes | 56,010,325 | 56,010,357 | +32 bytes |

The WAV fingerprint is still `7ccb102ab9cf32b2c2e333baebcc3306`. The frames
fingerprint is `492f0d5e3148e33769257a02c093ea54` only because indexed PNG
bytes differ from RGB PNG bytes; the decoded pixels are the 0-difference set
above.

The 32-byte MP4 difference is encoder/mux run-to-run variation, not a content
change. A controlled encode of the same frames and WAV twice produced
55,894,613 and 55,894,673 bytes, a 60-byte delta. MP4 output is therefore not
byte-deterministic, and the project does not claim that it is. Content parity
rests on the identical WAV, the pixel-identical frames, and the five-frame
filter test above.

### End-to-end production run

Source: `%TEMP%\opencode\l2m-audit\final-out\` and
`final-cli.elapsed.txt`, 2026-12-06. This is the two-argument CLI, which calls
the same `convert_one` as the app.

| Measure | Value |
|---|---|
| Wall clock | 159.28 s |
| MP4 | 56,010,317 bytes |
| Duration | 3,190.71 s |
| Video | H.264, 778x624, 3,796 decoded frames |
| Audio | AAC, 48 kHz, 149,565 packets, 153,154,080 samples |
| Decoded audio PCM MD5 | `dc377ad78836268af6ef8850ef870ff5` |
| Chat log | 59,047 bytes |

The decoded audio PCM hash matches the earlier UI-produced MP4 exactly, which
confirms that the encoder changes did not alter the soundtrack. The MP4 is 8
bytes smaller than the baseline, inside the same run-to-run variation band.
Against the 242.54 s baseline end-to-end figure, the final run is 34% faster.

### Memory after the viewport release

The parsed record list used to keep every viewport payload alive through the
audio phase. `convert_one` now drops viewport records before `build_audio`, so
only voice and chat records remain (12,610 of 16,409). The peak moved from
355.7 MB to **255.8 MB**, and the frame-render peak itself is 144.0 MB. The
remaining peak is the full-length float32 audio master, which is required for a
single WAV output.

## Determinism

Source: `%TEMP%\opencode\l2m-audit\determinism.json`, 2026-12-06.

| Run | Parse | Render | Audio | Encode | MP4 bytes |
|---|---|---|---|---|---|
| 1 | 0.492 s | 19.172 s | 1.815 s | 135.227 s | 55,894,613 |
| 2 | - | - | - | 133.033 s | 55,894,673 |

The two encodes used the same frame folder and WAV; only the encoder ran again.
The 60-byte size delta and different MD5 show that `libx264`/MP4 muxing is not
byte-reproducible in this setup. The files have the same duration and stream
layout. A release check should compare decoded content, not file hashes.

## Real UI run

Source: `%TEMP%\opencode\l2m-audit\ui-audit.json`, 2026-12-06.

| Measure | Value |
|---|---|
| Files | 53-minute session + 107.5 s sample |
| End-to-end time for both | 182.0 s |
| Large output | 55,894,581 bytes (palette path, before the RGB filter) |
| Small output | 1,548,070 bytes (before the RGB filter) |
| Status polling while busy | 140 ms |
| Status polling while idle | 700 ms |

The UI run used the real window, conversion thread, engine, and output writer.
Only the native file picker was replaced. The large MP4 in that run predates
the `format=rgb24` filter; the filter only changes the encoder's input
normalisation, and the UI code was unchanged.

## Final packaged build

Source: `%TEMP%\opencode\l2m-audit\exe-smoke-122\exe-smoke-ui.json` and the
source-UI run, 2026-12-06.

| Measure | Source UI | Packaged exe |
|---|---|---|
| Input | `hbj.lrec` | `hbj.lrec` |
| MP4 bytes | 1,550,139 | 1,550,119 |
| Duration | 107.522 s | 107.522 s |
| Video frames | 38 | 38 |
| AAC packets | 5,041 | 5,041 |
| Audio PCM md5 | `5bf402ef...` | `5bf402ef...` |
| Close leftovers | none | none |

The packaged run took 11.3 s end to end, including UI Automation driving the
native file dialog and reading the completion state. The source run's elapsed
time was not recorded in its evidence file; its output streams and audio
fingerprint are the comparison that matters. The two runs use the final
production code and produce the same decoded audio. The 20-byte file difference
is the encoder/muxer variation described above; it is not a content difference.
The packaged exe is 26,903,001 bytes at version `1.2.2.0`; the installer is
28,736,687 bytes and installs the same exe hash.

## Encoder cancellation

Source: `%TEMP%\opencode\l2m-audit\enc-lifecycle.json`, 2026-12-06.

| Action | State at action | After |
|---|---|---|
| Stop | `Writing MP4 ...`, ffmpeg PID 19860, `.l2m-yjagggvz.part.mp4` | `Stopped`, no ffmpeg, no part file, no work folder |
| Close | `Writing MP4 ...`, ffmpeg PID 9584, `.l2m-f2fzj223.part.mp4` | UI process gone, no ffmpeg, no part file, no work folder |

Both actions were verified in the real window with the production Stop button
and `Api.close()`. The shutdown path kills the encoder, joins the conversion
thread, and removes the per-conversion temporary folder.

## Interpretation

- **What got faster:** rendering, by writing indexed PNGs; and memory, by
  mixing into one master and releasing viewport records early.
- **What did not get faster:** H.264 encoding, which is still 87% of the final
  phase sum. That is deliberate: the preset and CRF keep lecture text legible.
  A faster preset would improve the benchmark and degrade the product.
- **What is left:** the full-length float audio master and the encoder. Both
  are bounded by the format and the quality promise, not by an obvious
  implementation mistake.
- **What would change the picture:** hardware encoding with a per-device
  quality gate, or a streaming audio mix for sessions longer than memory.
  Neither is in this release. See `ROADMAP.md`.

## Reproduce

The audit scripts live outside the repository in
`%TEMP%\opencode\l2m-audit\`:

- `baseline_phases.py` - phase timing and fingerprints.
- `full_render_check.py` - old/new frame comparison.
- `determinism.py` - encode the same input twice.
- `final_benchmark.py` - final production-code phase benchmark.
- `mp4_inspect.py` - PyAV stream and frame/packet inspection.
- `enc_lifecycle.py` - Stop and close during the encoder phase.

They are audit tools, not shipped code. The regression suite does not depend on
a real recording or on ffmpeg.
