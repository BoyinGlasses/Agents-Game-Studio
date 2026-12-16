"""Automated creative craft diagnostic tests (sprite continuity/loop-seam & audio spectral craft)."""

from __future__ import annotations

import array
import math
import random
import struct
import tempfile
import time
import unittest
from pathlib import Path

from ags._media_codecs import analyze_audio_spectral_craft, encode_png_rgba, parse_wav_samples
from ags.media import check_audio, check_sprite
from ags.media_workshop import SFX_PRESETS, synth_sfx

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

    def test_allow_burst_exempts_radial_vfx_pivot_jitter_and_band_color_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            # 4-frame radial explosion: small bright orange core -> large yellow flash -> expanding red ring -> dark gray smoke
            w, h, fw = 64 * 4, 64, 64
            buf = _make_canvas(w, h)
            stages = (
                (26, 26, 38, 38, (255, 160, 20, 255)),  # foot_y=37, orange fire
                (16, 16, 48, 48, (255, 240, 80, 255)),  # foot_y=47, bright flash
                (8, 8, 56, 56, (220, 60, 30, 255)),     # foot_y=55, expanding blast
                (6, 6, 58, 58, (70, 72, 80, 255)),      # foot_y=57, dark smoke
            )
            for idx, (x0, y0, x1, y1, color) in enumerate(stages):
                fx = idx * fw
                _fill_rect(buf, w, fx + x0, y0, fx + x1, y1, color)
            sheet = root / "spr_vfx_explosion_01.png"
            sheet.write_bytes(encode_png_rgba(w, h, buf))

            res_strict = check_sprite(sheet, cols=4, rows=1, allow_burst=False, force_stdlib=True)
            self.assertEqual(res_strict["status"], "FAIL", res_strict)
            self.assertTrue(any("band color drift" in i for i in res_strict["issues"]), res_strict["issues"])
            self.assertTrue(any("foot-pivot jitter" in i for i in res_strict["issues"]), res_strict["issues"])
            self.assertTrue(any("opaque scale drift" in i for i in res_strict["issues"]), res_strict["issues"])

            res_burst = check_sprite(sheet, cols=4, rows=1, allow_burst=True, force_stdlib=True)
            self.assertEqual(res_burst["status"], "PASS", res_burst)
            self.assertEqual(res_burst["issues"], [])
            self.assertGreater(res_burst["metrics"]["max_band_color_drift"], 0.28)


def _write_wav(path: Path, samples: list[float], sr: int = 48000, fmt: int = 1, channels: int = 1) -> None:
    if fmt == 3:
        raw = array.array("f", samples).tobytes()
        bits = 32
    else:
        raw = array.array("h", [max(-32767, min(32767, int(round(s * 32767.0)))) for s in samples]).tobytes()
        bits = 16
    frame_bytes = channels * (bits // 8)
    hdr = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF", 36 + len(raw), b"WAVE", b"fmt ", 16, fmt, channels, sr, sr * frame_bytes, frame_bytes, bits, b"data", len(raw),
    )
    path.write_bytes(hdr + raw)


def _make_4zone_combat_hit(sr: int = 48000, dur_s: float = 0.28, seed: int = 7) -> list[float]:
    """Synthesize layered 4-zone impact: Transient (2-8kHz) + Body (150-2kHz) + Sub (20-150Hz) + Tail."""
    rng = random.Random(seed)
    n = int(sr * dur_s)
    out: list[float] = []
    for i in range(n):
        t = i / sr
        trans = rng.uniform(-1.0, 1.0) * math.exp(-t / 0.012) * 0.9
        body = math.sin(2.0 * math.pi * (420.0 * math.exp(-t * 18.0) + 160.0) * t) * math.exp(-t / 0.045) * 0.5
        sub = math.sin(2.0 * math.pi * (90.0 * math.exp(-t * 12.0) + 45.0) * t) * math.exp(-t / 0.08) * 0.5
        tail = (0.3 * math.sin(2.0 * math.pi * 3200.0 * t) + 0.3 * rng.uniform(-1.0, 1.0)) * math.exp(-t / 0.14) * 0.18
        out.append(0.45 * (trans + body + sub + tail))
    return out


