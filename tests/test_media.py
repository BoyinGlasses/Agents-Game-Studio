"""Comprehensive Wave 1 creative kernel, media QA, workshop, and red-team anti-bypass test suite."""

from __future__ import annotations

import array
import hashlib
import io
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import unittest
import wave
import zlib
from pathlib import Path
from unittest import mock

from ags._media_codecs import (
    clean_sprite_rgba,
    decode_png_rgba,
    decode_png_stdlib,
    detect_sprite_grid,
    encode_png_rgba,
    fast_file_digest,
    probe_image_dims,
    turntable_quadrant_occupancy,
)
from ags.adapters.common import bundle_standalone_cli
from ags.checks import verify_project
from ags.config import resolve_config
from ags.hooks import run_hook_cli
from ags.mcp import handle_mcp_request
from ags.media import (
    _SPRITE_NAME_RE,
    check_audio,
    check_font,
    check_gltf,
    check_media_all,
    check_shader,
    check_shader_text,
    check_sprite,
    check_value,
    compute_media_hash,
    run_media_check,
    scan_banned_fonts_in_text,
)
from ags.media_workshop import (
    SFX_PRESETS,
    build_clean_3d_bpy_script,
    build_contact_sheet,
    clean_3d,
    clean_sprite,
    generate_svg_icon,
    master_audio,
    synth_sfx,
)
from ags.studio_checks import run_check_assets
from tests.test_story_review import review_record

ROOT = Path(__file__).resolve().parents[1]


def _make_rgba_canvas(w: int, h: int, fill: tuple[int, int, int, int] = (0, 0, 0, 0)) -> bytearray:
    return bytearray(bytes(fill) * (w * h))


def _fill_rect(buf: bytearray, w: int, x0: int, y0: int, x1: int, y1: int, color: tuple[int, int, int, int]) -> None:
    pix = bytes(color)
    for y in range(y0, y1):
        ro = y * w * 4
        for x in range(x0, x1):
            buf[ro + x * 4 : ro + x * 4 + 4] = pix


def _make_16bit_rgba_png(w: int, h: int, color: tuple[int, int, int, int]) -> bytes:
    raw = bytearray()
    r, g, b, a = (c << 8 | c for c in color)
    px = struct.pack(">HHHH", r, g, b, a)
    for _ in range(h):
        raw.append(0)
        raw.extend(px * w)
    def ck(t: bytes, d: bytes) -> bytes:
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", w, h, 16, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + ck(b"IHDR", ihdr) + ck(b"IDAT", zlib.compress(bytes(raw))) + ck(b"IEND", b"")


def _make_indexed_plte_trns_png(w: int, h: int) -> bytes:
    plte = bytes([0, 0, 0, 220, 40, 40, 40, 200, 120])
    trns = bytes([0, 255, 255])
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        for x in range(w):
            raw.append(1 if (4 <= x < w - 4 and 4 <= y < h - 4) else 0)
    def ck(t: bytes, d: bytes) -> bytes:
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 3, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + ck(b"IHDR", ihdr) + ck(b"PLTE", plte) + ck(b"tRNS", trns) + ck(b"IDAT", zlib.compress(bytes(raw))) + ck(b"IEND", b"")


def _build_glb(gltf_obj: dict, bin_blob: bytes = b"") -> bytes:
    jbytes = json.dumps(gltf_obj, separators=(",", ":")).encode("utf-8")
    jpad = (4 - (len(jbytes) % 4)) % 4
    jbytes += b" " * jpad
    chunks = struct.pack("<II", len(jbytes), 0x4E4F534A) + jbytes
    if bin_blob:
        bpad = (4 - (len(bin_blob) % 4)) % 4
        bbytes = bin_blob + (b"\x00" * bpad)
        chunks += struct.pack("<II", len(bbytes), 0x004E4942) + bbytes
    return struct.pack("<4sII", b"glTF", 2, 12 + len(chunks)) + chunks


