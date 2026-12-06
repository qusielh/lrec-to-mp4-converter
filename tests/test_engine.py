"""Regression tests for the parts of L2M that are easy to break silently.

Run from the project root:

    python -m unittest discover -s tests -v

These tests use synthetic records and temporary folders only. They do not need
a real .lrec file, ffmpeg, or a network connection.
"""
import os
import struct
import tempfile
import unittest
import zlib

import numpy as np

import l2m_engine as engine


def make_record(ts, payload, ctl=engine.VIEWPORT, flags=0, size=None):
    """Build one .lrec record using the layout parse_lrec expects.

    The fixed part is 24 bytes: an 8-byte timestamp, two unknown bytes, a
    24-bit size (11 + payload), a 16-bit control type, a 16-bit flag field,
    and seven header bytes the parser skips.
    """
    real_size = 11 + len(payload) if size is None else size
    head = bytearray(24)
    struct.pack_into("<Q", head, 0, ts)
    head[10:13] = real_size.to_bytes(3, "little")
    struct.pack_into("<H", head, 13, ctl)
    struct.pack_into("<H", head, 15, flags)
    return bytes(head) + payload


def write_temp(data, suffix=".lrec"):
    fd, path = tempfile.mkstemp(suffix=suffix)
    os.close(fd)
    with open(path, "wb") as fh:
        fh.write(data)
    return path


class ParserTests(unittest.TestCase):
    def parse(self, data):
        path = write_temp(data)
        try:
            return engine.parse_lrec(path)
        finally:
            os.remove(path)

    def test_valid_record_round_trip(self):
        recs = self.parse(make_record(1234, b"hello") +
                          make_record(5678, b"", ctl=engine.CHAT))
        self.assertEqual(recs, [(1234, engine.VIEWPORT, b"hello"),
                                (5678, engine.CHAT, b"")])

    def test_truncated_header_is_rejected(self):
        with self.assertRaises(ValueError):
            self.parse(b"\x00" * 10)

    def test_size_below_header_is_rejected(self):
        with self.assertRaises(ValueError):
            self.parse(make_record(0, b"x" * 20, size=5))

    def test_truncated_payload_is_rejected(self):
        with self.assertRaises(ValueError):
            self.parse(make_record(0, b"x" * 100)[:-30])

    def test_invalid_zlib_is_normalised(self):
        with self.assertRaises(ValueError):
            self.parse(make_record(0, b"not zlib",
                                   flags=engine.FLAG_COMPRESSED))

    def test_decompression_limit_is_enforced(self):
        packed = zlib.compress(b"\x00" * 4096, 9)
        with self.assertRaises(ValueError):
            engine._decompress_limited(packed, 1024)

    def test_bad_frame_dimensions_are_rejected(self):
        # Type 11, 9000x9000, one byte per pixel: over the 16M-pixel cap.
        payload = (bytes([11]) + struct.pack("<II", 9000, 9000) +
                   b"\x00" * 8 + struct.pack("<I", 8) +
                   struct.pack("<III", 0, 0, 0))
        self.assertEqual(len(payload), 33)
        work = tempfile.mkdtemp(prefix="l2m_test_")
        try:
            with self.assertRaises(ValueError):
                engine.render_frames([(0, engine.VIEWPORT, payload)],
                                     work, lambda: False, lambda f: None)
        finally:
            import shutil
            shutil.rmtree(work, ignore_errors=True)


class NamingTests(unittest.TestCase):
    def test_reserved_name_with_extension(self):
        self.assertEqual(engine.sanitize_name("CON.txt"), "CON_.txt")
        self.assertEqual(engine.sanitize_name("LPT9.mp4"), "LPT9_.mp4")

    def test_trailing_dots_and_spaces_are_removed(self):
        self.assertEqual(engine.sanitize_name("  a. . "), "a")
        self.assertEqual(engine.sanitize_name(".."), "recording")

    def test_unique_output_skips_mp4_and_chat(self):
        with tempfile.TemporaryDirectory() as d:
            base = os.path.join(d, "lecture.mp4")
            open(base, "wb").close()
            open(os.path.join(d, "lecture.txt"), "w").close()
            self.assertEqual(engine._unique_output(base),
                             os.path.join(d, "lecture_2.mp4"))
            open(os.path.join(d, "lecture_2.txt"), "w").close()
            self.assertEqual(engine._unique_output(base),
                             os.path.join(d, "lecture_3.mp4"))

    def test_chat_log_never_overwrites(self):
        with tempfile.TemporaryDirectory() as d:
            mp4 = os.path.join(d, "lecture.mp4")
            first = os.path.join(d, "lecture.txt")
            with open(first, "w", encoding="utf-8") as fh:
                fh.write("keep me")
            path = engine.write_chat_txt([], mp4, 0)
            self.assertEqual(path, os.path.join(d, "lecture_2.txt"))
            with open(first, encoding="utf-8") as fh:
                self.assertEqual(fh.read(), "keep me")
            with open(path, encoding="utf-8") as fh:
                self.assertIn("No chat messages", fh.read())


class AudioTests(unittest.TestCase):
    def test_gap_rule_matches_recorder_parity(self):
        # _audio_schedule returns sample offsets at 8000 Hz, not milliseconds.
        packets = [(0, b""), (240, b""), (800, b""), (820, b"")]
        self.assertEqual(engine._audio_schedule(packets),
                         [0, 1920, 6400, 8320])

    def test_small_gaps_are_joined(self):
        packets = [(0, b""), (360, b""), (720, b"")]
        self.assertEqual(engine._audio_schedule(packets), [0, 1920, 3840])


class PngTests(unittest.TestCase):
    @staticmethod
    def chunks(path):
        with open(path, "rb") as fh:
            data = fh.read()
        assert data[:8] == b"\x89PNG\r\n\x1a\n"
        pos = 8
        out = {}
        while pos < len(data):
            length = struct.unpack_from(">I", data, pos)[0]
            tag = data[pos + 4:pos + 8]
            body = data[pos + 8:pos + 8 + length]
            out[tag] = body
            pos += 12 + length
        return out

    def test_indexed_png_keeps_palette_and_pixels(self):
        indices = np.array([[0, 1], [2, 3]], dtype=np.uint8)
        palette = np.array([[10, 20, 30], [40, 50, 60],
                            [70, 80, 90], [100, 110, 120]], dtype=np.uint8)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "frame.png")
            engine.write_png_indexed(path, indices, palette)
            parts = self.chunks(path)
            width, height, depth, color = struct.unpack(">IIBB", parts[b"IHDR"][:10])
            self.assertEqual((width, height, depth, color), (2, 2, 8, 3))
            self.assertEqual(parts[b"PLTE"], palette.tobytes())
            raw = zlib.decompress(parts[b"IDAT"])
            self.assertEqual(raw, b"\x00\x00\x01\x00\x02\x03")


if __name__ == "__main__":
    unittest.main()
