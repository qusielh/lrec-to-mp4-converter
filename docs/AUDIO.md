# Audio handling in L2M

This document describes how `l2m_engine.py` turns the audio inside a Linktivity
`.lrec` recording into the audio track of the exported MP4. It is the
authoritative copy; the workspace note in `notes/AUDIO.md` is source material.

## 1. What is read from the `.lrec`

The `.lrec` is a sequence of records with a timestamp, a control type, and a
payload. Audio is carried in records whose control type is `VOICE` (2).

For each voice record the engine:

1. Keeps only voice payloads with subtype `1`.
2. Reads the sender/connection identifier from the payload.
3. Extracts the 256-byte TrueSpeech frame.
4. Groups the frames by sender and sorts each group by timestamp.

Each sender is decoded separately. Unlike the older implementation, the
decoded sender tracks are not kept in full; they are added into one master
track as they are produced. Simultaneous speakers are summed rather than
dropped.

## 2. Decoding

The preferred decoder is the bundled `bin/tsdecode.exe`. If it is unavailable,
times out, or fails, the engine falls back to a raw TrueSpeech WAV header plus
ffmpeg.

The decoder output is converted to:

- 8000 Hz
- mono
- signed 16-bit little-endian PCM

The decoder emits 22 leading samples that are not part of the first voice
packet; the engine removes them (`PRIME = 22`). Each packet is expected to
produce 1920 samples:

```text
1920 samples / 8000 Hz = 240 ms per packet
```

If the decoder returns fewer samples, the engine zero-pads to the expected
length. If it returns more, the extra samples are discarded. The PCM read is
bounded to the length the engine needs (`PRIME + packets * 1920` samples), so a
corrupt decoder output cannot cause an unbounded read.

## 3. Timeline and the 400 ms gap rule

Voice packets are not placed at every raw timestamp. The recorder suppresses
very short waits between packets so that continuous speech does not acquire a
click or a tiny silence at every packet boundary.

The engine uses the same rule:

```text
VOICE_GAP_MS = 400
PACKET_MS = 240

cursor = timestamp of first packet
previous = timestamp of first packet

for each packet:
    if not first and (packet.timestamp - previous) >= VOICE_GAP_MS:
        cursor = packet.timestamp
    place packet at cursor
    cursor += PACKET_MS
    previous = packet.timestamp
```

In words:

- A gap **shorter than 400 ms** is ignored. The next packet starts 240 ms after
  the previous packet, so the speech stays continuous.
- A gap **of 400 ms or more** is preserved. The next packet starts at its real
  archive timestamp, leaving silence for the missing time.
- No voice packet is dropped and no packet is duplicated.
- The first packet starts at its real timestamp. Any silence before it remains
  in the track; the MP4 mux later trims the audio at the first video frame.

The comparison is `>=`, not `>`. This matches the player's condition:

```java
// MessageRecorder.java, voice playback path
var8 = ... (timestamp - lastVoiceTimestamp < m_voiceGap);
```

`var8 == true` means the player skips the wait; therefore a gap exactly equal
to `m_voiceGap` is **not** skipped.

`_audio_schedule` in `l2m_engine.py` implements this rule and is covered by
`tests/test_engine.py::AudioTests`. Do not change it without the gap-lab
validation in `docs/ROADMAP.md`.

## 4. Recorder parity

The reference behavior was measured with the real Linktivity player and clean
loopback captures (other audio sessions muted).

| Gap between voice packets | Recorder result |
|---|---|
| 0-360 ms | joined into continuous speech |
| 480 ms | gap preserved |
| 942 ms | gap preserved |
| 1000 ms | gap preserved |
| 1100 ms | gap preserved |

The threshold is therefore **400 ms**. It is not 1000 ms.

For the source session this means the 942 ms interval around 17:40 is a real
recorder gap. The original MP4's approximately 0.68 s hole at that point is
expected: the previous packet is 240 ms long, then the remaining time is
silence until the next packet's timestamp.

A temporary build used `VOICE_GAP_MS = 1000`. That joined the 942 ms gap and
moved the word earlier. It is not recorder parity and must not be restored.

### `m_voiceLimit`

The player also has an `m_voiceLimit` counter that limits how many consecutive
voice packets may skip their timestamps; when the limit is reached the player
waits once and resets the counter. This can produce periodic stutters in the
player. The L2M engine currently models the gap rule (`m_voiceGap`) but not
`m_voiceLimit`. The measured full-session comparison matched without it. If a
future comparison shows periodic drift or extra waits, measure `m_voiceLimit`
before changing the engine.

## 5. Mixing and output

The mixer runs in two passes:

1. For each sender, compute the sample offset of every packet and the sender's
   end position. Keep only the packet list and the small offset array.
2. Allocate one float32 master track for the longest sender plus 50 ms of tail
   silence. For each sender: write its raw frames, decode them, add the samples
   into the master at the computed offsets, and delete the intermediate files.

The master is then clipped to the signed 16-bit range and written as
`audio_full.wav` (8000 Hz, mono, 16-bit PCM) in chunks. The WAV is
byte-identical to the previous per-sender implementation on the reference
session (`md5 7ccb102ab9cf32b2c2e333baebcc3306`).

The MP4 mux then:

- trims the audio at the first video timestamp
  (`atrim=start=t0, asetpts=PTS-STARTPTS`);
- encodes AAC at 128 kbit/s;
- resamples to 48000 Hz;
- keeps it mono.

The audio is not enhanced, denoised, or normalized. It is the recording's own
TrueSpeech audio, decoded and placed on the recorder's timeline. Enhancement
is roadmap work because it changes what the user hears and needs listening
validation; see `docs/ROADMAP.md`.

## 6. Known limits

- TrueSpeech is an 8 kHz codec; the 48 kHz AAC track does not add detail.
- Missing or short decoder output is zero-padded, not reconstructed.
- Multiple speakers are summed; loud overlapping speech can clip.
- `m_voiceLimit` is not modeled (see above).
- The full-length float32 master is unavoidable for a single WAV output. On a
  very long session it is the main memory cost after parsing.
- `tools/verify_lrec.py` and `lrec-analysis/extract.py` are analysis tools, not
  the production engine. They may use the same 400 ms rule with a different
  implementation.

## 7. Code map

| Location | Responsibility |
|---|---|
| `l2m_engine.py::decode_truespeech` | TrueSpeech decode and PCM normalization |
| `l2m_engine.py::build_audio` | Voice grouping, placement, mixing, WAV output |
| `l2m_engine.py::_audio_schedule` | 240 ms packets and the 400 ms gap rule |
| `l2m_engine.py::_write_wav` | Chunked 16-bit PCM output |
| `l2m_engine.py::encode_mp4` | MP4 mux and AAC settings |
| `lrec-analysis/src/linktivity/MessageRecorder.java` | Player `m_voiceGap` / `m_voiceLimit` logic (reference, outside this repo) |
