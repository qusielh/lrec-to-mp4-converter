"""L2M - LREC to MP4 conversion engine (headless).

Pure conversion pipeline extracted verbatim from the original single-file app:
it parses Linktivity .lrec recordings, reconstructs the screen frames and the
TrueSpeech audio, and muxes them into an MP4 with ffmpeg. No GUI code lives
here, so both the desktop UI and the CLI share it.
"""

import os
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
import zlib
from pathlib import Path

import numpy as np

FROZEN = getattr(sys, "frozen", False)
BASE = Path(sys._MEIPASS) if FROZEN else Path(__file__).resolve().parent


def bin_path(name):
    cands = ([BASE / name, BASE / "bin" / name] if FROZEN
             else [BASE / "bin" / name, BASE / name])
    for c in cands:
        if c.exists():
            return str(c)
    return str(cands[-1])


def asset_path(name):
    cands = [BASE / "assets" / name, BASE / name]
    for c in cands:
        if c.exists():
            return str(c)
    return str(cands[0])


FFMPEG = bin_path("ffmpeg.exe")
TS_DECODE = bin_path("tsdecode.exe")

# ---------------------------------------------------------------- lrec format
ENC = bytes([116, 109, 103, 98, 120, 100, 106, 102, 113, 97, 118, 110, 114, 104,
             101, 119, 99, 122, 107, 115, 121, 112, 108, 117, 105, 111])
FLAG_COMPRESSED = 2
FLAG_HEADER_ENCRYPTED = 16
FLAG_BUFFER_ENCRYPTED = 32
MANAGER, CHAT, VOICE, VIEWPORT, SUPERVISOR = 0, 1, 2, 3, 8


class Cancelled(Exception):
    pass


CURRENT = {"proc": None}

# A recording is untrusted input: it can be truncated, corrupted, or crafted.
# These limits are far above anything a real Linktivity session produces, so
# they only reject files that would otherwise exhaust memory or loop forever.
MAX_RECORDS = 2_000_000
MAX_RECORD_BYTES = 64 * 1024 * 1024
MAX_TOTAL_BYTES = 1024 * 1024 * 1024
MAX_FRAME_PIXELS = 16_000_000


def _hidden(below_normal=False):
    kw = {}
    if os.name == "nt":
        flags = 0x08000000  # CREATE_NO_WINDOW
        if below_normal:
            flags |= 0x00004000  # BELOW_NORMAL_PRIORITY_CLASS
        kw["creationflags"] = flags
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = subprocess.SW_HIDE
        kw["startupinfo"] = si
    return kw


def _decompress_limited(payload, limit):
    """Inflate one record without allowing a zlib bomb to exhaust memory."""
    try:
        d = zlib.decompressobj()
        out = d.decompress(payload, limit + 1)
        if len(out) > limit or d.unconsumed_tail:
            raise ValueError("compressed record is too large")
        out += d.flush()
        if len(out) > limit:
            raise ValueError("compressed record is too large")
        if not d.eof:
            raise ValueError("truncated compressed record")
        return out
    except zlib.error as exc:
        raise ValueError("invalid compressed record") from exc


def parse_lrec(path):
    # The record size is a 24-bit field; ``size - 11`` is the payload length.
    # Every offset is checked before use so a truncated or hostile file raises
    # a clear error instead of an IndexError or an endless loop.
    with open(path, "rb") as fh:
        data = fh.read()
    n = len(data)
    pos = 0
    recs = []
    total = 0
    while pos < n:
        if len(recs) >= MAX_RECORDS:
            raise ValueError("recording has too many records")
        if pos + 24 > n:
            raise ValueError("truncated record header")
        ts = struct.unpack_from("<Q", data, pos)[0]
        h = pos + 8
        size = data[h + 2] | (data[h + 3] << 8) | (data[h + 4] << 16)
        ctl = data[h + 5] | (data[h + 6] << 8)
        flg = data[h + 7] | (data[h + 8] << 8)
        if size < 11:
            raise ValueError("invalid record size")
        buflen = size - 11
        end = pos + 24 + buflen
        if end > n:
            raise ValueError("truncated record payload")
        # FLAG_HEADER_ENCRYPTED only covers header bytes 11..15, which this
        # parser does not read; the size/type/flag fields stay in clear text.
        buf = bytearray(data[h + 16:end])
        if flg & FLAG_BUFFER_ENCRYPTED:
            for i in range(len(buf)):
                buf[i] ^= ENC[(i + 5) % 26]
        payload = bytes(buf)
        if flg & FLAG_COMPRESSED:
            payload = _decompress_limited(payload, MAX_RECORD_BYTES)
        total += len(payload)
        if total > MAX_TOTAL_BYTES:
            raise ValueError("recording is too large")
        recs.append((ts, ctl, payload))
        pos = end
    return recs