def _write_wav(path: Path, samples: list[float], sr: int = 48000, fmt: int = 1, channels: int = 1) -> None:
    if fmt == 3:
        arr = array.array("f", samples)
        raw = arr.tobytes()
        bits = 32
    else:
        arr = array.array("h", [max(-32767, min(32767, int(round(s * 32767.0)))) for s in samples])
        raw = arr.tobytes()
        bits = 16
    frame_bytes = channels * (bits // 8)
    hdr = struct.pack("<4sI4s4sIHHIIHH4sI", b"RIFF", 36 + len(raw), b"WAVE", b"fmt ", 16, fmt, channels, sr, sr * frame_bytes, frame_bytes, bits, b"data", len(raw))
    path.write_bytes(hdr + raw)


class TestMediaQaAndWorkshop(unittest.TestCase):
    """Test pure-stdlib PNG/glTF/WAV/OGG/Font/Shader QA + Tier-A/Tier-B workshop."""

    def test_sprite_2d_drift_scale_pixel_art_palette_and_16bit_indexed_decoders(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # 1) 3-frame strip (96x32): frames 0 & 1 red hair -> PASS; frame 2 white hair -> FAIL top band
            buf = _make_rgba_canvas(64, 32)
            for fx in (0, 32):
                _fill_rect(buf, 64, fx + 8, 4, fx + 24, 12, (210, 40, 40, 255))
                _fill_rect(buf, 64, fx + 8, 12, fx + 24, 22, (60, 80, 140, 255))
                _fill_rect(buf, 64, fx + 8, 22, fx + 24, 30, (40, 40, 50, 255))
            ok_sheet = root / "spr_hero_ok.png"
            ok_sheet.write_bytes(encode_png_rgba(64, 32, buf))
            res_ok = check_sprite(ok_sheet, cols=2, rows=1, force_stdlib=True)
            self.assertEqual(res_ok["status"], "PASS", res_ok)

            buf3 = _make_rgba_canvas(96, 32)
            for idx, fx in enumerate((0, 32, 64)):
                hair = (245, 245, 245, 255) if idx == 2 else (210, 40, 40, 255)
                _fill_rect(buf3, 96, fx + 8, 4, fx + 24, 12, hair)
                _fill_rect(buf3, 96, fx + 8, 12, fx + 24, 22, (60, 80, 140, 255))
                _fill_rect(buf3, 96, fx + 8, 22, fx + 24, 30, (40, 40, 50, 255))
            drift_sheet = root / "spr_hero_drift.png"
            drift_sheet.write_bytes(encode_png_rgba(96, 32, buf3))
            res_drift = check_sprite(drift_sheet, cols=3, rows=1)
            self.assertEqual(res_drift["status"], "FAIL")
            self.assertTrue(any("frame 2" in i and "top" in i for i in res_drift["issues"]), res_drift)

            # 2) 35% height collapse -> FAIL max_scale_drift_pct
            buf_sh = _make_rgba_canvas(64, 32)
            _fill_rect(buf_sh, 64, 8, 4, 24, 30, (200, 60, 60, 255))
            _fill_rect(buf_sh, 64, 40, 13, 56, 30, (200, 60, 60, 255))
            shrink_sheet = root / "spr_hero_shrink.png"
            shrink_sheet.write_bytes(encode_png_rgba(64, 32, buf_sh))
            res_sh = check_sprite(shrink_sheet, cols=2, rows=1)
            self.assertEqual(res_sh["status"], "FAIL")
            self.assertTrue(any("max_scale_drift_pct" in i for i in res_sh["issues"]), res_sh)

            # 3) pixel_art blurry semi-alpha edge -> FAIL
            buf_pa = _make_rgba_canvas(32, 32)
            _fill_rect(buf_pa, 32, 6, 6, 26, 26, (180, 60, 60, 255))
            _fill_rect(buf_pa, 32, 4, 6, 6, 26, (180, 60, 60, 120))
            pa_sheet = root / "spr_pixel_blur.png"
            pa_sheet.write_bytes(encode_png_rgba(32, 32, buf_pa))
            res_pa = check_sprite(pa_sheet, cols=1, rows=1, style_bible={"sprites_2d": {"render_mode": "pixel_art"}})
            self.assertEqual(res_pa["status"], "FAIL")
            self.assertTrue(any("semi-transparent" in i for i in res_pa["issues"]), res_pa)

            # 4) CIE Lab Delta-E76 out-of-palette -> FAIL
            sb_pal = {"palette": {"foreground": ["#141622", "#1E2233"], "max_delta_e": 20}}
            res_pal = check_sprite(ok_sheet, cols=2, rows=1, style_bible=sb_pal)
            self.assertIn(res_pal["status"], ("WARN", "FAIL"))
            self.assertTrue(any("Delta-E76" in i for i in res_pal["issues"]), res_pal)

            # 5) 16-bit RGBA & indexed PLTE+tRNS decode cleanly in pure-stdlib mode
            p16 = root / "spr_16bit.png"
            p16.write_bytes(_make_16bit_rgba_png(16, 16, (200, 80, 40, 255)))
            w16, h16, rgba16, _ = decode_png_stdlib(p16.read_bytes())
            self.assertEqual((w16, h16, rgba16[0], rgba16[3]), (16, 16, 200, 255))
            self.assertEqual(check_sprite(p16, cols=1, rows=1, force_stdlib=True)["status"], "PASS")

            pidx = root / "spr_indexed.png"
            pidx.write_bytes(_make_indexed_plte_trns_png(16, 16))
            wi, hi, rgbai, _ = decode_png_stdlib(pidx.read_bytes())
            self.assertEqual((wi, hi, rgbai[3]), (16, 16, 0))
            self.assertEqual(check_sprite(pidx, cols=1, rows=1, force_stdlib=True)["status"], "PASS")

    def test_unity_single_sprite_meta_skips_horizontal_strip_heuristic(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # 64x32 wide static prop whose left/right halves differ dramatically in color & height
            buf = _make_rgba_canvas(64, 32)
            _fill_rect(buf, 64, 4, 2, 28, 30, (210, 40, 40, 255))
            _fill_rect(buf, 64, 36, 14, 60, 28, (30, 180, 220, 255))
            prop = root / "exitDoor_00.png"
            prop.write_bytes(encode_png_rgba(64, 32, buf))
            meta = root / "exitDoor_00.png.meta"

            # Negative control: spriteMode: 2 (Multiple) still slices 2x1 and flags frame drift
            meta.write_text("fileFormatVersion: 2\nTextureImporter:\n  spriteMode: 2\n", encoding="utf-8")
            res_multi = check_sprite(prop, force_stdlib=True)
            self.assertEqual(res_multi["status"], "FAIL", res_multi)

            # Positive control: spriteMode: 1 (Single static sprite) checks whole image as 1x1 -> PASS
            meta.write_text("fileFormatVersion: 2\nTextureImporter:\n  spriteMode: 1\n", encoding="utf-8")
            res_single = check_sprite(prop, force_stdlib=True)
            self.assertEqual(res_single["status"], "PASS", res_single)

            # Safety guard: empty transparent spriteMode: 1 PNG STILL fails
            empty_png = root / "emptyProp_00.png"
            empty_png.write_bytes(encode_png_rgba(64, 32, _make_rgba_canvas(64, 32)))
            (root / "emptyProp_00.png.meta").write_text(
                "fileFormatVersion: 2\nTextureImporter:\n  spriteMode: 1\n", encoding="utf-8"
            )
            res_empty = check_sprite(empty_png, force_stdlib=True)
            self.assertEqual(res_empty["status"], "FAIL", res_empty)
            self.assertTrue(any("fully transparent" in i for i in res_empty["issues"]), res_empty)

    def test_viewport_value_squint_dark_mood_clear_color_void_and_bloom_clipping(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # 1) Asymmetric Rule-of-Thirds menu -> PASS
            buf_menu = _make_rgba_canvas(320, 180, (24, 28, 44, 255))
            _fill_rect(buf_menu, 320, 12, 20, 108, 160, (215, 200, 170, 255))
            _fill_rect(buf_menu, 320, 120, 50, 290, 140, (55, 65, 92, 255))
            p_menu = root / "menu_capture.png"
            p_menu.write_bytes(encode_png_rgba(320, 180, buf_menu))
            self.assertEqual(check_value(p_menu)["status"], "PASS")

            # 2) dark_mood: true gothic #141622 scene (~60% deep shadows + midground + crisp focal contrast) -> PASS (while dark_mood: false warns)
            buf_dark = _make_rgba_canvas(320, 180, (8, 9, 14, 255))
            _fill_rect(buf_dark, 320, 40, 20, 280, 110, (20, 22, 34, 255))
            _fill_rect(buf_dark, 320, 130, 50, 190, 130, (232, 223, 209, 255))
            p_dark = root / "gothic_capture.png"
            p_dark.write_bytes(encode_png_rgba(320, 180, buf_dark))
            res_dark_off = check_value(p_dark, style_bible={"lighting": {"dark_mood": False}})
            self.assertEqual(res_dark_off["status"], "WARN", res_dark_off)
            res_dark = check_value(p_dark, style_bible={"lighting": {"dark_mood": True}})
            self.assertEqual(res_dark["status"], "PASS", res_dark)

            # 3) Unity #314D79 & Godot #4D4D4D clear-color greybox -> FAIL
            for name, col in (("unity.png", (49, 77, 121, 255)), ("godot.png", (77, 77, 77, 255))):
                p_clr = root / name
                p_clr.write_bytes(encode_png_rgba(320, 180, _make_rgba_canvas(320, 180, col)))
                res_c = check_value(p_clr)
                self.assertEqual(res_c["status"], "FAIL", name)

            # 4) Clipped bloom whiteout -> FAIL
            buf_bl = _make_rgba_canvas(320, 180, (30, 34, 48, 255))
            _fill_rect(buf_bl, 320, 40, 20, 220, 140, (254, 254, 254, 255))
            p_bl = root / "bloom_capture.png"
            p_bl.write_bytes(encode_png_rgba(320, 180, buf_bl))
            res_bl = check_value(p_bl)
            self.assertEqual(res_bl["status"], "FAIL")
            self.assertTrue(any("clipping" in i.lower() for i in res_bl["issues"]))

    def test_gltf_world_matrix_cm_m_bounds_embedded_4k_texture_pbr_srgb_and_turntable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # 1) Grounded mesh mixing parent column-major matrix (m[13]=0.3) + child TRS (ty=0.2) offsetting local -0.5 -> world min_y=0.0
            gltf_ok = {
                "asset": {"version": "2.0"},
                "scenes": [{"nodes": [0]}],
                "nodes": [
                    {"matrix": [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0.3, 0, 1], "children": [1]},
                    {"translation": [0, 0.2, 0], "mesh": 0},
                ],
                "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3, "material": 0}]}],
                "accessors": [
                    {"count": 24, "min": [-0.5, -0.5, -0.5], "max": [0.5, 1.3, 0.5]},
                    {"count": 24},
                    {"count": 24},
                    {"count": 36},
                ],
            }
            p_ok = root / "hero_knight.glb"
            p_ok.write_bytes(_build_glb(gltf_ok))
            res_ok = check_gltf(p_ok, category="hero")
            self.assertEqual(res_ok["status"], "PASS", res_ok)
            self.assertAlmostEqual(res_ok["metrics"]["world_min_y"], 0.0, places=3)
            self.assertAlmostEqual(res_ok["metrics"]["height_m"], 1.8, places=3)

            # 2) 100x FBX cm/m 180m tall hero -> FAIL unit_height_range_m
            gltf_cm = json.loads(json.dumps(gltf_ok))
            gltf_cm["accessors"][0] = {"count": 24, "min": [-50.0, -0.5, -50.0], "max": [50.0, 179.5, 50.0]}
            p_cm = root / "hero_giant.glb"
            p_cm.write_bytes(_build_glb(gltf_cm))
            res_cm = check_gltf(p_cm, category="hero")
            self.assertEqual(res_cm["status"], "FAIL")
            self.assertTrue(any("unit_height_range_m" in i for i in res_cm["issues"]), res_cm)

            # 3) Embedded 4096x4096 PNG header inside prop .glb -> FAIL max_texture_px
            fake_4k_png = b"\x89PNG\r\n\x1a\n" + struct.pack(">I4sIIBBBBB", 13, b"IHDR", 4096, 4096, 8, 6, 0, 0, 0) + b"\x00" * 16
            gltf_4k = json.loads(json.dumps(gltf_ok))
            gltf_4k["bufferViews"] = [{"buffer": 0, "byteOffset": 0, "byteLength": len(fake_4k_png)}]
            gltf_4k["images"] = [{"bufferView": 0, "mimeType": "image/png"}]
            p_4k = root / "prop_crate.glb"
            p_4k.write_bytes(_build_glb(gltf_4k, fake_4k_png))
            res_4k = check_gltf(p_4k, category="prop")
            self.assertEqual(res_4k["status"], "FAIL")
            self.assertTrue(any("max_texture_px" in i for i in res_4k["issues"]), res_4k)

            # 4) Missing TEXCOORD_0 & tri-budget overflow -> FAIL
            gltf_bad = json.loads(json.dumps(gltf_ok))
            del gltf_bad["meshes"][0]["primitives"][0]["attributes"]["TEXCOORD_0"]
            gltf_bad["accessors"][3]["count"] = 12000 * 3
            p_bad = root / "prop_bad.glb"
            p_bad.write_bytes(_build_glb(gltf_bad))
            res_bad = check_gltf(p_bad, category="prop")
            self.assertEqual(res_bad["status"], "FAIL")
            self.assertTrue(any("TEXCOORD_0" in i for i in res_bad["issues"]))
            self.assertTrue(any("Triangle count" in i for i in res_bad["issues"]))

            # 5) *_normal.png with Unity .meta sRGBTexture: 1 / Godot .import srgb=1 + empty 0%-silhouette _turntable.png -> FAIL in check_media_all
            (root / "project.yaml").write_text("schema_version: 3\n", encoding="utf-8")
            (root / "assets" / "tex").mkdir(parents=True)
            (root / "production" / "qa" / "evidence").mkdir(parents=True)
            nrm_u = root / "assets" / "tex" / "hero_normal.png"
            nrm_u.write_bytes(encode_png_rgba(16, 16, _make_rgba_canvas(16, 16, (128, 128, 255, 255))))
            Path(str(nrm_u) + ".meta").write_text("TextureImporter:\n  sRGBTexture: 1\n", encoding="utf-8")
            nrm_g = root / "assets" / "tex" / "rock_orm.png"
            nrm_g.write_bytes(encode_png_rgba(16, 16, _make_rgba_canvas(16, 16, (128, 128, 128, 255))))
            Path(str(nrm_g) + ".import").write_text("[params]\nflags/srgb=1\n", encoding="utf-8")
            tt = root / "production" / "qa" / "evidence" / "prop_turntable.png"
            tt.write_bytes(encode_png_rgba(128, 128, _make_rgba_canvas(128, 128, (30, 30, 35, 255))))

            rec = check_media_all(root=root, write_receipt=False)
            self.assertEqual(rec["verdict"], "FAIL")
            all_issues = [i for c in rec["checks"] for i in c.get("issues", [])]
            self.assertTrue(any("sRGBTexture: 1" in i for i in all_issues), all_issues)
            self.assertTrue(any("srgb=1" in i for i in all_issues), all_issues)
            self.assertTrue(any("turntable quadrant" in i for i in all_issues), all_issues)

    def test_audio_wav_rejects_truncated_chunks_and_partial_samples(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "sfx_tone.wav"
            _write_wav(wav, [0.0, 0.2, 0.0, -0.2] * 2400)
            original = check_audio(wav)
            self.assertEqual(original["status"], "PASS", original)
            self.assertEqual(original["metrics"]["duration_ms"], 200)
            raw = bytearray(wav.read_bytes())
            for missing in (1, 2):
                with self.subTest(missing=missing):
                    wav.write_bytes(raw[:-missing])
                    self.assertEqual(check_audio(wav)["status"], "FAIL")
            # Even a correctly padded data chunk cannot contain half a PCM16 sample.
            struct.pack_into("<I", raw, 40, len(raw) - 45)
            wav.write_bytes(raw)
            self.assertEqual(check_audio(wav)["status"], "FAIL")

    def test_audio_ogg_multipage_duration_and_truncation(self) -> None:
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            self.skipTest("ffmpeg unavailable")
        encoders = subprocess.check_output([ffmpeg, "-v", "error", "-encoders"], text=True, encoding="utf-8", errors="replace", timeout=10)
        with tempfile.TemporaryDirectory() as tmp:
            ogg = Path(tmp) / "sfx_tone.ogg"
            for codec, ms in (("libopus", 1495), ("libopus", 1990), ("libvorbis", 1990)):
                with self.subTest(codec=codec, ms=ms):
                    if codec not in encoders:
                        self.skipTest(f"{codec} encoder unavailable")
                    tone = f"sine=frequency=440:sample_rate=48000:duration={ms / 1000}"
                    raw = subprocess.check_output([ffmpeg, "-v", "error", "-f", "lavfi", "-i", tone,
                                                   "-c:a", codec, "-f", "ogg", "-"], timeout=10)
                    ogg.write_bytes(raw)
                    result = check_audio(ogg)
                    self.assertEqual(result["status"], "PASS", result)
                    with self.subTest(check="duration"):
                        self.assertEqual(result["metrics"].get("duration_ms"), ms)
                    # The first audio page still decodes when the final page is cut short or lost.
                    last = raw.rindex(b"OggS")
                    previous = raw.rindex(b"OggS", 0, last)
                    for data in (raw[:-1], raw[:last], raw[:previous] + raw[last:]):
                        with self.subTest(size=len(data)):
                            ogg.write_bytes(data)
                            damaged = check_audio(ogg)
                            self.assertEqual(damaged["status"], "FAIL", damaged)
                            self.assertFalse(damaged["metrics"]["ogg_container_verified"])

    def test_audio_pcm16_ieee_float32_clipping_leading_silence_loop_seam_and_ogg(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sr = 48000
            n = sr // 2
            amp = 10 ** (-14.0 / 20.0)
            clean_wave = [amp * math.sin(2.0 * math.pi * 440.0 * i / sr) for i in range(n)]

            # 1) 16-bit PCM & 32-bit IEEE_FLOAT (-14 dBFS) -> PASS fast
            w16 = root / "sfx_ok_16.wav"
            _write_wav(w16, clean_wave, sr=sr, fmt=1)
            self.assertEqual(check_audio(w16)["status"], "PASS")

            w32f = root / "sfx_ok_32f.wav"
            _write_wav(w32f, clean_wave, sr=sr, fmt=3)
            t0 = time.perf_counter()
            res32 = check_audio(w32f)
            dt_ms = (time.perf_counter() - t0) * 1000.0
            self.assertEqual(res32["status"], "PASS", res32)
            self.assertEqual(res32["metrics"]["format_tag"], 3)
            self.assertLess(dt_ms, 100.0)

            # 2) 0 dBFS clipping -> FAIL
            w_clip = root / "sfx_clip.wav"
            _write_wav(w_clip, [1.0 * math.sin(2.0 * math.pi * 440.0 * i / sr) for i in range(n)], sr=sr, fmt=3)
            self.assertEqual(check_audio(w_clip)["status"], "FAIL")

            # 3) 80ms leading silence on one-shot SFX -> FAIL
            w_lead = root / "sfx_lead.wav"
            _write_wav(w_lead, [0.0] * int(sr * 0.08) + clean_wave, sr=sr, fmt=1)
            res_lead = check_audio(w_lead, loop=False)
            self.assertEqual(res_lead["status"], "FAIL")
            self.assertTrue(any("Leading silence" in i for i in res_lead["issues"]))

            # 4) --loop boundary step jump -> FAIL
            w_loop = root / "bgm_jump_loop.wav"
            bad_loop = [0.25 if i == 0 else (-0.25 if i == n - 1 else amp * math.sin(2.0 * math.pi * 220.0 * i / sr)) for i in range(n)]
            _write_wav(w_loop, bad_loop, sr=sr, fmt=3)
            res_loop = check_audio(w_loop, loop=True)
            self.assertEqual(res_loop["status"], "FAIL")
            self.assertTrue(any("Loop wrap-boundary" in i for i in res_loop["issues"]))

            # A single active channel has half the power of two, even when the channels have opposite phase.
            for left, right, rms in ((1, 0, -20.02), (0, 1, -20.02), (1, -1, -17.01)):
                with self.subTest(left=left, right=right):
                    stereo = root / "stereo.wav"
                    samples = [v for s in clean_wave for v in (s * left, s * right)] * 5
                    _write_wav(stereo, samples, channels=2)
                    result = check_audio(stereo)
                    self.assertEqual(result["status"], "PASS", result)
                    self.assertEqual(result["metrics"]["rms_dbfs"], rms)
                    self.assertEqual(result["metrics"]["leading_silence_ms"], 0.02)

            # A regular stride can land on every zero crossing even in mono.
            with self.subTest(signal="phase"):
                tone = root / "phase.wav"
                _write_wav(tone, [0.0, 0.5, 0.0, -0.5] * 30000)
                self.assertEqual(check_audio(tone)["metrics"]["rms_dbfs"], -9.03)
            with self.subTest(signal="partial frame"):
                partial = root / "partial.wav"
                _write_wav(partial, clean_wave + [0.0], channels=2)
                self.assertEqual(check_audio(partial)["status"], "FAIL")

            # OggS and a codec signature alone do not establish a valid stream.
            for name, signature in (("v.ogg", b"\x01vorbis"), ("o.ogg", b"OpusHead")):
                op = root / name
                op.write_bytes(b"OggS" + bytes(24) + signature + bytes(64))
                with self.subTest(name=name, tools="missing"), mock.patch.dict(os.environ, {"PATH": ""}):
                    res_o = check_audio(op)
                    self.assertEqual(res_o["status"], "NOT_ASSESSED", res_o)
                    self.assertTrue(res_o["metrics"]["ogg_header_recognized"])
                    self.assertFalse(res_o["metrics"]["ogg_container_verified"])
                    self.assertEqual(res_o["metrics"]["decode_status"], "NOT_ASSESSED")
                    self.assertTrue(res_o["issues"])

            # A 10 ms, 48 kHz Opus tone from ffmpeg, so validation does not require a local encoder.
            ogg = root / "tone.ogg"
            ogg.write_bytes(self._SAMPLE_OPUS_OGG)
            with mock.patch.dict(os.environ, {"PATH": ""}):
                unassessed = check_audio(ogg)
                self.assertEqual(unassessed["status"], "NOT_ASSESSED", unassessed)
                self.assertFalse(unassessed["metrics"]["ogg_container_verified"])
            with mock.patch("shutil.which", {"ffprobe": "ffprobe", "ffmpeg": "ffmpeg"}.get):
                empty = subprocess.CompletedProcess(["ffprobe"], 0, '{"streams": []}', "")
                with self.subTest(tools="probe without audio"), mock.patch("subprocess.run", return_value=empty):
                    self.assertEqual(check_audio(ogg)["status"], "FAIL")
                probe = subprocess.CompletedProcess(["ffprobe"], 0, '{"streams": [{"sample_rate": "48000", "duration": "0.0165"}]}', "")
                for code, message in ((1, "Error parsing the packet header"), (0, "CRC mismatch!")):
                    error = subprocess.CompletedProcess(["ffmpeg"], code, "", message)
                    with self.subTest(error=message), mock.patch("subprocess.run", side_effect=[probe, error]):
                        damaged = check_audio(ogg)
                        self.assertEqual(damaged["status"], "FAIL", damaged)
                        self.assertEqual(damaged["metrics"]["probe_status"], "PASS")
                        self.assertEqual(damaged["metrics"]["decode_status"], "FAIL")
                        self.assertFalse(damaged["metrics"]["ogg_container_verified"])
                # A successful process exit can still mean only a prefix was decoded.
                decoded = subprocess.CompletedProcess(["ffmpeg"], 0, "", "")
                with self.subTest(tools="clean decode"), mock.patch("subprocess.run", side_effect=[probe, decoded]):
                    valid = check_audio(ogg)
                    self.assertEqual(valid["status"], "PASS", valid)
                    self.assertEqual(valid["metrics"]["duration_ms"], 10)
                raw = ogg.read_bytes()
                for data in (raw[:-1], raw[:-1] + bytes([raw[-1] ^ 1])):
                    with self.subTest(size=len(data)), mock.patch("subprocess.run", side_effect=[probe, decoded]):
                        ogg.write_bytes(data)
                        damaged = check_audio(ogg)
                        self.assertEqual(damaged["status"], "FAIL", damaged)
                        self.assertFalse(damaged["metrics"]["ogg_container_verified"])

    _SAMPLE_OPUS_OGG = bytes.fromhex(
        "4f6767530002000000000000000000000000000000000228b57201134f707573486561640101380180bb0000"
        "0000004f6767530000000000000000000000000000010000004995be54012e4f707573546167730600000066"
        "666d7065670100000014000000656e636f6465723d4c617663206c69626f7075734f67675300041803000000"
        "0000000000000002000000b170faba012148822ed96c45654522b1846a298f6c9b665795a93517e4aebe077b"
        "8b49fd1da986"
    )

    def test_audio_ogg_live_ffprobe_only(self) -> None:
        ffprobe = shutil.which("ffprobe")
        if not ffprobe:
            self.skipTest("ffprobe unavailable")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch("shutil.which", {"ffprobe": ffprobe}.get):
                for name, signature in (("v.ogg", b"\x01vorbis"), ("o.ogg", b"OpusHead")):
                    with self.subTest(name=name):
                        op = root / name
                        op.write_bytes(b"OggS" + bytes(24) + signature + bytes(64))
                        res_o = check_audio(op)
                        self.assertEqual(res_o["status"], "FAIL", res_o)
                        self.assertFalse(res_o["metrics"]["ogg_container_verified"])
                        self.assertEqual(res_o["metrics"]["probe_status"], "FAIL")
                        self.assertIn("ffprobe", " ".join(res_o["issues"]))
                ogg = root / "tone.ogg"
                ogg.write_bytes(self._SAMPLE_OPUS_OGG)
                probed = check_audio(ogg)
                self.assertEqual(probed["status"], "NOT_ASSESSED", probed)
                self.assertEqual(probed["metrics"]["probe_status"], "PASS")
                self.assertEqual(probed["metrics"]["decode_status"], "NOT_ASSESSED")
                self.assertEqual(probed["metrics"]["sample_rate_hz"], 48000)
                self.assertEqual(probed["metrics"]["duration_ms"], 10)

    def test_audio_ogg_live_ffmpeg_decoder_only(self) -> None:
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            self.skipTest("ffmpeg unavailable")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch("shutil.which", {"ffmpeg": ffmpeg}.get):
                for name, signature in (("v.ogg", b"\x01vorbis"), ("o.ogg", b"OpusHead")):
                    with self.subTest(name=name):
                        op = root / name
                        op.write_bytes(b"OggS" + bytes(24) + signature + bytes(64))
                        res_o = check_audio(op)
                        self.assertEqual(res_o["status"], "FAIL", res_o)
                        self.assertFalse(res_o["metrics"]["ogg_container_verified"])
                        self.assertEqual(res_o["metrics"]["decode_status"], "FAIL")
                        self.assertIn("ffmpeg", " ".join(res_o["issues"]))
                ogg = root / "tone.ogg"
                ogg.write_bytes(self._SAMPLE_OPUS_OGG)
                decoded = check_audio(ogg)
                self.assertEqual(decoded["status"], "PASS", decoded)
                self.assertEqual(decoded["metrics"]["probe_status"], "NOT_ASSESSED")
                self.assertEqual(decoded["metrics"]["decode_status"], "PASS")
                self.assertEqual(decoded["metrics"].get("duration_ms"), 10)

    def test_audio_ogg_live_ffmpeg_and_ffprobe_installed(self) -> None:
        ffmpeg, ffprobe = shutil.which("ffmpeg"), shutil.which("ffprobe")
        if not (ffmpeg and ffprobe):
            self.skipTest("ffmpeg and ffprobe both required")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, signature in (("v.ogg", b"\x01vorbis"), ("o.ogg", b"OpusHead")):
                with self.subTest(name=name):
                    op = root / name
                    op.write_bytes(b"OggS" + bytes(24) + signature + bytes(64))
                    res_o = check_audio(op)
                    self.assertEqual(res_o["status"], "FAIL", res_o)
                    self.assertFalse(res_o["metrics"]["ogg_container_verified"])
                    self.assertEqual(res_o["metrics"]["probe_status"], "FAIL")
                    self.assertIn("ffprobe", " ".join(res_o["issues"]))
            ogg = root / "tone.ogg"
            ogg.write_bytes(self._SAMPLE_OPUS_OGG)
            decoded = check_audio(ogg)
            self.assertEqual(decoded["status"], "PASS", decoded)
            self.assertTrue(decoded["metrics"]["ogg_container_verified"])
            self.assertEqual(decoded["metrics"].get("decode_status"), "PASS")
            self.assertEqual(decoded["metrics"]["probe_status"], "PASS")
            self.assertEqual(decoded["metrics"]["sample_rate_hz"], 48000)
            self.assertEqual(decoded["metrics"].get("duration_ms"), 10)
    def test_shaders_fonts_workshop_bpy_script_tool_missing_and_fast_full_hash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # 1) Shaders (.gdshader, .usf, .ush, .wgsl)
            gd_res = check_shader_text("shaders/rim.gdshader", "shader_type spatial;\nuniform vec4 rim_color;\nvoid fragment() { float f = pow(1.0 - dot(NORMAL, VIEW), 3.0); }\n")
            self.assertEqual(gd_res["status"], "FAIL")
            self.assertTrue(any("source_color" in w for w in gd_res["warnings"]))
            self.assertTrue(any("unguarded pow" in e for e in gd_res["errors"]))

            usf_res = check_shader_text("Shaders/Rim.usf", "float fresnel(float3 N, float3 V) { return pow(1.0 - dot(N, V), 3.0); }\n")
            self.assertEqual(usf_res["status"], "FAIL")
            ush_ok = check_shader_text("Shaders/Common.ush", "float safe_fresnel(float3 N, float3 V) { return pow(saturate(1.0 - dot(N, V)), 3.0); }\n")
            self.assertEqual(ush_ok["status"], "PASS")
            wgsl_bad = check_shader_text("shaders/rim.wgsl", "fn rim(n: vec3<f32>, v: vec3<f32>) -> f32 { return pow(1.0 - dot(n, v), 3.0); }\n")
            self.assertEqual(wgsl_bad["status"], "FAIL")

            # 2) Font magic headers + context-scoped scanner (incl. LegacyRuntime.ttf & Comic Sans)
            (root / "assets" / "fonts").mkdir(parents=True)
            (root / "assets" / "fonts" / "good.ttf").write_bytes(b"\x00\x01\x00\x00" + b"\x00" * 32)
            (root / "assets" / "fonts" / "good.otf").write_bytes(b"OTTO" + b"\x00" * 32)
            (root / "assets" / "fonts" / "good.woff2").write_bytes(b"wOF2" + b"\x00" * 32)
            self.assertEqual(check_font(root / "assets" / "fonts")["status"], "PASS")
            lr_hits = scan_banned_fonts_in_text(
                "Assets/UI/Hud.cs", 'var f = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");\n'
            )
            self.assertEqual(len(lr_hits), 1, lr_hits)
            self.assertIn("LegacyRuntime.ttf", lr_hits[0])
            cs_hits = scan_banned_fonts_in_text("ui/hud.css", 'body { font-family: "Comic Sans", cursive; }\n')
            self.assertEqual(len(cs_hits), 1, cs_hits)
            self.assertIn("Comic Sans", cs_hits[0])
            cs_ms_hits = scan_banned_fonts_in_text("ui/hud.css", 'body { font-family: "Comic Sans MS"; }\n')
            self.assertEqual(len(cs_ms_hits), 1, cs_ms_hits)
            self.assertEqual(
                scan_banned_fonts_in_text("src/Interaction.cs", "public class Interaction { bool comic_sans_flag = false; }\n"),
                [],
            )
            bad_ui = root / "bad_font.cs"
            bad_ui.write_text('Font f = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");\n', encoding="utf-8")
            self.assertEqual(check_font(bad_ui)["status"], "FAIL")

            # 3) Workshop Tier-A: synth-sfx passes check_audio & run_check_assets; svg-icon; contact-sheet
            (root / "project.yaml").write_text("schema_version: 3\n", encoding="utf-8")
            sfx_res = synth_sfx("ui_hover", root / "assets" / "audio" / "sfx_ui_hover_01.wav", variations=3, root=root)
            self.assertEqual(sfx_res["status"], "PASS", sfx_res)
            self.assertEqual(len(sfx_res["files"]), 3)
            for idx in (1, 2, 3):
                self.assertTrue((root / "assets" / "audio" / f"sfx_ui_hover_0{idx}.wav").is_file())
            rc_ast, out_ast = run_check_assets(root=root)
            self.assertEqual(rc_ast, 0, out_ast)
            self.assertNotIn("sfx_ui_hover", out_ast)
            self.assertEqual(len(SFX_PRESETS), 14)

            svg_res = generate_svg_icon("shield", root / "assets" / "ui" / "icon_shield.svg", root=root)
            self.assertEqual(svg_res["status"], "PASS")
            self.assertIn("<svg ", (root / "assets" / "ui" / "icon_shield.svg").read_text(encoding="utf-8"))

            f1 = root / "f1.png"
            f2 = root / "f2.png"
            f1.write_bytes(encode_png_rgba(16, 16, _make_rgba_canvas(16, 16, (200, 60, 60, 255))))
            f2.write_bytes(encode_png_rgba(16, 16, _make_rgba_canvas(16, 16, (60, 200, 80, 255))))
            cs_res = build_contact_sheet([f1, f2], root / "production" / "qa" / "evidence" / "hero_contact.png", cols=2, root=root)
            self.assertEqual(cs_res["status"], "PASS")
            self.assertTrue((root / "production" / "qa" / "evidence" / "hero_contact.png").is_file())

            # 4) clean-3d embedded bpy worker assertions + honest TOOL_MISSING
            bpy_script = build_clean_3d_bpy_script(root / "in.glb", root / "out.glb", root / "tt.png")
            self.assertIn("delimit = {'UV', 'MATERIAL', 'SEAM'}", bpy_script)
            self.assertIn("bpy.app.version >= (4, 1, 0)", bpy_script)
            self.assertEqual(clean_sprite(f1, root / "o.png", root=root, force_missing=True)["status"], "TOOL_MISSING")
            self.assertEqual(master_audio(root / "assets" / "audio" / "sfx_ui_hover_01.wav", root / "o.ogg", root=root, force_missing=True)["status"], "TOOL_MISSING")
            self.assertEqual(clean_3d(root / "in.glb", root=root, force_missing=True)["status"], "TOOL_MISSING")

            # 5) > 4 MB synthetic binary hashes fast via full-content media_hash
            big_dir = root / "assets" / "models"
            big_dir.mkdir(parents=True, exist_ok=True)
            (big_dir / "hero_big.glb").write_bytes(b"\x01" * (5 * 1024 * 1024))
            t0 = time.perf_counter()
            h1 = compute_media_hash(root)
            dt_ms = (time.perf_counter() - t0) * 1000.0
            self.assertEqual(len(h1), 64)
            self.assertLess(dt_ms, 50.0)

    def test_media_file_digest_matches_full_sha256_at_all_sizes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "clip.wav"
            for size in (0, 128, 4 * 1024 * 1024, 4 * 1024 * 1024 + 1, 4_800_044):
                with self.subTest(size=size):
                    data = (bytes(range(256)) * ((size + 255) // 256))[:size]
                    path.write_bytes(data)
                    expected = (size, hashlib.sha256(data).hexdigest())
                    self.assertEqual(fast_file_digest(path), expected)
                    self.assertEqual(fast_file_digest(path), expected)

    def test_media_file_digest_uses_bounded_reads_for_small_and_large_files(self) -> None:
        class BoundedReader(io.BytesIO):
            def read(self, size=-1):
                if not 0 < size <= 1024 * 1024:
                    raise AssertionError(f"Unbounded media digest read: {size}")
                return super().read(size)

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "clip.wav"
            for size in (128, 4_800_044):
                with self.subTest(size=size):
                    data = b"x" * size
                    path.write_bytes(data)
                    with mock.patch.object(Path, "open", return_value=BoundedReader(data)):
                        self.assertEqual(fast_file_digest(path), (size, hashlib.sha256(data).hexdigest()))

    def test_audio_story_receipt_rejects_middle_edits_to_small_and_large_wavs(self) -> None:
        for pairs in (1200, 1200000):
            with self.subTest(pairs=pairs), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "project.yaml").write_text(
                    "schema_version: 3\nproject:\n  stage: Production\nmodes:\n  rigor: standard\n"
                    "creative:\n  strict_visual_gate: true\n", encoding="utf-8",
                )
                story_id = "production/stories/story-score-audio.md"
                story = root / story_id
                story.parent.mkdir(parents=True)
                header = "Status: In Progress\nType: Audio\nHandoff Class: Technical\n## Test Evidence\n"
                story.write_text(header, encoding="utf-8")
                audio = root / "production/qa/evidence/score-audio/score.wav"
                audio.parent.mkdir(parents=True)
                with wave.open(str(audio), "wb") as wav:
                    wav.setparams((1, 2, 48000, 0, "NONE", "NONE"))
                    wav.writeframes(struct.pack("<hh", 4096, -4096) * pairs)
                original_stat = audio.stat()
                self.assertEqual(original_stat.st_size, 44 + pairs * 4)
                receipt = verify_project(root, fast=True)
                self.assertEqual(receipt["verdict"], "PASS", receipt)
                media = check_media_all(root)
                self.assertEqual(media["verdict"], "PASS", media)
                record = review_record(story_id, receipt, media, gate="AU-SOUND-BIBLE")
                body = header + "Story Review: " + json.dumps(record) + "\nAccepted By Game Maker: Yes\n"
                payload = json.dumps({"tool_name": "Edit", "tool_input": {
                    "file_path": story_id, "old_string": "In Progress", "new_string": "Complete",
                }})
                for state, sample in (("reviewed", 4096), ("changed", 32767), ("restored", 4096)):
                    with self.subTest(state=state):
                        with audio.open("r+b") as stream:
                            stream.seek(44 + pairs)
                            stream.write(struct.pack("<h", sample))
                        os.utime(audio, ns=(original_stat.st_atime_ns, original_stat.st_mtime_ns))
                        self.assertEqual(audio.stat().st_size, original_stat.st_size)
                        self.assertEqual(audio.stat().st_mtime_ns, original_stat.st_mtime_ns)
                        for event in ("PreToolUse", "PostToolUse"):
                            with self.subTest(event=event):
                                story.write_text(body if event == "PreToolUse" else body.replace("In Progress", "Complete"), encoding="utf-8")
                                code, out, err = run_hook_cli("claude", event, payload, root=root)
                                self.assertEqual(code, 2 if state == "changed" else 0, out + err)
                                if state == "changed":
                                    self.assertIn("media_hash is stale", out + err)

    def test_red_team_4branch_dual_receipt_story_gate_and_expanded_hook_exts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text(
                "schema_version: 3\nproject:\n  stage: Production\nengine:\n  name: Web\nmodes:\n  rigor: full\n",
                encoding="utf-8",
            )
            (root / "src").mkdir()
            (root / "src" / "game.ts").write_text("export const ok = 1;\n", encoding="utf-8")
            (root / "production" / "stories").mkdir(parents=True)
            (root / "production" / "qa" / "evidence" / "hero-slash").mkdir(parents=True)

            # Active story unlocks rigor=full edits
            story = root / "production" / "stories" / "story-hero-slash.md"
            story.write_text(
                "- **Status**: `In Progress`\n- **Type**: `UI`\n- **Handoff Class**: `Player-facing`\n",
                encoding="utf-8",
            )

            # 1) Expanded _VALIDATED_EDIT_EXTS catches Web .ts BoxGeometry + .css font-family: Inter & Unreal .cpp/.usf
            ts_bad = json.dumps({"tool_name": "write_file", "tool_input": {"Path": "src/box.ts", "Content": "const g = new THREE.BoxGeometry(1,1,1);\n"}})
            _, out_ts, _ = run_hook_cli("antigravity", "PreToolUse", ts_bad, root=root)
            self.assertEqual(json.loads(out_ts)["decision"], "deny")

            css_bad = json.dumps({"tool_name": "write_file", "tool_input": {"Path": "src/ui.css", "Content": "body { font-family: Inter, sans-serif; }\n"}})
            _, out_css, _ = run_hook_cli("antigravity", "PreToolUse", css_bad, root=root)
            self.assertEqual(json.loads(out_css)["decision"], "deny")

            cpp_bad = json.dumps({"tool_name": "write_file", "tool_input": {"Path": "src/Hero.cpp", "Content": 'auto m = TEXT("/Engine/BasicShapes/Cube");\n'}})
            _, out_cpp, _ = run_hook_cli("antigravity", "PreToolUse", cpp_bad, root=root)
            self.assertEqual(json.loads(out_cpp)["decision"], "deny")

            usf_bad = json.dumps({"tool_name": "write_file", "tool_input": {"Path": "src/Rim.usf", "Content": "float f(float3 N, float3 V){ return pow(1.0 - dot(N,V), 3.0); }\n"}})
            _, out_usf, _ = run_hook_cli("antigravity", "PreToolUse", usf_bad, root=root)
            self.assertEqual(json.loads(out_usf)["decision"], "deny")

            # Clean .cs InteractionController -> ALLOW (no substring false positive on "Inter")
            cs_ok = json.dumps({"tool_name": "write_file", "tool_input": {"Path": "src/InteractionController.cs", "Content": "public class InteractionController {}\n"}})
            _, out_cs, _ = run_hook_cli("antigravity", "PreToolUse", cs_ok, root=root)
            self.assertEqual(json.loads(out_cs)["decision"], "allow")

            # 2) WAIVED_VISUAL CANNOT waive missing receipt.json!
            waive_no_rec = json.dumps({
                "tool_name": "edit_file",
                "tool_input": {
                    "Path": "production/stories/story-hero-slash.md",
                    "Target": "- **Status**: `In Progress`",
                    "Replacement": "- **Status**: `Complete`\n## Completion Notes\nWAIVED_VISUAL: headless CI without GPU",
                },
            })
            _, out_wnr, _ = run_hook_cli("antigravity", "PreToolUse", waive_no_rec, root=root)
            self.assertEqual(json.loads(out_wnr)["decision"], "deny")

            # Generate FULL PASS receipt.json (via commands.test)
            py_exe = sys.executable.replace("\\", "/")
            (root / "project.yaml").write_text(
                f"schema_version: 3\nproject:\n  stage: Production\nengine:\n  name: Web\nmodes:\n  rigor: full\ncommands:\n  test: \"\\\"{py_exe}\\\" -c \\\"print('ok')\\\"\"\n",
                encoding="utf-8",
            )
            synth_sfx("ui_hover", "assets/audio/hover.wav", root=root)
            receipt = verify_project(root=root, write_receipt=True)

            def close_with_review(path, media, *, gate="VC-VISUAL-QA", play=False):
                record = review_record(path.relative_to(root).as_posix(), receipt, media, gate=gate, play=play)
                return ("- **Status**: `Complete`\n## Test Evidence\nStory Review: " + json.dumps(record)
                        + "\n## Completion Notes\nAccepted By Game Maker: Yes\n")

            # 3) Same-edit downgrade Type: UI -> Logic MUST still be BLOCKED!
            downgrade = json.dumps({
                "tool_name": "edit_file",
                "tool_input": {
                    "Path": "production/stories/story-hero-slash.md",
                    "Target": "- **Status**: `In Progress`\n- **Type**: `UI`\n- **Handoff Class**: `Player-facing`",
                    "Replacement": "- **Status**: `Complete`\n- **Type**: `Logic`\n- **Handoff Class**: `Technical`",
                },
            })
            _, out_dg, _ = run_hook_cli("antigravity", "PreToolUse", downgrade, root=root)
            self.assertEqual(json.loads(out_dg)["decision"], "deny")

            # 4) Contact sheet ONLY (no viewport_pngs >= 320x180) -> BLOCKED for UI/Player-facing
            cs_buf = _make_rgba_canvas(128, 128, (26, 29, 38, 255))
            _fill_rect(cs_buf, 128, 16, 16, 112, 112, (180, 120, 60, 255))
            (root / "production" / "qa" / "evidence" / "hero-slash" / "icon_contact.png").write_bytes(
                encode_png_rgba(128, 128, cs_buf)
            )
            mrec = check_media_all(root=root, write_receipt=True)
            close_contact_only = json.dumps({
                "tool_name": "edit_file",
                "tool_input": {
                    "Path": "production/stories/story-hero-slash.md",
                    "Target": "- **Status**: `In Progress`",
                    "Replacement": close_with_review(story, mrec, play=True),
                },
            })
            _, out_co, _ = run_hook_cli("antigravity", "PreToolUse", close_contact_only, root=root)
            self.assertEqual(json.loads(out_co)["decision"], "deny")

            # 5) Real >= 320x180 viewport PNG passing value squint -> ALLOW with hash-anchored VC-VISUAL-QA, BLOCKED without hash or with simultaneous evidence edit!
            vp_buf = _make_rgba_canvas(320, 180, (24, 28, 44, 255))
            _fill_rect(vp_buf, 320, 16, 20, 112, 160, (220, 200, 165, 255))
            _fill_rect(vp_buf, 320, 130, 50, 290, 130, (60, 72, 102, 255))
            (root / "production" / "qa" / "evidence" / "hero-slash" / "hud_capture.png").write_bytes(encode_png_rgba(320, 180, vp_buf))
            mrec2 = check_media_all(root=root, write_receipt=True)
            self.assertEqual(mrec2["verdict"], "PASS")
            self.assertTrue(mrec2["viewport_pngs"])
            approved = close_with_review(story, mrec2, play=True)

            # Missing media_hash -> BLOCKED
            close_no_hash = json.dumps({
                "tool_name": "edit_file",
                "tool_input": {
                    "Path": "production/stories/story-hero-slash.md",
                    "Target": "- **Status**: `In Progress`",
                    "Replacement": approved.replace(mrec2["media_hash"], ""),
                },
            })
            _, out_nh, _ = run_hook_cli("antigravity", "PreToolUse", close_no_hash, root=root)
            self.assertEqual(json.loads(out_nh)["decision"], "deny")

            # Concurrent apply_edits modifying evidence PNG in same batch -> BLOCKED
            same_batch_ev = json.dumps({
                "tool_name": "mcp_agy-fast_fast_apply_edits",
                "tool_input": {
                    "edits": [
                        {"path": "production/qa/evidence/hero-slash/shot.png", "create": "fake"},
                        {"path": "production/stories/story-hero-slash.md", "hunks": [{"target": "- **Status**: `In Progress`", "replacement": approved}]},
                    ]
                },
            })
            _, out_sb, _ = run_hook_cli("antigravity", "PreToolUse", same_batch_ev, root=root)
            self.assertEqual(json.loads(out_sb)["decision"], "deny")

            # Valid viewport_pngs + VC-VISUAL-QA + media_hash + game-maker play -> ALLOW!
            close_ok = json.dumps({
                "tool_name": "edit_file",
                "tool_input": {
                    "Path": "production/stories/story-hero-slash.md",
                    "Target": "- **Status**: `In Progress`",
                    "Replacement": approved,
                },
            })
            _, out_ok, _ = run_hook_cli("antigravity", "PreToolUse", close_ok, root=root)
            self.assertEqual(json.loads(out_ok)["decision"], "allow", out_ok)

            # 6) Branch 2 (Type: Asset + Technical) with turntable in evidence_pngs -> ALLOW!
            tt_buf = _make_rgba_canvas(128, 128, (24, 28, 36, 255))
            for qx, qy in ((16, 16), (80, 16), (16, 80), (80, 80)):
                _fill_rect(tt_buf, 128, qx, qy, qx + 32, qy + 32, (200, 150, 90, 255))
            (root / "production" / "qa" / "evidence" / "prop-crate").mkdir(parents=True)
            (root / "production" / "qa" / "evidence" / "prop-crate" / "hero_turntable.png").write_bytes(encode_png_rgba(128, 128, tt_buf))
            mrec3 = check_media_all(root=root, write_receipt=True)
            asset_story = root / "production" / "stories" / "story-prop-crate.md"
            asset_story.write_text("- **Status**: `In Progress`\n- **Type**: `Asset`\n- **Handoff Class**: `Technical`\n", encoding="utf-8")
            close_asset = json.dumps({
                "tool_name": "edit_file",
                "tool_input": {
                    "Path": "production/stories/story-prop-crate.md",
                    "Target": "- **Status**: `In Progress`",
                    "Replacement": close_with_review(asset_story, mrec3),
                },
            })
            _, out_as, _ = run_hook_cli("antigravity", "PreToolUse", close_asset, root=root)
            self.assertEqual(json.loads(out_as)["decision"], "allow", out_as)

            # 7) Branch 3 (Type: Audio + Technical) with AU-SOUND-BIBLE + media_hash -> ALLOW (no PNG required)!
            audio_story = root / "production" / "stories" / "story-sfx-pack.md"
            audio_story.write_text("- **Status**: `In Progress`\n- **Type**: `Audio`\n- **Handoff Class**: `Technical`\n", encoding="utf-8")
            close_audio = json.dumps({
                "tool_name": "edit_file",
                "tool_input": {
                    "Path": "production/stories/story-sfx-pack.md",
                    "Target": "- **Status**: `In Progress`",
                    "Replacement": close_with_review(audio_story, mrec3, gate="AU-SOUND-BIBLE"),
                },
            })
            _, out_au, _ = run_hook_cli("antigravity", "PreToolUse", close_audio, root=root)
            self.assertEqual(json.loads(out_au)["decision"], "allow", out_au)

            # 8) Non-waivable FAIL media-receipt.json blocks even with WAIVED_VISUAL!
            (root / ".ags" / "state" / "media-receipt.json").write_text(
                json.dumps({"schema_version": 1, "scope": "project", "media_hash": mrec3["media_hash"], "verdict": "FAIL"}),
                encoding="utf-8",
            )
            waive_on_fail = json.dumps({
                "tool_name": "edit_file",
                "tool_input": {
                    "Path": "production/stories/story-hero-slash.md",
                    "Target": "- **Status**: `In Progress`",
                    "Replacement": close_with_review(story, mrec3, play=True) + "WAIVED_VISUAL: headless CI runner\n",
                },
            })
            _, out_wf, _ = run_hook_cli("antigravity", "PreToolUse", waive_on_fail, root=root)
            self.assertEqual(json.loads(out_wf)["decision"], "deny")

            # 9) MCP ags_media_check(kind="sprite", write_receipt=True) does NOT overwrite media-receipt.json
            before_mr = (root / ".ags" / "state" / "media-receipt.json").read_text(encoding="utf-8")
            handle_mcp_request(
                {
                    "jsonrpc": "2.0", "id": 99, "method": "tools/call",
                    "params": {"name": "ags_media_check", "arguments": {"kind": "sprite", "target": "production/qa/evidence/hero-slash/icon_contact.png", "write_receipt": True}},
                },
                default_root=root,
            )
            self.assertEqual((root / ".ags" / "state" / "media-receipt.json").read_text(encoding="utf-8"), before_mr)

    def test_wave1_hard_line_and_bundle_size_budgets(self) -> None:
        self.assertLessEqual(len((ROOT / "ags" / "media.py").read_text(encoding="utf-8").splitlines()), 650)
        self.assertLessEqual(len((ROOT / "ags" / "media_workshop.py").read_text(encoding="utf-8").splitlines()), 450)
        with tempfile.TemporaryDirectory() as tmp:
            cli = Path(tmp) / "cli.py"
            bundle_standalone_cli(cli)
            self.assertLess(cli.stat().st_size, 240 * 1024)

    def test_all_14_synth_sfx_presets_and_cli_media_subcommands(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text("schema_version: 2\nengine:\n  name: Godot\n", encoding="utf-8")
            seen_bytes: set[bytes] = set()
            for preset in SFX_PRESETS:
                out_wav = root / "assets" / "audio" / f"sfx_core_{preset}_01.wav"
                res = synth_sfx(preset, out_wav, variations=1, seed=42, root=root)
                self.assertEqual(res["status"], "PASS", f"{preset}: {res}")
                m = res["files"][0]["metrics"]
                self.assertEqual(m["sample_rate_hz"], 48000)
                self.assertLess(m["peak_dbfs"], -0.3)
                self.assertLess(m["leading_silence_ms"], 10.0)
                seen_bytes.add(out_wav.read_bytes())
            self.assertEqual(len(seen_bytes), 14, "All 14 SFX presets must emit distinct waveforms")

            cli_path = ROOT / "ags_cli.py"
            for argv in (
                ["media", "tools", "--json"],
                ["media", "check", "all", "--root", str(root), "--json"],
                ["media", "process", "svg-icon", "--kind", "badge", "--out", str(root / "assets" / "ui" / "b.svg"), "--root", str(root), "--json"],
                ["check", "creativity", str(root)],
                ["check", "migrate-v3", "--dry-run", str(root)],
            ):
                p = subprocess.run([sys.executable, "-B", str(cli_path), *argv], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=30)
                self.assertEqual(p.returncode, 0, f"{argv} failed:\n{p.stdout}\n{p.stderr}")
            self.assertTrue((root / ".ags" / "state" / "media-receipt.json").is_file())

    def test_png_stdlib_filters_adam7_warning_and_24bit_pcm_wav(self) -> None:
        # 1) PNG with Paeth/Sub/Up/Average filter scanlines & Adam7 interlace warning
        def ck(t: bytes, d: bytes) -> bytes:
            return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
        raw_rows = bytearray()
        for ftype in (0, 1, 2, 3, 4):
            raw_rows.append(ftype)
            raw_rows.extend(bytes([10, 20, 30, 255] * 4))
        ihdr = struct.pack(">IIBBBBB", 4, 5, 8, 6, 0, 0, 0)
        png_filt = b"\x89PNG\r\n\x1a\n" + ck(b"IHDR", ihdr) + ck(b"IDAT", zlib.compress(bytes(raw_rows))) + ck(b"IEND", b"")
        w, h, rgba, warns = decode_png_stdlib(png_filt)
        self.assertEqual((w, h, len(rgba), warns), (4, 5, 80, []))

        ihdr_a7 = struct.pack(">IIBBBBB", 4, 4, 8, 6, 0, 0, 1)
        png_a7 = b"\x89PNG\r\n\x1a\n" + ck(b"IHDR", ihdr_a7) + ck(b"IDAT", zlib.compress(b"\x00" * 16)) + ck(b"IEND", b"")
        _, _, _, a7_warns = decode_png_stdlib(png_a7)
        self.assertTrue(any("Adam7" in w for w in a7_warns))

        # 2) 24-bit PCM WAV decoded cleanly via chunked byte-shift array path
        with tempfile.TemporaryDirectory() as tmp:
            wav24 = Path(tmp) / "sfx_24bit.wav"
            sr = 48000
            n = sr // 4
            amp = int((10 ** (-12.0 / 20.0)) * 8388607)
            pcm24 = bytearray()
            for i in range(n):
                s = int(amp * math.sin(2.0 * math.pi * 440.0 * i / sr))
                pcm24.extend(struct.pack("<i", s)[:3])
            hdr = struct.pack("<4sI4s4sIHHIIHH4sI", b"RIFF", 36 + len(pcm24), b"WAVE", b"fmt ", 16, 1, 1, sr, sr * 3, 3, 24, b"data", len(pcm24))
            wav24.write_bytes(hdr + bytes(pcm24))
            res24 = check_audio(wav24)
            self.assertEqual(res24["status"], "PASS", res24)
            self.assertEqual(res24["metrics"]["bits"], 24)

    def test_red_team_audit_regressions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # 1) Sprite mass collapse (same height, 83% mass drop) -> FAIL + 4-segment _SPRITE_NAME_RE
            buf = _make_rgba_canvas(64, 32)
            _fill_rect(buf, 64, 4, 4, 28, 28, (180, 60, 60, 255))
            _fill_rect(buf, 64, 46, 4, 50, 28, (180, 60, 60, 255))
            sp = root / "chr_hero_sheet_01.png"
            sp.write_bytes(encode_png_rgba(64, 32, buf))
            res_m = check_sprite(sp, cols=2, rows=1)
            self.assertEqual(res_m["status"], "FAIL", res_m)
            for nm in ("chr_hero_sheet_01", "vfx_hit_anim_01", "chr_walk_strip_02"):
                self.assertTrue(_SPRITE_NAME_RE.search(nm), nm)

            # 2) 128x128 asset sheet under production/qa/evidence/ routes to sprite + evidence_pngs (NOT viewport_pngs)
            (root / "project.yaml").write_text("schema_version: 3\n", encoding="utf-8")
            ev_asset = root / "production" / "qa" / "evidence" / "prop-crate"
            ev_asset.mkdir(parents=True)
            abuf = _make_rgba_canvas(128, 128)
            _fill_rect(abuf, 128, 24, 24, 104, 104, (180, 120, 60, 255))
            (ev_asset / "crate_sheet.png").write_bytes(encode_png_rgba(128, 128, abuf))
            mrec = check_media_all(root=root, write_receipt=False)
            self.assertEqual(mrec["verdict"], "PASS", mrec)
            self.assertIn("production/qa/evidence/prop-crate/crate_sheet.png", mrec["evidence_pngs"])
            self.assertEqual(mrec["viewport_pngs"], [])

            # 3) Shader loop tracker (same-line loop, Allman empty loop, multi-pass PSO note)
            sh_same = "shader_type canvas_item;\nvoid fragment() {\n    for (int i=0; i<4; i++) { COLOR += texture(TEXTURE, UV); }\n    vec4 ok = texture(TEXTURE, UV);\n}"
            r_same = check_shader_text("a.gdshader", sh_same)
            self.assertEqual(len(r_same["warnings"]), 1, r_same)
            self.assertIn(":3:", r_same["warnings"][0])
            sh_allman = "shader_type canvas_item;\nvoid fragment() {\n    for (int i=0; i<4; i++)\n    {\n        float x = float(i);\n    }\n    vec4 ok = texture(TEXTURE, UV);\n}"
            self.assertEqual(check_shader_text("b.gdshader", sh_allman)["status"], "PASS")
            sh_mp = "Shader \"Test\" { SubShader { Pass { } Pass { } } }"
            self.assertTrue(any("PSO warmup" in w for w in check_shader_text("c.shader", sh_mp)["warnings"]))

            # 4) Stereo WAV loop seam compares matching channels (L0 vs Ln, R0 vs Rn)
            sr = 48000
            n_fr = sr // 4
            stereo = array.array("h")
            for i in range(n_fr):
                # Left channel wraps smoothly at 0.4, Right channel wraps smoothly at -0.4 (opposite signs across channels!)
                stereo.append(int(0.4 * 32767 * math.cos(2.0 * math.pi * 4.0 * i / n_fr)))
                stereo.append(int(-0.4 * 32767 * math.cos(2.0 * math.pi * 4.0 * i / n_fr)))
            sraw = stereo.tobytes()
            shdr = struct.pack("<4sI4s4sIHHIIHH4sI", b"RIFF", 36 + len(sraw), b"WAVE", b"fmt ", 16, 1, 2, sr, sr * 4, 4, 16, b"data", len(sraw))
            swav = root / "bgm_stereo_loop.wav"
            swav.write_bytes(shdr + sraw)
            res_st = check_audio(swav, loop=True)
            self.assertEqual(res_st["status"], "PASS", res_st)
            self.assertLess(res_st["metrics"]["loop_seam_delta"], 0.05)

            # 5) Non-GLB .gltf external .bin 4K texture & LINES primitive mode=1 (0 tris)
            fake_4k = b"\x89PNG\r\n\x1a\n" + struct.pack(">I4sIIBBBBB", 13, b"IHDR", 4096, 4096, 8, 6, 0, 0, 0) + b"\x00" * 16
            (root / "mesh.bin").write_bytes(fake_4k)
            gltf_ext = {
                "asset": {"version": "2.0"},
                "buffers": [{"uri": "mesh.bin", "byteLength": len(fake_4k)}],
                "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": len(fake_4k)}],
                "images": [{"bufferView": 0, "mimeType": "image/png"}],
                "scenes": [{"nodes": [0]}],
                "nodes": [{"mesh": 0}],
                "meshes": [{"primitives": [{"mode": 1, "attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}}]}],
                "accessors": [{"count": 200, "min": [0, 0, 0], "max": [1, 1, 1]}, {"count": 200}, {"count": 200}],
            }
            p_gltf = root / "prop_ext.gltf"
            p_gltf.write_text(json.dumps(gltf_ext), encoding="utf-8")
            res_g = check_gltf(p_gltf, category="prop")
            self.assertEqual(res_g["metrics"]["triangles"], 0)
            self.assertEqual(res_g["metrics"]["max_texture_px"], 4096)
            self.assertEqual(res_g["status"], "FAIL")

            # 6) Transparent turntable with dark silhouette + clean_sprite_rgba black outline preservation + bpy syntax
            tt_buf = _make_rgba_canvas(64, 64, (0, 0, 0, 0))
            for qx, qy in ((8, 8), (40, 8), (8, 40), (40, 40)):
                _fill_rect(tt_buf, 64, qx, qy, qx + 16, qy + 16, (5, 5, 5, 255))
            tt_p = root / "dark_turntable.png"
            tt_p.write_bytes(encode_png_rgba(64, 64, tt_buf))
            self.assertTrue(all(v >= 20.0 for v in turntable_quadrant_occupancy(tt_p)))

            s16 = _make_rgba_canvas(16, 16, (0, 0, 0, 0))
            for y in range(4, 12):
                for x in range(4, 12):
                    col = (5, 5, 5, 255) if (x in (4, 11) or y in (4, 11)) else (200, 40, 40, 255)
                    s16[(y * 16 + x) * 4 : (y * 16 + x) * 4 + 4] = bytes(col)
            ow, oh, cleaned = clean_sprite_rgba(16, 16, s16, gutter=2)
            self.assertEqual((ow, oh), (20, 20))
            self.assertEqual(sum(1 for i in range(0, len(cleaned), 4) if cleaned[i + 3] == 255 and cleaned[i] == 5), 28)

            bpy_code = build_clean_3d_bpy_script(root / "in.glb", root / "out.glb", root / "tt.png")
            compile(bpy_code, "<bpy>", "exec")
            for tok in (
                "TURNTABLE_PATH",
                "_lod1",
                "_lod2",
                "remove_doubles",
                "normals_make_consistent",
                "sc.render.engine = 'CYCLES'",
                "sc.cycles.device = 'CPU'",
                "sc.cycles.samples = 16",
            ):
                self.assertIn(tok, bpy_code)
            # Execute headless Cycles safeguard snippet against both Cycles-capable and Cycles-less mock scenes
            cyc_lines = [ln for ln in bpy_code.splitlines() if "CYCLES" in ln or "cycles" in ln or ln.startswith(("try:", "except Exception:"))]
            cyc_snippet = "\n".join(cyc_lines)
            class _MockRender:
                engine = "BLENDER_EEVEE"
            class _MockCycles:
                device = "GPU"
                samples = 128
            class _MockScene:
                render = _MockRender()
                cycles = _MockCycles()
            sc_ok = _MockScene()
            exec(cyc_snippet, {"sc": sc_ok})
            self.assertEqual((sc_ok.render.engine, sc_ok.cycles.device, sc_ok.cycles.samples), ("CYCLES", "CPU", 16))
            class _NoCyclesRender:
                @property
                def engine(self) -> str:
                    return "WORKBENCH"
                @engine.setter
                def engine(self, _val: str) -> None:
                    raise TypeError("enum CYCLES not found")
            class _NoCyclesScene:
                render = _NoCyclesRender()
            exec(cyc_snippet, {"sc": _NoCyclesScene()})

            # 7) 1/2/4-bit non-byte-aligned PNG decode
            def ck(t: bytes, d: bytes) -> bytes:
                return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
            for bd in (1, 2, 4):
                rb = (5 * bd + 7) // 8
                rs = bytearray()
                for _ in range(3):
                    rs.append(0)
                    rs.extend(bytes(rb))
                p_sub = b"\x89PNG\r\n\x1a\n" + ck(b"IHDR", struct.pack(">IIBBBBB", 5, 3, bd, 0, 0, 0, 0)) + ck(b"tRNS", struct.pack(">H", 0)) + ck(b"IDAT", zlib.compress(bytes(rs))) + ck(b"IEND", b"")
                dw, dh, drgba, _ = decode_png_stdlib(p_sub)
                self.assertEqual((dw, dh, drgba[3]), (5, 3, 0))

            # 8) Logic -> Audio upgrade while Player-facing enforces AU-SOUND-BIBLE alongside VC-VISUAL-QA
            (root / "project.yaml").write_text("schema_version: 3\nproject:\n  stage: Production\nmodes:\n  rigor: standard\ncreative:\n  strict_visual_gate: true\n", encoding="utf-8")
            synth_sfx("ui_hover", "assets/audio/hover.wav", root=root)
            receipt = verify_project(root=root, write_receipt=True)
            ev_vp = root / "production" / "qa" / "evidence" / "combat-sfx"
            ev_vp.mkdir(parents=True)
            vp_b = _make_rgba_canvas(320, 180, (24, 28, 44, 255))
            _fill_rect(vp_b, 320, 16, 20, 120, 160, (220, 200, 165, 255))
            (ev_vp / "hud_capture.png").write_bytes(encode_png_rgba(320, 180, vp_b))
            mrec_au = check_media_all(root=root, write_receipt=True)
            visual_only = review_record("production/stories/story-combat-sfx.md", receipt, mrec_au, play=True)
            st_au = root / "production" / "stories" / "story-combat-sfx.md"
            st_au.parent.mkdir(parents=True)
            st_au.write_text("- **Status**: `In Progress`\n- **Type**: `Logic`\n- **Handoff Class**: `Player-facing`\n", encoding="utf-8")
            up_no_au = json.dumps({
                "tool_name": "edit_file",
                "tool_input": {
                    "Path": "production/stories/story-combat-sfx.md",
                    "Target": "- **Status**: `In Progress`\n- **Type**: `Logic`",
                    "Replacement": f"- **Status**: `Complete`\n- **Type**: `Audio`\n## Test Evidence\nStory Review: {json.dumps(visual_only)}\n",
                },
            })
            _, out_no_au, _ = run_hook_cli("antigravity", "PreToolUse", up_no_au, root=root)
            self.assertEqual(json.loads(out_no_au)["decision"], "deny", out_no_au)
            self.assertIn("AU-SOUND-BIBLE", out_no_au)

    def test_11_media_codec_font_comment_root_resolution_and_clean_3d_regressions(self) -> None:
        # 1) 16-bit grayscale PNG bit-identical parity between Pillow fast-path and pure-stdlib fallback
        def ck(t: bytes, d: bytes) -> bytes:
            return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)

        ihdr16 = struct.pack(">IIBBBBB", 2, 2, 16, 0, 0, 0, 0)
        rows16 = b"".join(b"\x00" + struct.pack(">HH", 0x8000, 0x4000) for _ in range(2))
        gray16 = b"\x89PNG\r\n\x1a\n" + ck(b"IHDR", ihdr16) + ck(b"IDAT", zlib.compress(rows16)) + ck(b"IEND", b"")
        _, _, pil_rgba, _ = decode_png_rgba(gray16, force_stdlib=False)
        _, _, std_rgba, _ = decode_png_rgba(gray16, force_stdlib=True)
        self.assertEqual(pil_rgba, std_rgba)
        self.assertEqual(tuple(pil_rgba[:8]), (128, 128, 128, 255, 64, 64, 64, 255))

        # 2) Scoped banned-font scanner ignores comments while preserving CSS #id selectors & res:// paths
        self.assertEqual(scan_banned_fonts_in_text("ui.gd", "# Never use SystemFont Arial or LegacyRuntime.ttf"), [])
        self.assertEqual(scan_banned_fonts_in_text("ui.gd", 'font_names = ["Cinzel"] # replaces Arial'), [])
        self.assertEqual(scan_banned_fonts_in_text("ui.cs", "// Replace LegacyRuntime.ttf\n/* FontFile Arial */"), [])
        self.assertEqual(scan_banned_fonts_in_text("ui.css", '/* font-family: "Arial";\n font-family: "Roboto"; */'), [])
        self.assertEqual(scan_banned_fonts_in_text("ui.lua", 'font_names = "Cinzel" -- not Arial'), [])
        self.assertEqual(len(scan_banned_fonts_in_text("ui.css", '#title { font-family: "Arial"; }')), 1)
        self.assertEqual(len(scan_banned_fonts_in_text("ui.gd", 'var f = load("res://assets/fonts/Roboto-Regular.ttf")')), 1)
        self.assertEqual(
            len(scan_banned_fonts_in_text("ui.cs", 'var f = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf"); // ok')),
            1,
        )

        # 3) Explicit-root resolution in run_media_check & build_contact_sheet beats CWD shadowing
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as cwd_tmp:
            root = Path(tmp)
            cwd_dir = Path(cwd_tmp)
            (cwd_dir / "ui.css").write_text('body { font-family: "Cinzel"; }\n', encoding="utf-8")
            (root / "ui.css").write_text('body { font-family: "Arial"; }\n', encoding="utf-8")
            (cwd_dir / "tile.png").write_bytes(encode_png_rgba(4, 4, _make_rgba_canvas(4, 4, (10, 10, 10, 255))))
            (root / "tile.png").write_bytes(encode_png_rgba(8, 8, _make_rgba_canvas(8, 8, (200, 100, 50, 255))))
            old_cwd = Path.cwd()
            try:
                os.chdir(cwd_dir)
                f_res = run_media_check("font", "ui.css", root=root)
                cs_res = build_contact_sheet(["tile.png"], "sheet_contact.png", cols=1, pad=2, root=root)
            finally:
                os.chdir(old_cwd)
            self.assertEqual(f_res["status"], "FAIL")
            self.assertEqual(cs_res["status"], "PASS")
            self.assertEqual((cs_res["width"], cs_res["height"]), (12, 12))  # 8 + 2*2 from root, NOT 4 + 2*2 from cwd

            # 4) clean_3d honors assets_3d.env_chunk_max_tris, passes --python-exit-code 1, verifies output, and lights turntable
            (root / "design" / "art").mkdir(parents=True)
            (root / "design" / "art" / "style-bible.yaml").write_text(
                "style_bible_version: 1\nassets_3d:\n  env_chunk_max_tris: 12345\n", encoding="utf-8"
            )
            (root / "assets").mkdir()
            (root / "assets" / "env_room.fbx").write_bytes(b"FBX")
            captured: dict[str, object] = {}

            def _fake_blender_no_out(cmd, **_kw):
                captured["cmd"] = list(cmd)
                captured["script"] = Path(cmd[cmd.index("--python") + 1]).read_text(encoding="utf-8")
                return subprocess.CompletedProcess(cmd, 0, "", "")

            with (
                mock.patch(
                    "ags.media_workshop.detect_workshop_tools",
                    return_value={"available": {"blender": True}, "paths": {"blender": "blender"}, "install_hints": {}},
                ),
                mock.patch("ags.media_workshop.subprocess.run", side_effect=_fake_blender_no_out),
            ):
                res_missing_out = clean_3d("assets/env_room.fbx", category="env", root=root)
            self.assertEqual(res_missing_out["status"], "FAIL")
            self.assertIn("Expected output not created", res_missing_out["error"])
            cmd_list = captured["cmd"]
            assert isinstance(cmd_list, list)
            idx_ec = cmd_list.index("--python-exit-code")
            self.assertEqual(cmd_list[idx_ec + 1], "1")
            script_txt = str(captured["script"])
            self.assertIn("MAX_TRIS, PIVOT_RULE, MAKE_LODS = 12345,", script_txt)
            self.assertIn("sun.rotation_euler", script_txt)
            self.assertIn("bpy.data.worlds.new('AGS_W')", script_txt)
            self.assertIn("select_all(action='SELECT'); bpy.ops.uv.smart_project", script_txt)

    def test_clean_sprite_gutter_roundtrip_passes_check_sprite(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "project.yaml").write_text("schema_version: 3\n", encoding="utf-8")
            sb = root / "design" / "art" / "style-bible.yaml"
            sb.parent.mkdir(parents=True, exist_ok=True)
            sb.write_text(
                "style_bible_version: 1\n"
                "palette:\n"
                "  foreground: [\"#D9A05B\"]\n"
                "  max_delta_e: 28\n"
                "sprites_2d:\n"
                "  render_mode: \"hd_hand_painted\"\n"
                "  cell_px: [64, 64]\n",
                encoding="utf-8",
            )
            # 128x64 2-frame strip padded with gutter=2 -> 132x68 transparent border -> PASS with 2 frames
            strip = _make_rgba_canvas(128, 64, (0, 0, 0, 0))
            _fill_rect(strip, 128, 16, 12, 48, 58, (217, 160, 91, 255))
            _fill_rect(strip, 128, 80, 12, 112, 58, (217, 160, 91, 255))
            ow, oh, cleaned = clean_sprite_rgba(128, 64, strip, gutter=2)
            self.assertEqual((ow, oh), (132, 68))
            cleaned_p = root / "assets" / "sprites" / "spr_hero_walk_01.png"
            cleaned_p.parent.mkdir(parents=True, exist_ok=True)
            cleaned_p.write_bytes(encode_png_rgba(ow, oh, cleaned))
            res_ok = check_sprite(cleaned_p, root=root)
            self.assertEqual(res_ok["status"], "PASS", res_ok)
            self.assertEqual(res_ok["metrics"]["active_frames"], 2)
            self.assertEqual(res_ok["metrics"]["cols"], 2)

            # Malformed 68x68 sprite with OPAQUE outer border (not a transparent gutter) MUST still FAIL
            bad_buf = _make_rgba_canvas(68, 68, (217, 160, 91, 255))
            bad_p = root / "assets" / "sprites" / "spr_hero_bad_01.png"
            bad_p.write_bytes(encode_png_rgba(68, 68, bad_buf))
            res_bad = check_sprite(bad_p, root=root)
            self.assertEqual(res_bad["status"], "FAIL", res_bad)

    def test_asset_story_gate_allows_contact_sheet_below_128px_and_blocks_spoofs(self) -> None:
        from ags.hooks import evaluate_hook

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "project.yaml").write_text(
                "schema_version: 3\nengine:\n  name: Godot\nproject:\n  stage: Production\n"
                "modes:\n  rigor: full\ncommands:\n  test: \"python -c \\\"print(1)\\\"\"\n",
                encoding="utf-8",
            )
            ev_dir = root / "production" / "qa" / "evidence" / "story-002-hero"
            ev_dir.mkdir(parents=True, exist_ok=True)
            sp = root / "assets" / "sprites" / "spr_hero_idle_01.png"
            sp.parent.mkdir(parents=True, exist_ok=True)
            buf = _make_rgba_canvas(64, 64, (0, 0, 0, 0))
            _fill_rect(buf, 64, 16, 12, 48, 56, (217, 160, 91, 255))
            sp.write_bytes(encode_png_rgba(64, 64, buf))

            cs_path = ev_dir / "hero_contact.png"
            cs = build_contact_sheet([str(sp)], str(cs_path), root=root)
            self.assertEqual(cs["status"], "PASS")
            self.assertLess(cs["width"], 128)  # 72x72 real contact sheet for single 64x64 sprite

            receipt = verify_project(root)
            mres = check_media_all(root, write_receipt=True)
            st_rel = "production/epics/art/story-002-hero.md"
            st_p = root / st_rel
            st_p.parent.mkdir(parents=True, exist_ok=True)
            st_p.write_text("- **Type**: `Asset`\n- **Status**: `In Progress`\n- **Handoff Class**: `Technical`\n", encoding="utf-8")

            # Valid 72x72 *_contact.png recorded in media-receipt.json -> ALLOW
            prefix = (
                "- **Type**: `Asset`\n- **Status**: `Complete`\n- **Handoff Class**: `Technical`\n"
                "## Completion Notes\n- production/qa/evidence/story-002-hero/hero_contact.png\n"
                "Accepted By Game Maker: Yes\n## Test Evidence\nStory Review: "
            )
            ok_txt = prefix + json.dumps(review_record(st_rel, receipt, mres))
            out_ok, _ = evaluate_hook("claude", "PreToolUse", {"tool_name": "write_file", "tool_input": {"path": st_rel, "content": ok_txt}}, root=root)
            self.assertFalse(out_ok.blocked, out_ok.message)

            # Tiny 16x16 *_contact.png spoof -> BLOCKED
            cs_path.write_bytes(encode_png_rgba(16, 16, _make_rgba_canvas(16, 16, (217, 160, 91, 255))))
            mres2 = check_media_all(root, write_receipt=True)
            bad_txt = prefix + json.dumps(review_record(st_rel, receipt, mres2))
            out_bad, _ = evaluate_hook("claude", "PreToolUse", {"tool_name": "write_file", "tool_input": {"path": st_rel, "content": bad_txt}}, root=root)
            self.assertTrue(out_bad.blocked)

    def test_sprite_anchor_color_only_preserves_frame0_geometry(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            anc_p = root / "design" / "art" / "anchors" / "hero_anchor.png"
            anc_p.parent.mkdir(parents=True)
            anc = _make_rgba_canvas(512, 512, (0, 0, 0, 0))
            _fill_rect(anc, 512, 128, 40, 384, 180, (210, 40, 40, 255))
            _fill_rect(anc, 512, 128, 180, 384, 320, (60, 80, 140, 255))
            _fill_rect(anc, 512, 128, 320, 384, 460, (40, 40, 50, 255))
            anc_p.write_bytes(encode_png_rgba(512, 512, anc))

            strip = _make_rgba_canvas(128, 64, (0, 0, 0, 0))
            for fx in (0, 64):
                _fill_rect(strip, 128, fx + 16, 10, fx + 48, 26, (210, 40, 40, 255))
                _fill_rect(strip, 128, fx + 16, 26, fx + 48, 42, (60, 80, 140, 255))
                _fill_rect(strip, 128, fx + 16, 42, fx + 48, 58, (40, 40, 50, 255))
            sp_ok = root / "spr_hero_walk.png"
            sp_ok.write_bytes(encode_png_rgba(128, 64, strip))
            res_ok = check_sprite(sp_ok, root=root, anchor="design/art/anchors/hero_anchor.png", cols=2, rows=1)
            self.assertEqual(res_ok["status"], "PASS", res_ok)
            self.assertEqual(res_ok["metrics"]["max_scale_drift_pct"], 0.0)

            # Color drift against anchor still fails
            drift = bytearray(strip)
            _fill_rect(drift, 128, 80, 10, 112, 26, (245, 245, 245, 255))
            sp_cd = root / "spr_hero_cdrift.png"
            sp_cd.write_bytes(encode_png_rgba(128, 64, drift))
            res_cd = check_sprite(sp_cd, root=root, anchor=anc_p, cols=2, rows=1)
            self.assertEqual(res_cd["status"], "FAIL", res_cd)
            self.assertTrue(any("frame 1 top band color drift" in i for i in res_cd["issues"]), res_cd)

            # Frame-1 scale shrink against frame 0 still fails even with anchor set
            shrink = _make_rgba_canvas(128, 64, (0, 0, 0, 0))
            _fill_rect(shrink, 128, 16, 10, 48, 26, (210, 40, 40, 255))
            _fill_rect(shrink, 128, 16, 26, 48, 42, (60, 80, 140, 255))
            _fill_rect(shrink, 128, 16, 42, 48, 58, (40, 40, 50, 255))
            _fill_rect(shrink, 128, 80, 34, 112, 42, (210, 40, 40, 255))
            _fill_rect(shrink, 128, 80, 42, 112, 50, (60, 80, 140, 255))
            _fill_rect(shrink, 128, 80, 50, 112, 58, (40, 40, 50, 255))
            sp_sh = root / "spr_hero_shrink.png"
            sp_sh.write_bytes(encode_png_rgba(128, 64, shrink))
            res_sh = check_sprite(sp_sh, root=root, anchor=anc_p, cols=2, rows=1)
            self.assertEqual(res_sh["status"], "FAIL", res_sh)
            self.assertTrue(any("max_scale_drift_pct" in i for i in res_sh["issues"]), res_sh)

    def test_clean_3d_unified_multi_mesh_bottom_center_pivot_preserves_parts(self) -> None:
        bpy_code = build_clean_3d_bpy_script(Path("in.glb"), Path("out.glb"), Path("tt.png"))
        compile(bpy_code, "<bpy>", "exec")
        lines = bpy_code.splitlines()
        start = next(i for i, ln in enumerate(lines) if ln.startswith("if meshes and not has_armature and PIVOT_RULE == 'bottom_center':"))
        end = start + 1
        while end < len(lines) and lines[end].startswith(" "):
            end += 1
        pivot_block = "\n".join(lines[start:end])

        class _Vec:
            def __init__(self, xyz: tuple[float, float, float]) -> None:
                self.x, self.y, self.z = float(xyz[0]), float(xyz[1]), float(xyz[2])

        class _Mat:
            def __init__(self, xyz: tuple[float, float, float]) -> None:
                self.t = (float(xyz[0]), float(xyz[1]), float(xyz[2]))

            @staticmethod
            def Translation(d: tuple[float, float, float]) -> "_Mat":
                return _Mat(d)

            def __matmul__(self, other: object) -> object:
                if isinstance(other, _Mat):
                    return _Mat((self.t[0] + other.t[0], self.t[1] + other.t[1], self.t[2] + other.t[2]))
                assert isinstance(other, _Vec)
                return _Vec((other.x + self.t[0], other.y + self.t[1], other.z + self.t[2]))

        class _Obj:
            def __init__(self, name: str, mins: tuple[float, float, float], maxs: tuple[float, float, float]) -> None:
                self.name = name
                self.type = "MESH"
                self.parent = None
                self.children: list["_Obj"] = []
                self.location = _Vec((0.0, 0.0, 0.0))
                self.bound_box = [
                    (x, y, z)
                    for x in (mins[0], maxs[0])
                    for y in (mins[1], maxs[1])
                    for z in (mins[2], maxs[2])
                ]
                self.selected = False

            @property
            def matrix_world(self) -> _Mat:
                return _Mat((self.location.x, self.location.y, self.location.z))

            @matrix_world.setter
            def matrix_world(self, val: _Mat) -> None:
                self.location = _Vec(val.t)

            def select_set(self, val: bool) -> None:
                self.selected = val

        legs = _Obj("Legs", (4.5, 2.5, 1.0), (5.5, 3.5, 2.0))
        top = _Obj("Tabletop", (4.0, 2.0, 2.0), (6.0, 4.0, 2.2))
        meshes = [legs, top]
        applied: list[str] = []

        class _ObjOps:
            def select_all(self, action: str = "DESELECT") -> None:
                for o in meshes:
                    o.selected = action == "SELECT"

            def transform_apply(self, location: bool = False, rotation: bool = False, scale: bool = False) -> None:
                assert location and not rotation and not scale
                for o in meshes:
                    if o.selected:
                        o.bound_box = [(x + o.location.x, y + o.location.y, z + o.location.z) for x, y, z in o.bound_box]
                        o.location = _Vec((0.0, 0.0, 0.0))
                        applied.append(o.name)

        ns = {
            "meshes": meshes,
            "has_armature": False,
            "PIVOT_RULE": "bottom_center",
            "mathutils": type("M", (), {"Vector": _Vec, "Matrix": _Mat})(),
            "bpy": type("B", (), {
                "ops": type("O", (), {"object": _ObjOps()})(),
                "context": type("C", (), {"view_layer": type("V", (), {"objects": type("VL", (), {"active": None})(), "update": staticmethod(lambda: None)})()})(),
            })(),
        }
        exec(pivot_block, ns)
        self.assertEqual(applied, ["Legs", "Tabletop"])
        self.assertAlmostEqual(min(c[2] for c in legs.bound_box), 0.0, places=5)
        self.assertAlmostEqual(min(c[2] for c in top.bound_box), 1.0, places=5)
        self.assertAlmostEqual(max(c[2] for c in top.bound_box), 1.2, places=5)
        all_xs = [c[0] for o in meshes for c in o.bound_box]
        all_ys = [c[1] for o in meshes for c in o.bound_box]
        self.assertAlmostEqual(0.5 * (min(all_xs) + max(all_xs)), 0.0, places=5)
        self.assertAlmostEqual(0.5 * (min(all_ys) + max(all_ys)), 0.0, places=5)

    def test_clean_3d_world_space_root_shift_preserves_rotated_scaled_hierarchy(self) -> None:
        bpy_code = build_clean_3d_bpy_script(Path("in.glb"), Path("out.glb"), Path("tt.png"))
        compile(bpy_code, "<bpy>", "exec")
        self.assertIn("view_layer.update()", bpy_code)
        self.assertIn("while r.parent:", bpy_code)
        self.assertIn("Matrix.Translation((dx, dy, dz)) @ r.matrix_world", bpy_code)
        self.assertNotIn("obj.location.x += dx", bpy_code)

        lines = bpy_code.splitlines()
        start = next(i for i, ln in enumerate(lines) if ln.startswith("if meshes and not has_armature and PIVOT_RULE == 'bottom_center':"))
        end = start + 1
        while end < len(lines) and lines[end].startswith(" "):
            end += 1
        pivot_block = "\n".join(lines[start:end])

        class _Vec:
            def __init__(self, xyz: tuple[float, float, float]) -> None:
                self.x, self.y, self.z = float(xyz[0]), float(xyz[1]), float(xyz[2])

        class _Mat4:
            def __init__(self, rows: tuple[tuple[float, float, float, float], ...]) -> None:
                self.m = rows

            @staticmethod
            def Translation(d: tuple[float, float, float]) -> "_Mat4":
                return _Mat4((
                    (1.0, 0.0, 0.0, float(d[0])),
                    (0.0, 1.0, 0.0, float(d[1])),
                    (0.0, 0.0, 1.0, float(d[2])),
                    (0.0, 0.0, 0.0, 1.0),
                ))

            def __matmul__(self, other: object) -> object:
                if isinstance(other, _Mat4):
                    a, b = self.m, other.m
                    return _Mat4(tuple(
                        tuple(sum(a[r][k] * b[k][c] for k in range(4)) for c in range(4))
                        for r in range(4)
                    ))
                assert isinstance(other, _Vec)
                m = self.m
                return _Vec((
                    m[0][0] * other.x + m[0][1] * other.y + m[0][2] * other.z + m[0][3],
                    m[1][0] * other.x + m[1][1] * other.y + m[1][2] * other.z + m[1][3],
                    m[2][0] * other.x + m[2][1] * other.y + m[2][2] * other.z + m[2][3],
                ))

        class _Node:
            def __init__(
                self,
                name: str,
                obj_type: str,
                local_mat: _Mat4,
                parent: "_Node | None" = None,
                bbox: tuple[tuple[float, float, float], tuple[float, float, float]] | None = None,
            ) -> None:
                self.name = name
                self.type = obj_type
                self.parent = parent
                self.children: list["_Node"] = []
                self.matrix_local = local_mat
                self.matrix_world = local_mat
                self.selected = False
                self.bound_box = (
                    [(x, y, z) for x in (bbox[0][0], bbox[1][0]) for y in (bbox[0][1], bbox[1][1]) for z in (bbox[0][2], bbox[1][2])]
                    if bbox is not None
                    else []
                )
                if parent is not None:
                    parent.children.append(self)

            def select_set(self, val: bool) -> None:
                self.selected = val

        # Parent Empty rotated 90 deg around Z, scaled 2.0x, and translated to (3.0, -4.0, 1.5)
        cos_z, sin_z, scale = math.cos(math.pi / 2.0), math.sin(math.pi / 2.0), 2.0
        root_mat = _Mat4((
            (cos_z * scale, -sin_z * scale, 0.0, 3.0),
            (sin_z * scale, cos_z * scale, 0.0, -4.0),
            (0.0, 0.0, scale, 1.5),
            (0.0, 0.0, 0.0, 1.0),
        ))
        root_empty = _Node("PropRoot", "EMPTY", root_mat)
        child_a = _Node("ChildA", "MESH", _Mat4.Translation((1.0, 0.5, 0.25)), parent=root_empty, bbox=((-0.2, -0.2, 0.0), (0.2, 0.2, 0.5)))
        child_b = _Node("ChildB", "MESH", _Mat4.Translation((-0.5, 1.5, 0.75)), parent=root_empty, bbox=((-0.3, -0.1, 0.0), (0.3, 0.1, 0.4)))
        grandchild = _Node("Grandchild", "MESH", _Mat4.Translation((0.25, -0.4, 0.5)), parent=child_a, bbox=((-0.1, -0.1, 0.0), (0.1, 0.1, 0.3)))
        all_nodes = [root_empty, child_a, child_b, grandchild]
        meshes = [child_a, child_b, grandchild]
        update_calls = 0
        applied: list[str] = []

        def _propagate_world() -> None:
            nonlocal update_calls
            update_calls += 1
            for node in all_nodes:
                if node.parent is not None:
                    node.matrix_world = node.parent.matrix_world @ node.matrix_local

        _propagate_world()
        origin = _Vec((0.0, 0.0, 0.0))
        a0, b0, g0 = child_a.matrix_world @ origin, child_b.matrix_world @ origin, grandchild.matrix_world @ origin
        rel_ab_before = (b0.x - a0.x, b0.y - a0.y, b0.z - a0.z)
        rel_ag_before = (g0.x - a0.x, g0.y - a0.y, g0.z - a0.z)
        update_calls = 0

        class _ObjOps:
            def select_all(self, action: str = "DESELECT") -> None:
                for n in all_nodes:
                    n.selected = action == "SELECT"

            def transform_apply(self, location: bool = False, rotation: bool = False, scale: bool = False) -> None:
                for n in all_nodes:
                    if n.selected:
                        applied.append(n.name)

        ns = {
            "meshes": meshes,
            "has_armature": False,
            "PIVOT_RULE": "bottom_center",
            "mathutils": type("M", (), {"Vector": _Vec, "Matrix": _Mat4})(),
            "bpy": type("B", (), {
                "ops": type("O", (), {"object": _ObjOps()})(),
                "context": type("C", (), {"view_layer": type("V", (), {"objects": type("VL", (), {"active": None})(), "update": staticmethod(_propagate_world)})()})(),
            })(),
        }
        exec(pivot_block, ns)

        self.assertGreaterEqual(update_calls, 2)
        self.assertEqual(applied, [])
        world_pts = [o.matrix_world @ _Vec(c) for o in meshes for c in o.bound_box]
        world_min_z = min(v.z for v in world_pts)
        world_center_x = 0.5 * (min(v.x for v in world_pts) + max(v.x for v in world_pts))
        world_center_y = 0.5 * (min(v.y for v in world_pts) + max(v.y for v in world_pts))
        self.assertLess(abs(world_min_z), 1e-6)
        self.assertLess(abs(world_center_x), 1e-6)
        self.assertLess(abs(world_center_y), 1e-6)

        a1, b1, g1 = child_a.matrix_world @ origin, child_b.matrix_world @ origin, grandchild.matrix_world @ origin
        rel_ab_after = (b1.x - a1.x, b1.y - a1.y, b1.z - a1.z)
        rel_ag_after = (g1.x - a1.x, g1.y - a1.y, g1.z - a1.z)
        for before, after in zip(rel_ab_before, rel_ab_after):
            self.assertLess(abs(after - before), 1e-6)
        for before, after in zip(rel_ag_before, rel_ag_after):
            self.assertLess(abs(after - before), 1e-6)

    def test_clean_sprite_per_cell_gutter_and_extrusion_roundtrip(self) -> None:
        # 1) Direct clean_sprite_rgba per-cell isolation: adjacent cell edges must never bleed across tiles
        strip = _make_rgba_canvas(32, 16, (0, 0, 0, 0))
        _fill_rect(strip, 32, 14, 4, 16, 12, (200, 40, 40, 255))
        _fill_rect(strip, 32, 16, 4, 18, 12, (40, 40, 200, 255))
        ow, oh, out = clean_sprite_rgba(32, 16, strip, gutter=2, cell_px=(16, 16))
        self.assertEqual((ow, oh), (40, 20))
        self.assertEqual(tuple(out[(8 * 40 + 18) * 4 : (8 * 40 + 18) * 4 + 4]), (200, 40, 40, 0))
        self.assertEqual(tuple(out[(8 * 40 + 19) * 4 : (8 * 40 + 19) * 4 + 4]), (0, 0, 0, 0))
        self.assertEqual(tuple(out[(8 * 40 + 20) * 4 : (8 * 40 + 20) * 4 + 4]), (0, 0, 0, 0))
        self.assertEqual(tuple(out[(8 * 40 + 21) * 4 : (8 * 40 + 21) * 4 + 4]), (40, 40, 200, 0))
        self.assertEqual(detect_sprite_grid(ow, oh, out, 16, 16), (2, 1, 0, 0, 20, 20))

        # 2) Full clean_sprite() with style-bible sprites_2d.cell_px round-trips check_sprite on multi-frame & single-frame
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "project.yaml").write_text("schema_version: 3\n", encoding="utf-8")
            sb = root / "design" / "art" / "style-bible.yaml"
            sb.parent.mkdir(parents=True)
            sb.write_text(
                "style_bible_version: 1\n"
                "palette:\n  foreground: [\"#D9A05B\"]\n  max_delta_e: 28\n"
                "sprites_2d:\n  render_mode: \"hd_hand_painted\"\n  cell_px: [64, 64]\n",
                encoding="utf-8",
            )
            s2 = _make_rgba_canvas(128, 64, (0, 0, 0, 0))
            _fill_rect(s2, 128, 16, 12, 48, 58, (217, 160, 91, 255))
            _fill_rect(s2, 128, 80, 12, 112, 58, (217, 160, 91, 255))
            raw_multi = root / "raw_multi.png"
            raw_multi.write_bytes(encode_png_rgba(128, 64, s2))
            s1 = _make_rgba_canvas(64, 64, (0, 0, 0, 0))
            _fill_rect(s1, 64, 16, 12, 48, 58, (217, 160, 91, 255))
            raw_single = root / "raw_single.png"
            raw_single.write_bytes(encode_png_rgba(64, 64, s1))

            out_multi = root / "assets" / "sprites" / "spr_hero_multi.png"
            out_single = root / "assets" / "sprites" / "spr_hero_single.png"
            rm = clean_sprite(raw_multi, out_multi, root=root, gutter=2)
            rs = clean_sprite(raw_single, out_single, root=root, gutter=2)
            if rm["status"] == "PASS" and rm.get("tool") == "pillow":
                self.assertEqual((rm["width"], rm["height"]), (136, 68))
                self.assertEqual((rs["width"], rs["height"]), (68, 68))
                chk_m = check_sprite(out_multi, root=root)
                chk_s = check_sprite(out_single, root=root)
                self.assertEqual(chk_m["status"], "PASS", chk_m)
                self.assertEqual((chk_m["metrics"]["cols"], chk_m["metrics"]["active_frames"]), (2, 2))
                self.assertEqual(chk_s["status"], "PASS", chk_s)
                self.assertEqual((chk_s["metrics"]["cols"], chk_s["metrics"]["active_frames"]), (1, 1))

    def test_gltf_null_scene_and_jpeg_fill_bytes_probe(self) -> None:
        # 1) JPEG with RFC/ITU 0xFF fill bytes and 0xFF 0x00 stuffing returns (4096, 4096)
        jpg_fill_4k = b"\xff\xd8\xff\x00\xff\xff\xff\xc0\x00\x11\x08\x10\x00\x10\x00\x03\x01\x11\x00"
        self.assertEqual(probe_image_dims(jpg_fill_4k), (4096, 4096))

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            gltf_null_scene = {
                "asset": {"version": "2.0"},
                "scene": None,
                "scenes": [{"nodes": [0]}],
                "nodes": [{"mesh": 0}],
                "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}}]}],
                "accessors": [{"count": 36, "min": [-0.5, 0.0, -0.5], "max": [0.5, 1.2, 0.5]}, {"count": 36}, {"count": 36}],
            }
            p_null = root / "prop_null_scene.gltf"
            p_null.write_text(json.dumps(gltf_null_scene), encoding="utf-8")
            res_null = check_gltf(p_null, category="prop")
            self.assertEqual(res_null["status"], "PASS", res_null)
            self.assertEqual(res_null["metrics"]["triangles"], 12)

            # 2) Embedded 4K JPEG with 0xFF fill bytes inside prop .glb fails max_texture_px
            gltf_jpg = json.loads(json.dumps(gltf_null_scene))
            gltf_jpg["bufferViews"] = [{"buffer": 0, "byteOffset": 0, "byteLength": len(jpg_fill_4k)}]
            gltf_jpg["images"] = [{"bufferView": 0, "mimeType": "image/jpeg"}]
            p_jpg = root / "prop_4k_jpg.glb"
            p_jpg.write_bytes(_build_glb(gltf_jpg, jpg_fill_4k))
            res_jpg = check_gltf(p_jpg, category="prop")
            self.assertEqual(res_jpg["status"], "FAIL", res_jpg)
            self.assertEqual(res_jpg["metrics"]["max_texture_px"], 4096)

    def test_shader_and_audio_directory_and_project_sweeps(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "project.yaml").write_text("schema_version: 3\n", encoding="utf-8")

            # Empty project sweeps return NOT_ASSESSED and never write media-receipt.json
            sh_empty = run_media_check("shader", root=root, write_receipt=True)
            au_empty = run_media_check("audio", root=root, write_receipt=True)
            self.assertEqual((sh_empty["status"], sh_empty["metrics"]["checked"], sh_empty["checks"]), ("NOT_ASSESSED", 0, []))
            self.assertEqual((au_empty["status"], au_empty["metrics"]["checked"], au_empty["checks"]), ("NOT_ASSESSED", 0, []))
            self.assertFalse((root / ".ags" / "state" / "media-receipt.json").exists())

            # Raw and skipped directories are ignored by directory/project sweeps
            (root / "design" / "assets" / "raw").mkdir(parents=True)
            (root / "design" / "assets" / "raw" / "broken_raw.gdshader").write_text("shader_type spatial; void fragment() {\n", encoding="utf-8")
            (root / "Library").mkdir()
            (root / "Library" / "ignored.hlsl").write_text("float f(float x){ return pow(x, 2.0); }\n", encoding="utf-8")

            sh_dir = root / "assets" / "shaders"
            sh_dir.mkdir(parents=True)
            (sh_dir / "ok.gdshader").write_text("shader_type canvas_item;\nvoid fragment() {}\n", encoding="utf-8")
            (sh_dir / "warn.gdshader").write_text("shader_type spatial;\nuniform vec4 rim_color;\nvoid fragment() {}\n", encoding="utf-8")
            sh_warn = run_media_check("shader", root=root)
            self.assertEqual(sh_warn["status"], "WARN", sh_warn)
            self.assertEqual(sh_warn["metrics"]["checked"], 2)
            self.assertEqual(len(sh_warn["checks"]), 2)

            (sh_dir / "bad.usf").write_text("float f(float3 N, float3 V){ return pow(1.0 - dot(N, V), 3.0); }\n", encoding="utf-8")
            sh_fail = check_shader(sh_dir, root=root)
            self.assertEqual(sh_fail["status"], "FAIL", sh_fail)
            self.assertEqual(sh_fail["metrics"]["checked"], 3)
            # Single-file check_shader preserves existing shape (no checks key)
            sh_one = check_shader(sh_dir / "ok.gdshader", root=root)
            self.assertEqual(sh_one["status"], "PASS")
            self.assertNotIn("checks", sh_one)

            # Audio sweep skips design/assets/raw and handles loop/one-shot files
            sr = 48000
            n = sr // 4
            amp = 10 ** (-14.0 / 20.0)
            clean_wave = [amp * math.sin(2.0 * math.pi * 440.0 * i / sr) for i in range(n)]
            _write_wav(root / "design" / "assets" / "raw" / "clip_raw.wav", [1.0] * n, sr=sr, fmt=3)
            au_dir = root / "assets" / "audio"
            au_dir.mkdir(parents=True)
            _write_wav(au_dir / "sfx_ok.wav", clean_wave, sr=sr, fmt=1)
            _write_wav(au_dir / "bgm_loop.wav", clean_wave, sr=sr)
            au_pass = run_media_check("audio", root=root, write_receipt=True)
            self.assertEqual(au_pass["status"], "PASS", au_pass)
            self.assertEqual(au_pass["metrics"]["checked"], 2)
            self.assertEqual(len(au_pass["checks"]), 2)
            self.assertFalse((root / ".ags" / "state" / "media-receipt.json").exists())

            _write_wav(au_dir / "sfx_clip.wav", [1.0 * math.sin(2.0 * math.pi * 440.0 * i / sr) for i in range(n)], sr=sr, fmt=3)
            au_fail = check_audio(au_dir, root=root)
            self.assertEqual(au_fail["status"], "FAIL", au_fail)
            self.assertEqual(au_fail["metrics"]["checked"], 3)
            # Single-file check_audio preserves existing shape (no checks key)
            au_one = check_audio(au_dir / "sfx_ok.wav", root=root)
            self.assertEqual(au_one["status"], "PASS")
            self.assertNotIn("checks", au_one)

            # Missing audio validation outranks PASS and WARN in both sweeps. A real failure still wins.
            audio_project = root / "audio_project"
            assets = audio_project / "assets"
            assets.mkdir(parents=True)
            (audio_project / "project.yaml").write_text("schema_version: 3\n", encoding="utf-8")
            (assets / "bgm_loop.ogg").write_bytes(b"OggS" + bytes(24) + b"\x01vorbis" + bytes(64))
            with mock.patch.dict(os.environ, {"PATH": ""}):
                for rate, samples, expected in ((sr, clean_wave, "NOT_ASSESSED"), (44100, clean_wave, "NOT_ASSESSED"), (sr, [0.0] * n, "FAIL")):
                    with self.subTest(rate=rate, expected=expected):
                        _write_wav(assets / "sfx.wav", samples, sr=rate)
                        self.assertEqual(check_audio(assets, root=audio_project)["status"], expected)
                        receipt = check_media_all(audio_project, write_receipt=False)
                        self.assertEqual(receipt["verdict"], expected, receipt)
                        self.assertIs(receipt["workshop_tools"].get("ffprobe"), False)
                        self.assertFalse(receipt["workshop_tools"]["ffmpeg"])

    def test_check_media_all_decodes_contact_sheet_pixels_and_blocks_spoofs(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "project.yaml").write_text("schema_version: 3\n", encoding="utf-8")
            ev = root / "production" / "qa" / "evidence" / "story-prop"
            ev.mkdir(parents=True)
            cs = ev / "prop_contact.png"

            # 1) Corrupt IDAT with valid 64x64 IHDR -> FAIL and excluded from evidence_pngs
            corrupt = (
                b"\x89PNG\r\n\x1a\n"
                + struct.pack(">I4sIIBBBBB", 13, b"IHDR", 64, 64, 8, 6, 0, 0, 0)
                + b"\x00\x00\x00\x00"
                + struct.pack(">I4s", 4, b"IDAT")
                + b"BAD!"
                + b"\x00\x00\x00\x00"
            )
            cs.write_bytes(corrupt)
            r_corrupt = check_media_all(root, write_receipt=False)
            self.assertEqual(r_corrupt["verdict"], "FAIL", r_corrupt)
            self.assertEqual(r_corrupt["evidence_pngs"], [])

            # 2) Flat-uniform solid 64x64 PNG spoof -> FAIL and excluded from evidence_pngs
            cs.write_bytes(encode_png_rgba(64, 64, _make_rgba_canvas(64, 64, (26, 29, 38, 255))))
            r_flat = check_media_all(root, write_receipt=False)
            self.assertEqual(r_flat["verdict"], "FAIL", r_flat)
            self.assertEqual(r_flat["evidence_pngs"], [])

            # 3) Fully transparent 64x64 PNG spoof -> FAIL and excluded from evidence_pngs
            cs.write_bytes(encode_png_rgba(64, 64, _make_rgba_canvas(64, 64, (0, 0, 0, 0))))
            r_empty = check_media_all(root, write_receipt=False)
            self.assertEqual(r_empty["verdict"], "FAIL", r_empty)
            self.assertEqual(r_empty["evidence_pngs"], [])

            # 4) Real contact sheet with opaque tiles on background -> PASS and recorded in evidence_pngs
            ok_buf = _make_rgba_canvas(64, 64, (26, 29, 38, 255))
            _fill_rect(ok_buf, 64, 8, 8, 56, 56, (217, 160, 91, 255))
            cs.write_bytes(encode_png_rgba(64, 64, ok_buf))
            r_ok = check_media_all(root, write_receipt=False)
            self.assertEqual(r_ok["verdict"], "PASS", r_ok)
            self.assertIn("production/qa/evidence/story-prop/prop_contact.png", r_ok["evidence_pngs"])

    def test_check_font_scans_inside_temp_or_library_ancestor_dirs(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "Temp" / "Library" / "my_game"
            ui_dir = proj / "assets" / "ui"
            ui_dir.mkdir(parents=True)
            (ui_dir / "hud.css").write_text("body { font-family: Arial, sans-serif; }\n", encoding="utf-8")
            skip_dir = proj / "Temp"
            skip_dir.mkdir()
            (skip_dir / "ignored.css").write_text("body { font-family: Arial; }\n", encoding="utf-8")

            res = check_font(proj, root=proj)
            self.assertEqual(res["status"], "FAIL", res)
            self.assertEqual(res["metrics"]["checked"], 1, res)
            self.assertTrue(any("Arial" in iss for iss in res["issues"]), res)
            self.assertFalse(any("ignored.css" in iss for iss in res["issues"]), res)

    def test_check_sprite_fails_cleanly_on_missing_corrupt_or_transparent_anchor(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            spr = root / "spr_hero.png"
            buf = _make_rgba_canvas(32, 32, (0, 0, 0, 0))
            _fill_rect(buf, 32, 8, 6, 24, 30, (200, 120, 80, 255))
            spr.write_bytes(encode_png_rgba(32, 32, buf))

            r_missing = check_sprite(spr, root=root, anchor=root / "does_not_exist.png")
            self.assertEqual(r_missing["status"], "FAIL", r_missing)
            self.assertTrue(any("Anchor file not found" in i for i in r_missing["issues"]))

            corrupt_anc = root / "corrupt_anchor.png"
            corrupt_anc.write_bytes(b"not a png at all")
            r_corrupt = check_sprite(spr, root=root, anchor=corrupt_anc)
            self.assertEqual(r_corrupt["status"], "FAIL", r_corrupt)
            self.assertTrue(any("Anchor PNG decode failed" in i for i in r_corrupt["issues"]))

            empty_anc = root / "empty_anchor.png"
            empty_anc.write_bytes(encode_png_rgba(32, 32, _make_rgba_canvas(32, 32, (0, 0, 0, 0))))
            r_empty = check_sprite(spr, root=root, anchor=empty_anc)
            self.assertEqual(r_empty["status"], "FAIL", r_empty)
            self.assertTrue(any("fully transparent" in i for i in r_empty["issues"]))

            # Relative anchor with explicit root must never fall back to Path.cwd()
            cwd_dir = root / "other_cwd"
            (cwd_dir / "anchors").mkdir(parents=True)
            (cwd_dir / "anchors" / "hero.png").write_bytes(encode_png_rgba(32, 32, buf))
            old_cwd = os.getcwd()
            try:
                os.chdir(cwd_dir)
                r_cwd_leak = check_sprite(spr, root=root, anchor="anchors/hero.png")
            finally:
                os.chdir(old_cwd)
            self.assertEqual(r_cwd_leak["status"], "FAIL", r_cwd_leak)
            self.assertTrue(any("Anchor file not found" in i for i in r_cwd_leak["issues"]))

    def test_check_media_all_invalidates_on_inflight_mutation_and_writes_atomically(self) -> None:
        from ags import init_cmd as _ic

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "project.yaml").write_text("schema_version: 3\n", encoding="utf-8")
            ev = root / "production" / "qa" / "evidence"
            ev.mkdir(parents=True)
            img = ev / "shot_capture.png"
            buf = bytes((24, 28, 44, 255)) * 320 * 135 + bytes((220, 200, 165, 255)) * 320 * 45
            img.write_bytes(encode_png_rgba(320, 180, buf))

            atomic_calls: list[Path] = []
            orig_atomic = _ic._atomic_write_bytes

            def _spy_atomic(dest: Path, data: bytes) -> None:
                atomic_calls.append(dest)
                orig_atomic(dest, data)

            with mock.patch.object(_ic, "_atomic_write_bytes", side_effect=_spy_atomic):
                ok = check_media_all(root, write_receipt=True)
            self.assertEqual(ok["verdict"], "PASS", ok)
            self.assertFalse(ok["invalidated"])
            self.assertEqual(ok["media_hash"], ok["media_hash_after"])
            self.assertTrue(any(p.name == "media-receipt.json" for p in atomic_calls))

            # Simulate an asset mutating between pre-scan and post-scan hash
            orig_val = __import__("ags.media", fromlist=["check_value"]).check_value

            def _mutate_during_scan(fp, *args, **kwargs):
                res = orig_val(fp, *args, **kwargs)
                (root / "design" / "art").mkdir(parents=True, exist_ok=True)
                (root / "design" / "art" / "style-bible.yaml").write_text("style_bible_version: 1\n", encoding="utf-8")
                return res

            with mock.patch("ags.media.check_value", side_effect=_mutate_during_scan):
                inv = check_media_all(root, write_receipt=True)
            self.assertEqual(inv["verdict"], "FAIL", inv)
            self.assertTrue(inv["invalidated"])
            self.assertNotEqual(inv["media_hash"], inv["media_hash_after"])
            self.assertEqual(inv["viewport_pngs"], [])
            self.assertEqual(inv["evidence_pngs"], [])
            self.assertTrue(inv.get("errors"))

    def test_check_gltf_normalizes_and_validates_category(self) -> None:
        from ags.mcp import MCP_TOOLS

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            glb = root / "prop_crate.glb"
            glb.write_bytes(_build_glb({
                "asset": {"version": "2.0"},
                "scenes": [{"nodes": [0]}],
                "nodes": [{"mesh": 0}],
                "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3}]}],
                "accessors": [{"count": 24, "min": [-0.5, 0.0, -0.5], "max": [0.5, 1.5, 0.5]}, {"count": 24}, {"count": 24}, {"count": 36}],
            }))
            r_upper = check_gltf(glb, root=root, category=" HERO ")
            self.assertEqual(r_upper["metrics"]["category"], "hero")
            self.assertEqual(r_upper["status"], "PASS", r_upper)

            r_bad = check_gltf(glb, root=root, category="character")
            self.assertEqual(r_bad["status"], "FAIL", r_bad)
            self.assertTrue(any("Invalid glTF category" in i for i in r_bad["issues"]))

        mc_tool = next(t for t in MCP_TOOLS if t["name"] == "ags_media_check")
        self.assertEqual(mc_tool["inputSchema"]["properties"]["category"]["enum"], ["hero", "prop", "env"])

    def test_workshop_subprocesses_enforce_utf8_and_catch_oserror_timeout(self) -> None:
        from ags.media_workshop import clean_sprite, master_audio

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src_png = root / "in.png"
            src_png.write_bytes(encode_png_rgba(16, 16, _make_rgba_canvas(16, 16, (200, 100, 50, 255))))
            src_wav = root / "in.wav"
            _write_wav(src_wav, [0.3 * math.sin(2.0 * math.pi * 440.0 * i / 48000) for i in range(4800)], sr=48000)

            fake_tools_im = {
                "available": {"pillow": False, "imagemagick": True, "ffmpeg": True, "blender": False},
                "paths": {"imagemagick": "magick", "ffmpeg": "ffmpeg", "blender": None},
                "install_hints": {},
            }
            for exc in (OSError("spawn failed"), subprocess.TimeoutExpired("tool", 1)):
                with self.subTest(exc=type(exc).__name__):
                    with mock.patch("ags.media_workshop.detect_workshop_tools", return_value=fake_tools_im):
                        with mock.patch("ags.media_workshop.subprocess.run", side_effect=exc):
                            r_sp = clean_sprite(src_png, root / "out.png", root=root)
                            r_au = master_audio(src_wav, root / "out.wav", root=root)
                    self.assertEqual(r_sp["status"], "FAIL")
                    self.assertEqual(r_au["status"], "FAIL")

            seen_kw: list[dict] = []

            def _capture(cmd, **kw):
                seen_kw.append(kw)
                return mock.Mock(returncode=0, stdout="", stderr="")

            with mock.patch("ags.media_workshop.detect_workshop_tools", return_value=fake_tools_im):
                with mock.patch("ags.media_workshop.subprocess.run", side_effect=_capture):
                    self.assertEqual(clean_sprite(src_png, root / "out.png", root=root)["status"], "PASS")
                    self.assertEqual(master_audio(src_wav, root / "out.wav", root=root)["status"], "PASS")
            self.assertEqual(len(seen_kw), 2)
            for kw in seen_kw:
                self.assertEqual(kw.get("encoding"), "utf-8")
                self.assertEqual(kw.get("errors"), "replace")

    def test_check_media_all_vfx_auto_burst_ui_banner_exclusion_and_char_dir_discovery(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            (root / "project.yaml").write_text("schema_version: 3\n", encoding="utf-8")
            sb = root / "design" / "art" / "style-bible.yaml"
            sb.parent.mkdir(parents=True, exist_ok=True)
            sb.write_text("style_bible_version: 1\nsprites_2d:\n  cell_px: [64, 64]\n", encoding="utf-8")

            # 1) Radial fire->smoke burst sprites auto-enable allow_burst=True
            burst_buf = _make_rgba_canvas(128, 64)
            _fill_rect(burst_buf, 128, 24, 24, 40, 40, (255, 160, 20, 255))
            _fill_rect(burst_buf, 128, 64 + 8, 8, 64 + 56, 56, (70, 72, 80, 255))
            burst_png = encode_png_rgba(128, 64, burst_buf)
            for rel in (
                "assets/vfx/spr_explosion_01.png",
                "assets/particles/fx_hitspark_sheet.png",
                "assets/sprites/spr_vfx_burst.png",
            ):
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(burst_png)

            # 2) Wide UI banners (256x64) are NOT sliced as character sprite sheets
            banner_buf = _make_rgba_canvas(256, 64)
            _fill_rect(banner_buf, 256, 4, 8, 60, 56, (220, 50, 50, 255))
            _fill_rect(banner_buf, 256, 132, 16, 248, 48, (40, 120, 220, 255))
            banner_png = encode_png_rgba(256, 64, banner_buf)
            for rel in (
                "assets/sprites/spr_ui_title_banner.png",
                "assets/ui/spr_hud_banner.png",
                "assets/sprites/ui/health_bar.png",
            ):
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(banner_png)

            # 3) Sprite sheets under /characters/, /enemies/, /animations/ discovered when cell_px is set
            walk_buf = _make_rgba_canvas(128, 64)
            for fx in (0, 64):
                _fill_rect(walk_buf, 128, fx + 20, 12, fx + 44, 56, (90, 140, 190, 255))
            walk_png = encode_png_rgba(128, 64, walk_buf)
            for rel in (
                "assets/characters/hero_walk.png",
                "assets/enemies/slime_hop.png",
                "assets/animations/boss_idle.png",
            ):
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(walk_png)

            rec = check_media_all(root=root, write_receipt=False)
            self.assertEqual(rec["verdict"], "PASS", rec)
            by_target = {c["target"]: c for c in rec["checks"]}
            for rel in (
                "assets/vfx/spr_explosion_01.png",
                "assets/particles/fx_hitspark_sheet.png",
                "assets/sprites/spr_vfx_burst.png",
            ):
                self.assertEqual(by_target[rel]["kind"], "sprite", rel)
                self.assertEqual(by_target[rel]["status"], "PASS", by_target[rel])
            for rel in (
                "assets/sprites/spr_ui_title_banner.png",
                "assets/ui/spr_hud_banner.png",
                "assets/sprites/ui/health_bar.png",
            ):
                self.assertEqual(by_target[rel]["kind"], "image", rel)
                self.assertEqual(by_target[rel]["status"], "PASS", by_target[rel])
            for rel in (
                "assets/characters/hero_walk.png",
                "assets/enemies/slime_hop.png",
                "assets/animations/boss_idle.png",
            ):
                self.assertEqual(by_target[rel]["kind"], "sprite", rel)
                self.assertEqual(by_target[rel]["metrics"]["cols"], 2, by_target[rel])

            # 4) Non-VFX character sprite with burst-like drift STILL fails strictly
            bad_char = root / "assets/characters/hero_broken.png"
            bad_char.write_bytes(burst_png)
            rec2 = check_media_all(root=root, write_receipt=False)
            by_target2 = {c["target"]: c for c in rec2["checks"]}
            self.assertEqual(by_target2["assets/characters/hero_broken.png"]["kind"], "sprite")
            self.assertEqual(by_target2["assets/characters/hero_broken.png"]["status"], "FAIL")

            # 5) Without cell_px, non-sprite filenames under /characters/ stay kind='image'
            sb.unlink()
            bad_char.unlink()
            rec3 = check_media_all(root=root, write_receipt=False)
            by_target3 = {c["target"]: c for c in rec3["checks"]}
            self.assertEqual(by_target3["assets/characters/hero_walk.png"]["kind"], "image")


if __name__ == "__main__":
    unittest.main()
