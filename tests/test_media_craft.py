"""Automated creative craft diagnostic tests (sprite continuity/loop-seam & audio spectral craft)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ags._media_codecs import encode_png_rgba
from ags.media import check_sprite

ROOT = Path(__file__).resolve().parents[1]


def _make_canvas(w: int, h: int, fill: tuple[int, int, int, int] = (0, 0, 0, 0)) -> bytearray:
    return bytearray(bytes(fill) * (w * h))


def _fill_rect(buf: bytearray, w: int, x0: int, y0: int, x1: int, y1: int, color: tuple[int, int, int, int]) -> None:
    pix = bytes(color)
    for y in range(y0, y1):
        ro = y * w * 4
        for x in range(x0, x1):
            buf[ro + x * 4 : ro + x * 4 + 4] = pix


class TestSpriteCraftContinuity(unittest.TestCase):
    """Test multi-frame sprite continuity, blank-frame detection, pops, and loop-seam checks."""

    def test_media_py_line_count_budget(self) -> None:
        media_lines = (ROOT / "ags" / "media.py").read_text(encoding="utf-8").splitlines()
        self.assertLessEqual(len(media_lines), 650, f"ags/media.py has {len(media_lines)} lines (>650)")

    def test_smooth_cyclic_sprite_passes_continuity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            # 6-frame cyclic walk/bob returning smoothly to frame 0
            w, h, fw = 64 * 6, 64, 64
            buf = _make_canvas(w, h)
            offsets = (0, 1, 2, 1, 0, -1)
            for idx, dx in enumerate(offsets):
                fx = idx * fw
                _fill_rect(buf, w, fx + 20 + dx, 12, fx + 44 + dx, 24, (210, 60, 50, 255))
                _fill_rect(buf, w, fx + 20 + dx, 24, fx + 44 + dx, 42, (60, 90, 160, 255))
                _fill_rect(buf, w, fx + 20 + dx, 42, fx + 44 + dx, 58, (45, 48, 60, 255))
            sheet = root / "spr_hero_walk_smooth.png"
            sheet.write_bytes(encode_png_rgba(w, h, buf))

            res = check_sprite(sheet, cols=6, rows=1, force_stdlib=True)
            self.assertEqual(res["status"], "PASS", res)
            self.assertEqual(res["issues"], [])
            cont = res["metrics"]["continuity"]
            self.assertEqual(cont["total_cells"], 6)
            self.assertEqual(cont["active_frames"], 6)
            self.assertEqual(cont["blank_frames"], [])
            self.assertEqual(len(cont["coverage_pct_per_frame"]), 6)
            self.assertEqual(len(cont["centroids"]), 6)
            self.assertEqual(len(cont["adjacent_deltas"]), 5)
            self.assertLess(cont["max_adjacent_jump_ratio"], 2.2)
            self.assertLess(cont["loop_seam_ratio"], 2.0)

            # Single-frame sprite stays PASS and omits multi-frame continuity block
            single = root / "spr_hero_single.png"
            sbuf = _make_canvas(64, 64)
            _fill_rect(sbuf, 64, 20, 12, 44, 58, (210, 60, 50, 255))
            single.write_bytes(encode_png_rgba(64, 64, sbuf))
            res_single = check_sprite(single, cols=1, rows=1, force_stdlib=True)
            self.assertEqual(res_single["status"], "PASS", res_single)
            self.assertNotIn("continuity", res_single["metrics"])

    def test_blank_frame_in_cycle_warns_sprite_blank_frame(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            w, h, fw = 64 * 4, 64, 64
            buf = _make_canvas(w, h)
            for idx in (0, 1, 3):
                fx = idx * fw
                _fill_rect(buf, w, fx + 20, 12, fx + 44, 58, (200, 120, 60, 255))
            sheet = root / "spr_hero_blank_slot.png"
            sheet.write_bytes(encode_png_rgba(w, h, buf))

            res = check_sprite(sheet, cols=4, rows=1, force_stdlib=True)
            self.assertEqual(res["status"], "WARN", res)
            cont = res["metrics"]["continuity"]
            self.assertEqual(cont["blank_frames"], [2])
            self.assertEqual(cont["active_frames"], 3)
            self.assertIsNone(cont["centroids"][2])
            self.assertEqual(cont["coverage_pct_per_frame"][2], 0.0)
            self.assertTrue(any("SPRITE_BLANK_FRAME" in i for i in res["issues"]), res["issues"])

    def test_sudden_frame_pop_warns_continuity_pop_in_4_and_5_frame_sheets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            sb = {"sprites_2d": {"max_pivot_jitter_px": 24, "max_band_color_drift": 0.6}}
            for name, offsets in (
                ("spr_pop_5f.png", (0, 1, 22, 1, 0)),
                ("spr_pop_4f.png", (0, 1, 22, 1)),
            ):
                with self.subTest(name=name):
                    n = len(offsets)
                    w, h, fw = 64 * n, 64, 64
                    buf = _make_canvas(w, h)
                    for idx, dx in enumerate(offsets):
                        fx = idx * fw
                        _fill_rect(buf, w, fx + 12 + dx, 14, fx + 30 + dx, 56, (180, 75, 55, 255))
                    sheet = root / name
                    sheet.write_bytes(encode_png_rgba(w, h, buf))

                    res = check_sprite(sheet, cols=n, rows=1, style_bible=sb, force_stdlib=True)
                    self.assertEqual(res["status"], "WARN", res)
                    cont = res["metrics"]["continuity"]
                    self.assertGreaterEqual(cont["max_adjacent_jump_ratio"], 2.2)
                    self.assertGreaterEqual(cont["max_centroid_shift_px"], 15.0)
                    self.assertTrue(any("SPRITE_CONTINUITY_POP" in i for i in res["issues"]), res["issues"])

    def test_jarring_loop_seam_warns_and_burst_mode_exempts_loop_seam(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            # 5-frame centered sprite with an overlapping rising wing/arm band (4px/frame) snapping 16px at 4->0
            w, h, fw = 64 * 5, 64, 64
            buf = _make_canvas(w, h)
            arm_ys = (36, 32, 28, 24, 20)
            for idx, ay in enumerate(arm_ys):
                fx = idx * fw
                # Stable core torso keeps height/foot_y/cx/opaque constant across frames
                _fill_rect(buf, w, fx + 28, 10, fx + 36, 56, (90, 110, 150, 255))
                # 16px-tall overlapping band moves 4px/frame smoothly, then snaps 16px on loop wrap
                _fill_rect(buf, w, fx + 8, ay, fx + 56, ay + 16, (90, 110, 150, 255))
            sheet = root / "spr_hero_bad_loop.png"
            sheet.write_bytes(encode_png_rgba(w, h, buf))

            res = check_sprite(sheet, cols=5, rows=1, force_stdlib=True)
            self.assertEqual(res["status"], "WARN", res)
            cont = res["metrics"]["continuity"]
            self.assertGreaterEqual(cont["loop_seam_delta"], 0.35)
            self.assertGreaterEqual(cont["loop_seam_ratio"], 2.0)
            self.assertTrue(any("SPRITE_LOOP_SEAM_SNAP" in i for i in res["issues"]), res["issues"])
            self.assertFalse(any("SPRITE_CONTINUITY_POP" in i for i in res["issues"]), res["issues"])

            # One-shot burst mode suppresses loop-seam snap warning
            res_burst = check_sprite(sheet, cols=5, rows=1, allow_burst=True, force_stdlib=True)
            self.assertEqual(res_burst["status"], "PASS", res_burst)


if __name__ == "__main__":
    unittest.main()