def _read_cstrings(buf, off, count):
    out = []
    start = off
    i = off
    while i < len(buf) and len(out) < count:
        if buf[i] == 0:
            out.append(buf[start:i].decode("utf-8", "replace"))
            start = i + 1
        i += 1
    while len(out) < count:
        out.append("")
    return out


def _hms(ms):
    ms = max(int(ms), 0)
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return "%02d:%02d:%02d.%03d" % (h, m, s, ms)


def chat_entries(recs):
    entries = []
    for ts, ctl, pl in recs:
        if ctl != CHAT or len(pl) < 2:
            continue
        count = pl[0] | (pl[1] << 8)
        fields = _read_cstrings(pl, 2, count)
        if len(fields) >= 4:
            entries.append((ts, fields[0], fields[1], fields[2], fields[3]))
    return entries


def write_chat_txt(recs, out_path, t0):
    entries = chat_entries(recs)
    root = os.path.splitext(out_path)[0]
    # Create the chat log exclusively. A plain existence check followed by
    # open(..., "w") can overwrite a file created in between, and the user may
    # keep notes next to the video under the same name.
    n = 1
    while True:
        path = root + (".txt" if n == 1 else "_%d.txt" % n)
        try:
            handle = open(path, "x", encoding="utf-8", newline="\n")
            break
        except FileExistsError:
            n += 1
    lines = ["Chat log", "========", ""]
    if entries:
        lines.append("Messages: %d" % len(entries))
        lines.append("Timestamps are relative to the video start.")
        lines.append("")
        for ts, sent, user, peer, text in entries:
            lines.append("[+%s] %s" % (_hms(ts - t0), user))
            lines.append("  sent: %s" % sent)
            if peer:
                lines.append("  peer: %s" % peer)
            text_lines = str(text).splitlines() or [""]
            lines.append("  text: %s" % text_lines[0])
            for extra in text_lines[1:]:
                lines.append("        %s" % extra)
            lines.append("")
    else:
        lines.append("No chat messages in this recording.")
    with handle:
        handle.write("\n".join(lines))
    return path


# ---------------------------------------------------------------- audio
def decode_truespeech(rawpath, wavpath, pcmpath, timeout=120):
    if os.path.exists(TS_DECODE):
        try:
            r = subprocess.run([TS_DECODE, rawpath, pcmpath], capture_output=True,
                               timeout=timeout, **_hidden())
            if (r.returncode == 0 and os.path.exists(pcmpath) and
                    os.path.getsize(pcmpath) > 0):
                return
        except (OSError, subprocess.TimeoutExpired):
            pass
    with open(rawpath, "rb") as fh:
        data = fh.read()
    fmt = struct.pack("<HHIIHHH", 0x0022, 1, 8000, 1067, 32, 1, 0)
    chunks = b"fmt " + struct.pack("<I", len(fmt)) + fmt
    chunks += b"data" + struct.pack("<I", len(data)) + data
    with open(wavpath, "wb") as fh:
        fh.write(b"RIFF" + struct.pack("<I", 4 + len(chunks)) + b"WAVE" + chunks)
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", wavpath,
                    "-f", "s16le", "-ac", "1", "-ar", "8000", pcmpath],
                   check=True, capture_output=True, timeout=timeout * 2,
                   **_hidden())


