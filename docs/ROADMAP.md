# Roadmap

This document records planned work and the constraints that make it slower than
it looks. Statuses use the project vocabulary: `planned`, `experimental`,
`working`, `broken`, `deprecated`.

## Near term

### 1. Gap lab for speech-aware audio joining - `planned`

The recorder's 400 ms rule is verified parity and stays the default. The
deferred idea is to use the voice packet type plus decoded energy to tell a
natural pause from a recorder artifact:

```text
gap < 400 ms                  -> join
next packet is type 4         -> preserve the gap (new talk spurt)
next packet is type 1
  and both sides are voiced   -> join with a 5-10 ms crossfade
otherwise                     -> preserve the gap
```

The evidence is statistical: 156 of 162 type-4 packets follow a gap of 400 ms
or more, and the 942 ms gap at 17:40 has voiced audio on both sides. That is not
proof that joining it sounds right.

The gap lab must:

1. Select ten type-1 voiced gaps, including the 942 ms gap at 17:40.
2. Select ten type-4 gaps.
3. Produce the original and the joined version of each candidate.
4. Collect blind "continuous" / "should pause" labels.
5. Implement only if the labels agree with the rule.

No production code changes before that. The timeline must stay anchored, and a
change that shortens the audio without retiming the video is rejected.

### 2. Audio clarity pass - `planned`

TrueSpeech is an 8 kHz codec with a narrow band and codec artifacts. Possible
improvements:

- a gentle high-pass to remove low-frequency rumble;
- noise reduction that is tuned for speech, not music;
- loudness normalization to a consistent target;
- optional de-essing or a speech band-pass.

These are optional because they change what the user hears. Each one needs an
A/B listening test on several real lectures, including quiet speakers and
overlapping talk. Normalization must not introduce clipping or pumping.
Denoising must not swallow consonants or create "underwater" artifacts.

### 3. Video smoothing - `planned`

Linktivity recordings are sparse screen updates, not camera video. "Smoothing"
therefore means two different things:

- **Temporal cleanup** of compression or palette noise around changed regions.
- **Motion smoothing** for cursor movement and scrolling, which needs
  interpolation between sparse frames.

Temporal cleanup is tractable but risky for text: a filter that blurs a one-pixel
stroke makes a lecture slide harder to read. Motion smoothing is harder: it
needs motion estimation, occlusion handling, and a decision about whether to
keep the original timing. It can also create frames that were never recorded,
which is a product decision, not just a filter choice.

The rule for this work: text legibility and timing come first. If a smoothing
mode cannot prove that it preserves both, it ships as an optional, clearly
labeled experiment or not at all.

## Why a one-hour recording is not instant

A 60-minute lecture is small in file size but large in work:

- **Audio.** At 8 kHz, one hour is 28.8 million samples. The codec delivers
  240 ms packets, so a typical session has thousands of packets. Decoding,
  placing, and mixing them is fast today (about 2 s on the reference session),
  but any per-sample enhancement multiplies that work. Denoising, loudness
  analysis, and crossfades all need buffering and validation, and the result
  must stay in sync with 3,000+ seconds of video.
- **Video.** A Linktivity session stores only screen changes. The 53-minute
  reference session has 3,795 changes, about 1.2 per second. A naive 30 fps
  pipeline would process 95,400 frames for the same lecture. Smoothing needs
  comparisons between neighboring frames, motion estimation, and sometimes
  interpolation, which is much heavier than decoding a sparse frame set. H.264
  encoding is already the dominant phase at about 139 s on this machine.
- **Validation.** Audio and video changes cannot be accepted from a hash alone.
  Someone has to listen for artifacts and watch for text blur, dropped frames,
  and lip-sync drift. That is real time per sample, and it has to be repeated on
  quiet speakers, fast speakers, overlapping speech, and different slide
  layouts.
- **Devices.** The app must work on old laptops with 2-4 cores and integrated
  graphics, not only on the development machine. Hardware encoders (NVENC,
  Quick Sync, AMF) behave differently across vendors and driver versions, and
  their quality at the same bitrate is not guaranteed. A hardware path needs
  detection, a quality gate, and a software fallback. The current audit machine
  is an i7-6700HQ with 4 cores / 8 threads and 16 GB of RAM, which is a useful
  low-end reference but not the whole matrix.
- **No cloud.** Converting locally is a privacy promise. Offloading the heavy
  work to a server would make it faster and would break that promise.

The honest summary: the current app already converts a 53-minute lecture in
about 2.7 minutes on this machine. Most of the remaining time is H.264 encoding,
which is deliberately kept at a quality level that keeps lecture text readable.
Audio enhancement and video smoothing add processing that must be measured,
listened to, and tested across devices before they can be default behavior.

## Later

- **Hardware encoding with a quality gate** - `planned`. Detect NVENC/QSV/AMF,
  encode a short sample, compare quality against `libx264 veryfast` CRF 20, and
  fall back when the difference is visible.
- **Measured ETA** - `experimental`. The current estimate uses a render rate and
  an encoder-speed moving average. A per-phase model trained on real sessions
  would be more honest, especially on slow disks.
- **Resumable queue** - `planned`. A crash or power loss currently loses the
  in-progress file. Resuming would need a manifest of completed phases and a
  cleanup policy for stale temporary folders.
- **Installer signing** - `planned`. The installer is not code-signed, so
  SmartScreen may warn. Signing needs a certificate and a release process.
- **Automated UI test for the native picker** - `experimental`. The current
  audit replaces the picker because automating the Windows dialog is
  unreliable; a UI Automation harness could cover it without changing the app.

## Not planned

- Uploading recordings to a server.
- Removing the 400 ms rule without the gap lab.
- Changing the encoder preset or CRF just to make the progress bar move faster.
- Re-encoding already-published releases. Fix forward with a new version.