class TestAudioSpectralCraft(unittest.TestCase):
    """Test pure-stdlib 3-band spectral balance, crest factor, and combat pure-tone advisory."""

    def test_rich_4zone_combat_wav_passes_with_balanced_bands(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            wav = root / "sfx_combat_hit_layered_01.wav"
            _write_wav(wav, _make_4zone_combat_hit(), sr=48000, fmt=1)

            res = check_audio(wav)
            self.assertEqual(res["status"], "PASS", res)
            self.assertEqual(res["issues"], [])
            sc = res["metrics"]["spectral_craft"]
            self.assertGreater(sc["sub_pct"], 0.10)
            self.assertGreater(sc["mid_pct"], 0.10)
            self.assertGreaterEqual(sc["high_pct"], 0.02)
            self.assertAlmostEqual(sc["sub_pct"] + sc["mid_pct"] + sc["high_pct"], 1.0, places=2)
            self.assertGreater(sc["crest_factor_db"], 8.0)
            self.assertLess(sc["tonal_dominance"], 0.90)

    def test_raw_sine_combat_sfx_warns_thin_pure_tone(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            sr = 48000
            amp = 10 ** (-12.0 / 20.0)
            raw_sine = [amp * math.sin(2.0 * math.pi * 440.0 * i / sr) for i in range(sr // 2)]

            for fname, fmt in (
                ("sfx_combat_hit_01.wav", 1),
                ("sfx_sword_slash_01.wav", 3),
                ("sfx_boss_impact.wav", 1),
                ("sfx_parry_01.wav", 1),
                ("sfx_explosion_01.wav", 1),
            ):
                with self.subTest(fname=fname, fmt=fmt):
                    wav = root / fname
                    _write_wav(wav, raw_sine, sr=sr, fmt=fmt)
                    res = check_audio(wav)
                    self.assertEqual(res["status"], "WARN", res)
                    sc = res["metrics"]["spectral_craft"]
                    self.assertGreater(sc["tonal_dominance"], 0.92)
                    self.assertLess(sc["high_pct"], 0.02)
                    self.assertLess(sc["crest_factor_db"], 4.5)
                    self.assertGreater(sc["mid_pct"], 0.95)
                    self.assertTrue(any("AUDIO_THIN_PURE_TONE" in i for i in res["issues"]), res["issues"])
                    self.assertTrue(any("Transient / Body / Sub / Tail" in i for i in res["issues"]), res["issues"])

    def test_ui_and_music_clips_exempt_from_combat_pure_tone_warning(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            sr = 48000
            amp = 10 ** (-14.0 / 20.0)
            raw_sine = [amp * math.sin(2.0 * math.pi * 440.0 * i / sr) for i in range(sr // 2)]

            for fname, loop in (
                ("sfx_ui_confirm_01.wav", False),
                ("bgm_boss_theme.wav", False),
                ("bgm_boss_theme.wav", True),
                ("mus_attack_loop.wav", False),
                ("amb_boss_arena.wav", False),
                ("sfx_combat_hit_01.wav", True),
            ):
                with self.subTest(fname=fname, loop=loop):
                    wav = root / fname
                    _write_wav(wav, raw_sine, sr=sr, fmt=1)
                    res = check_audio(wav, loop=loop)
                    self.assertEqual(res["status"], "PASS", res)
                    self.assertEqual(res["issues"], [])
                    sc = res["metrics"]["spectral_craft"]
                    self.assertGreater(sc["tonal_dominance"], 0.92)
                    self.assertLess(sc["crest_factor_db"], 4.5)

    def test_out_of_phase_stereo_and_large_wav_speed_budget(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            sr = 48000
            amp = 10 ** (-12.0 / 20.0)
            # Inverted-phase stereo (L = +s, R = -s): naive mono sum would cancel to zero
            n_fr = sr // 4
            inv_stereo = [
                v
                for i in range(n_fr)
                for s in (amp * math.sin(2.0 * math.pi * 440.0 * i / sr),)
                for v in (s, -s)
            ]
            wav_inv = root / "sfx_combat_hit_stereo.wav"
            _write_wav(wav_inv, inv_stereo, sr=sr, fmt=1, channels=2)
            res_inv = check_audio(wav_inv)
            self.assertEqual(res_inv["status"], "WARN", res_inv)
            self.assertGreater(res_inv["metrics"]["spectral_craft"]["tonal_dominance"], 0.92)
            self.assertTrue(any("AUDIO_THIN_PURE_TONE" in i for i in res_inv["issues"]))

            # Large 5-second stereo WAV: spectral craft estimator stays strictly <50ms
            long_samples = [
                v
                for i in range(sr * 5)
                for s in (amp * math.sin(2.0 * math.pi * 220.0 * i / sr),)
                for v in (s, s)
            ]
            wav_big = root / "bgm_long_track.wav"
            _write_wav(wav_big, long_samples, sr=sr, fmt=1, channels=2)
            _, channels, sample_rate, _, arr, scale, bias = parse_wav_samples(wav_big.read_bytes())
            t0 = time.perf_counter()
            sc = analyze_audio_spectral_craft(arr, channels, sample_rate, scale, bias, 0, -12.0, -15.0)
            dt_ms = (time.perf_counter() - t0) * 1000.0
            self.assertLess(dt_ms, 50.0, f"spectral_craft took {dt_ms:.1f}ms (>=50ms)")
            self.assertGreater(sc["mid_pct"], 0.95)

    def test_all_synth_sfx_presets_populate_spectral_craft_without_false_warnings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / "project.yaml").write_text("schema_version: 3\n", encoding="utf-8")
            for preset in SFX_PRESETS:
                with self.subTest(preset=preset):
                    out_wav = root / "assets" / "audio" / f"sfx_core_{preset}_01.wav"
                    res = synth_sfx(preset, out_wav, variations=1, seed=42, root=root)
                    self.assertEqual(res["status"], "PASS", res)
                    qa = check_audio(out_wav, root=root)
                    self.assertEqual(qa["status"], "PASS", f"{preset}: {qa}")
                    sc = qa["metrics"]["spectral_craft"]
                    self.assertIn("crest_factor_db", sc)
                    self.assertGreater(sc["crest_factor_db"], 4.5)

    def test_high_sample_rate_boxcar_decimation_suppresses_ultrasonic_aliasing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            # Ultrasonic tones at eff_sr + 440Hz alias straight into 440Hz mid-band under point-decimation,
            # but boxcar/mean decimation across `decim` samples attenuates them by >30 dB.
            for sr, ultra_hz in ((66150, 22490.0), (96000, 24440.0), (192000, 24440.0)):
                with self.subTest(sr=sr):
                    n = sr // 4
                    samples = [
                        0.15 * math.sin(2.0 * math.pi * 80.0 * i / sr)
                        + 0.50 * math.sin(2.0 * math.pi * ultra_hz * i / sr)
                        for i in range(n)
                    ]
                    wav = root / f"sfx_master_{sr}.wav"
                    _write_wav(wav, samples, sr=sr, fmt=1)
                    _, channels, sample_rate, _, arr, scale, bias = parse_wav_samples(wav.read_bytes())
                    sc = analyze_audio_spectral_craft(arr, channels, sample_rate, scale, bias, 0, -3.5, -9.0)
                    self.assertGreater(sc["sub_pct"], 0.90, f"sr={sr}: {sc}")
                    self.assertLess(sc["mid_pct"], 0.05, f"sr={sr}: {sc}")


if __name__ == "__main__":
    unittest.main()