def _audio_schedule(pkts):
    """Return per-packet sample offsets for one sender, preserving the
    original timing rules exactly (240 ms packets, 400 ms gap threshold)."""
    SR, SPB = 8000, 1920
    PACKET_MS = 240
    VOICE_GAP_MS = 400
    starts = []
    cursor = pkts[0][0]
    prev = pkts[0][0]
    for i, (pts, _) in enumerate(pkts):
        if i and pts - prev >= VOICE_GAP_MS and pts > cursor:
            cursor = pts
        prev = pts
        starts.append(int(round(cursor * SR / 1000.0)))
        cursor += PACKET_MS
    return starts


def _write_wav(path, samples, sr=8000):
    """Write 16-bit mono PCM from a float32 master in chunks so the whole
    track is never duplicated in memory just to clip and narrow it."""
    data_bytes = len(samples) * 2
    fmt = struct.pack("<HHIIHH", 1, 1, sr, sr * 2, 2, 16)
    header = (b"RIFF" + struct.pack("<I", 36 + data_bytes) + b"WAVE" +
              b"fmt " + struct.pack("<I", len(fmt)) + fmt +
              b"data" + struct.pack("<I", data_bytes))
    with open(path, "wb") as fh:
        fh.write(header)
        step = 1 << 20
        for i in range(0, len(samples), step):
            chunk = np.clip(samples[i:i + step], -32768, 32767).astype("<i2")
            fh.write(chunk.tobytes())


def build_audio(recs, outdir, should_cancel=None):
    adir = os.path.join(outdir, "audio")
    os.makedirs(adir, exist_ok=True)
    per_sender = {}
    for ts, ctl, pl in recs:
        if ctl != VOICE or len(pl) < 4:
            continue
        typ = pl[0] | (pl[1] << 8)
        if typ != 1:
            continue
        ln = pl[2] | (pl[3] << 8)
        if ln + 16 > len(pl):
            continue
        em = pl[ln:]
        if len(em) < 16:
            continue
        esize = em[2] | (em[3] << 8) | (em[4] << 16)
        b = em[16:16 + esize - 11]
        if len(b) != 261:
            continue
        conn = pl[4:ln].rstrip(b"\x00")
        per_sender.setdefault(conn, []).append((ts, bytes(b[5:261])))
    if not per_sender:
        return None

    SR, SPB = 8000, 1920
    PRIME = 22
    # First pass: compute every sender's schedule and the full mix length.
    # Only the small packet list is kept; the large per-sender tracks are not.
    plans = []
    master_end = 0
    for idx, (conn, pkts) in enumerate(sorted(per_sender.items(),
                                              key=lambda kv: -len(kv[1]))):
        pkts.sort(key=lambda p: p[0])
        starts = _audio_schedule(pkts)
        length = starts[-1] + SPB
        plans.append((idx, pkts, starts, length))
        master_end = max(master_end, length)

    total = master_end + SR // 20
    master = np.zeros(total, dtype=np.float32)
    for idx, pkts, starts, _length in plans:
        if should_cancel and should_cancel():
            raise Cancelled()
        raw = os.path.join(adir, "s%02d.raw" % idx)
        wav = os.path.join(adir, "s%02d.wav" % idx)
        pcm = os.path.join(adir, "s%02d.pcm" % idx)
        with open(raw, "wb") as fh:
            fh.write(b"".join(p[1] for p in pkts))
        decode_truespeech(raw, wav, pcm)
        expected = len(pkts) * SPB
        need = (PRIME + expected) * 2
        with open(pcm, "rb") as fh:
            raw_pcm = fh.read(need)
        samples = np.frombuffer(raw_pcm, dtype="<i2").astype(np.float32)
        if len(samples) >= PRIME + expected:
            samples = samples[PRIME:PRIME + expected]
        else:
            if len(samples) > PRIME:
                samples = samples[PRIME:]
            if len(samples) < expected:
                samples = np.pad(samples, (0, expected - len(samples)))
            samples = samples[:expected]

        for i, off in enumerate(starts):
            end = min(off + SPB, total)
            if end > off:
                master[off:end] += samples[i * SPB:i * SPB + (end - off)]
        for path in (raw, wav, pcm):
            try:
                os.remove(path)
            except OSError:
                pass

    awav = os.path.join(outdir, "audio_full.wav")
    _write_wav(awav, master)
    return awav


# ---------------------------------------------------------------- rendering
def _lut():
    lut = np.zeros((256, 3), dtype=np.uint8)
    for i in range(256):
        lut[i] = ((i & 7) * 255 // 7, ((i >> 3) & 7) * 255 // 7, (i >> 6) * 255 // 3)
    return lut


def _rgb_masked(buf, W, H, rm, gm, bm, dt):
    V = np.frombuffer(buf, dtype=dt).astype(np.uint32)

    def ch(mask, default):
        m = mask or default
        sh = (m & -m).bit_length() - 1
        wd = bin(m >> sh).count("1") or 1
        c = ((V & np.uint32(m)) >> np.uint32(sh)) * 255 // ((1 << wd) - 1)
        return c.astype(np.uint8)

    r, g, b = ch(rm, 0x7C00), ch(gm, 0x03E0), ch(bm, 0x001F)
    return np.dstack([r, g, b]).reshape(H, W, 3)


def _png_chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(data, zlib.crc32(tag)) & 0xffffffff))


def _png_write(path, w, h, color_type, raw, compress_level=1, palette=None):
    ihdr = struct.pack(">IIBBBBB", w, h, 8, color_type, 0, 0, 0)
    idat = zlib.compress(memoryview(raw), compress_level)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(_png_chunk(b"IHDR", ihdr))
        if palette is not None:
            f.write(_png_chunk(b"PLTE", palette))
        f.write(_png_chunk(b"IDAT", idat))
        f.write(_png_chunk(b"IEND", b""))


def write_png(path, rgb, compress_level=1):
    rgb = np.ascontiguousarray(rgb, dtype=np.uint8)
    h, w = rgb.shape[:2]
    raw = np.empty((h, 1 + w * 3), dtype=np.uint8)
    raw[:, 0] = 0
    raw[:, 1:] = rgb.reshape(h, w * 3)
    _png_write(path, w, h, 2, raw, compress_level)


def write_png_indexed(path, indices, palette, compress_level=1):
    """Write 8-bit palette frames directly.

    Most Linktivity frames are 8-bit palette images. Keeping them indexed
    avoids expanding every frame to RGB just to compress it again: the PNG is
    about a third of the raw size and decodes to exactly the same colours.
    """
    h, w = indices.shape[:2]
    raw = np.empty((h, 1 + w), dtype=np.uint8)
    raw[:, 0] = 0
    raw[:, 1:] = indices
    pal = np.ascontiguousarray(palette, dtype=np.uint8).reshape(-1, 3)
    _png_write(path, w, h, 3, raw, compress_level, palette=pal.tobytes())


def _ffconcat_path(path):
    """Quote a path for ffmpeg's concat demuxer, including apostrophes."""
    p = os.path.abspath(path).replace("\\", "/")
    return p.replace("'", "'\\''")


def render_frames(recs, outdir, should_cancel, on_progress):
    frames_dir = os.path.join(outdir, "frames")
    os.makedirs(frames_dir, exist_ok=True)
    lut = _lut()
    n_vp = sum(1 for r in recs if r[1] == VIEWPORT)
    W = H = 0
    bpp = 1
    hdr_r = hdr_g = hdr_b = 0
    fb = bytearray()
    entries = []
    prev = None
    done = 0
    for ts, ctl, pl in recs:
        if ctl != VIEWPORT or not pl:
            continue
        done += 1
        if should_cancel():
            raise Cancelled()
        off = 0
        dirty = False
        while off < len(pl):
            t = pl[off]
            if t == 11:
                if off + 33 > len(pl):
                    break
                W, H = struct.unpack_from("<II", pl, off + 1)
                bpp = struct.unpack_from("<I", pl, off + 17)[0] // 8
                if (W < 1 or H < 1 or W > 8192 or H > 8192 or
                        W * H > MAX_FRAME_PIXELS or bpp not in (1, 2, 3, 4)):
                    raise ValueError("unsupported screen frame")
                hdr_r = struct.unpack_from("<I", pl, off + 21)[0]
                hdr_g = struct.unpack_from("<I", pl, off + 25)[0]
                hdr_b = struct.unpack_from("<I", pl, off + 29)[0]
                fb = bytearray(W * H * bpp)
                prev = None
                off += 33
            elif t == 2:
                if off + 1025 > len(pl):
                    break
                pal = pl[off + 1:off + 1025]
                lut = np.frombuffer(pal, dtype=np.uint8).reshape(256, 4)[:, [2, 1, 0]].copy()
                prev = None
                off += 1025
            elif t == 0:
                if off + 21 > len(pl):
                    break
                x, y, rw, rh, cnt = struct.unpack_from("<5I", pl, off + 1)
                if (rw * rh * bpp != cnt or x + rw > W or y + rh > H or
                        cnt > len(pl) - (off + 21)):
                    break
                byte_row = rw * bpp
                s0 = off + 21
                for row in range(rh):
                    s = s0 + row * byte_row
                    d = (y + row) * W * bpp + x * bpp
                    fb[d:d + byte_row] = pl[s:s + byte_row]
                dirty = True
                off += 21 + cnt
            elif t == 33:
                off += 1
            else:
                break
        if dirty:
            cur = bytes(fb)
            if cur != prev:
                prev = cur
                arr = np.frombuffer(cur, dtype=np.uint8)
                name = "f%06d.png" % len(entries)
                path = os.path.join(frames_dir, name)
                if bpp == 1:
                    write_png_indexed(path, arr.reshape(H, W), lut)
                else:
                    if bpp == 2:
                        rgb = _rgb_masked(cur, W, H, hdr_r, hdr_g, hdr_b, "<u2")
                    elif bpp == 3:
                        rgb = arr.reshape(H, W, 3)[:, :, ::-1]
                    else:
                        rgb = arr.reshape(H, W, 4)[:, :3][:, :, ::-1]
                    write_png(path, rgb)
                entries.append((ts, name))
        if done % 25 == 0:
            on_progress(done / float(max(n_vp, 1)))
    if not entries:
        return None
    end_ts = max(r[0] for r in recs) if recs else entries[-1][0]
    lines = ["ffconcat version 1.0"]
    for i, (ts, name) in enumerate(entries):
        if i + 1 < len(entries):
            dur = (entries[i + 1][0] - ts) / 1000.0
        else:
            dur = (end_ts - ts) / 1000.0
        lines.append("file '%s'" % _ffconcat_path(os.path.join(frames_dir, name)))
        lines.append("duration %.3f" % max(dur, 0.001))
    lines.append("file '%s'" % _ffconcat_path(os.path.join(frames_dir, entries[-1][1])))
    with open(os.path.join(outdir, "frames.ffconcat"), "w",
              encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    return dict(w=W, h=H, nframes=len(entries), t0=entries[0][0],
                tlast=end_ts)


def encode_mp4(work, meta, awav, out_path, should_cancel, on_progress):
    total_ms = max(meta["tlast"] - meta["t0"], 1)
    cmd = [FFMPEG, "-nostdin", "-y", "-v", "error",
           "-f", "concat", "-safe", "0",
           "-i", os.path.join(work, "frames.ffconcat")]
    if awav:
        cmd += ["-i", awav, "-map", "0:v:0", "-map", "1:a:0"]
    else:
        cmd += ["-map", "0:v:0"]
    cmd += ["-fps_mode", "vfr",
            # Palette PNGs and RGB PNGs decode to the same colours, but the
            # bundled ffmpeg converts them to YUV through different paths and
            # can change a few channel values. Normalising to RGB24 first keeps
            # indexed frames bit-identical to the old RGB frames at the encoder.
            "-vf", "format=rgb24,pad=ceil(iw/2)*2:ceil(ih/2)*2",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p",
            "-threads", "0"]
    if awav:
        cmd += ["-af", "atrim=start=%.5f,asetpts=PTS-STARTPTS" % (meta["t0"] / 1000.0),
                "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "1"]
    else:
        cmd += ["-an"]
    cmd += ["-progress", "pipe:1", "-nostats", out_path]

    # Run the encoder below normal priority so the window keeps responding on
    # a busy machine. On an idle machine it still gets every free core.
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         text=True, encoding="utf-8", errors="replace",
                         **_hidden(below_normal=True))
    CURRENT["proc"] = p
    err = []

    def drain():
        try:
            for line in p.stderr:
                err.append(line)
        except (OSError, ValueError):
            pass

    drainer = threading.Thread(target=drain, daemon=True)
    drainer.start()
    speed = 0.0
    total_us = float(total_ms) * 1000.0
    try:
        for line in p.stdout:
            if should_cancel():
                raise Cancelled()
            line = line.strip()
            if line.startswith("speed="):
                try:
                    speed = float(line.split("=", 1)[1].rstrip("x"))
                except ValueError:
                    pass
            elif line.startswith("out_time_us=") or line.startswith("out_time_ms="):
                try:
                    us = int(line.split("=", 1)[1])
                except ValueError:
                    continue
                if us >= 0:
                    on_progress(min(us / total_us, 1.0), speed)
        p.wait()
        if should_cancel():
            raise Cancelled()
        if p.returncode != 0:
            raise RuntimeError("ffmpeg failed:\n" + "".join(err)[-1200:])
        on_progress(1.0, 0.0)
    finally:
        if p.poll() is None:
            try:
                p.kill()
            except OSError:
                pass
            try:
                p.wait(timeout=10)
            except (OSError, subprocess.TimeoutExpired):
                pass
        CURRENT["proc"] = None
        for stream in (p.stdout, p.stderr):
            try:
                stream.close()
            except (OSError, ValueError):
                pass
        drainer.join(timeout=1.0)


def _unique_output(out_path):
    """Return a path whose .mp4 and .txt siblings do not already exist."""
    root, ext = os.path.splitext(out_path)
    n = 1
    while True:
        candidate = out_path if n == 1 else "%s_%d%s" % (root, n, ext)
        chat = os.path.splitext(candidate)[0] + ".txt"
        if not os.path.exists(candidate) and not os.path.exists(chat):
            return candidate
        n += 1


def convert_one(lrec, out_path, log, should_cancel, on_progress):
    out_dir = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(out_dir, exist_ok=True)
    out_path = _unique_output(out_path)
    work = tempfile.mkdtemp(prefix="l2m_")
    t0 = time.time()
    st = {"t": 0.0, "frac": 0.0, "phase": t0}
    dur = {"out": 0.0}
    _CURRENT_PART = None

    def emit(remaining, final=False):
        now = time.time()
        elapsed = now - t0
        if final:
            frac, rem = 1.0, 0.0
        else:
            rem = max(1.0, remaining)
            frac = elapsed / (elapsed + rem) if (elapsed + rem) > 0 else 0.0
            frac = min(frac, 0.999)
        if frac < st["frac"]:
            frac = st["frac"]
        st["frac"] = frac
        if final or now - st["t"] >= 0.1:
            st["t"] = now
            on_progress(frac, rem)

    def on_render(f):
        er = time.time() - st["phase"]
        rate = er / f if f > 1e-3 else 0.0
        render_rem = rate * (1 - f) if f > 1e-3 else 0.0
        enc_guess = dur["out"] / 25.0 if dur["out"] else 8.0
        emit(render_rem + enc_guess + 1.5)

    def on_encode(f, speed):
        if speed and speed >= 5:
            st["sp"] = speed if st.get("sp") is None else 0.6 * st["sp"] + 0.4 * speed
        sp = st.get("sp") or 20.0
        sp = max(5.0, min(sp, 150.0))
        emit(max(0.0, dur["out"] * (1.0 - f)) / sp + 0.4)

    try:
        log("Reading %s ..." % os.path.basename(lrec))
        try:
            recs = parse_lrec(lrec)
        except (OSError, struct.error, zlib.error, ValueError) as exc:
            raise RuntimeError("This file is not a valid Linktivity recording.") from exc
        if not recs:
            raise RuntimeError("This file is not a valid Linktivity recording.")
        vps = [ts for ts, ctl, pl in recs if ctl == VIEWPORT]
        if vps:
            dur["out"] = max(max(r[0] for r in recs) - vps[0], 1) / 1000.0
        log("Saving screen changes ...")
        st["phase"] = time.time()
        meta = render_frames(recs, work, should_cancel, on_render)
        if not meta:
            raise RuntimeError("No screen frames found in this recording.")
        dur["out"] = max(meta["tlast"] - meta["t0"], 1) / 1000.0
        log("  %d screen changes, %dx%d" % (meta["nframes"], meta["w"], meta["h"]))
        # Viewport payloads are the bulk of a recording and are no longer
        # needed once the frames are on disk. Release them before the audio
        # mix allocates its full-length float track.
        recs = [r for r in recs if r[1] in (VOICE, CHAT)]
        if should_cancel():
            raise Cancelled()
        log("Decoding audio ...")
        emit(dur["out"] / 25.0 + 1.5)
        awav = build_audio(recs, work, should_cancel)
        if should_cancel():
            raise Cancelled()
        log("Writing MP4 ...")
        st["phase"] = time.time()
        # An empty, uniquely named part file in the destination folder. Never
        # delete or overwrite a file the user already has.
        part_fd, part = tempfile.mkstemp(
            prefix=".l2m-", suffix=".part.mp4", dir=out_dir)
        os.close(part_fd)
        _CURRENT_PART = part
        try:
            encode_mp4(work, meta, awav, part, should_cancel, on_encode)
            for _ in range(50):
                if not os.path.exists(out_path):
                    try:
                        os.rename(part, out_path)
                        break
                    except FileExistsError:
                        pass
                out_path = _unique_output(out_path)
            else:
                raise RuntimeError("Could not choose an output file name.")
            _CURRENT_PART = None
            try:
                chat_path = write_chat_txt(recs, out_path, meta["t0"])
                log("Chat log: %s" % os.path.basename(chat_path))
            except Exception as exc:
                log("Chat log failed: %s" % exc)
            emit(0.0, final=True)
            log("Done: %s (%.1f MB)" %
                (os.path.basename(out_path), os.path.getsize(out_path) / 1048576))
            return out_path
        except Exception:
            try:
                if _CURRENT_PART and os.path.exists(_CURRENT_PART):
                    os.remove(_CURRENT_PART)
            except OSError:
                pass
            raise
    finally:
        try:
            if _CURRENT_PART and os.path.exists(_CURRENT_PART):
                os.remove(_CURRENT_PART)
        except OSError:
            pass
        shutil.rmtree(work, ignore_errors=True)

# ================================================================ filenames
INVALID = set('<>:"/\\|?*')
RESERVED = ({"CON", "PRN", "AUX", "NUL"} |
            {"COM%d" % i for i in range(1, 10)} |
            {"LPT%d" % i for i in range(1, 10)})


def validate_name(new):
    for ch in new:
        if ch in INVALID or ord(ch) < 32:
            return False
    return len(new) <= 120


def sanitize_name(name):
    name = "".join(ch for ch in name if ch not in INVALID and ord(ch) >= 32)
    name = name.strip().rstrip(" .")
    if not name:
        name = "recording"
    # Windows reserves the part before the first dot, so "CON.txt.mp4" is
    # still an invalid name even though the whole string is not in RESERVED.
    head, sep, tail = name.partition(".")
    if head.upper() in RESERVED:
        name = head + "_" + sep + tail
    name = name[:120].rstrip(" .")
    return name or "recording"


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "--convert":
        convert_one(sys.argv[2], sys.argv[3], print, lambda: False,
                    lambda f, e: None)
