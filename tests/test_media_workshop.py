"""Regression tests for Media Workshop hardening (SVG palette safety, enum guards, non-WAV audio probes)."""

from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

from ags.media_workshop import (
    AUDIO_MASTER_KINDS,
    CLEAN_3D_CATEGORIES,
    clean_3d,
    generate_svg_icon,
    master_audio,
)

ROOT = Path(__file__).resolve().parents[1]


class TestMediaWorkshopHardening(unittest.TestCase):
    """Verify M3 fixes in `ags/media_workshop.py` and `ags/_workshop_exports.py`."""

    def test_media_workshop_line_count_budget(self) -> None:
        lines = (ROOT / "ags" / "media_workshop.py").read_text(encoding="utf-8").splitlines()
        self.assertLessEqual(len(lines), 450, f"ags/media_workshop.py has {len(lines)} lines (>450)")

    def test_generate_svg_icon_coerces_list_str_dict_palettes_and_blocks_xml_injection(self) -> None:
        cases = (
            (
                "list",
                'palette:\n  ui: ["#112233"]\n  foreground: ["#AABBCC"]\n  accent: ["#FF6600"]\n  danger: ["#DD2233"]\n',
                {"bg": "#112233", "fg": "#AABBCC", "accent": "#FF6600"},
                "#DD2233",
            ),
            (
                "str_scalar",
                'palette:\n  ui: "#223344"\n  foreground: "#ABC"\n  accent: "#F80A"\n  danger: "#E63946FF"\n',
                {"bg": "#223344", "fg": "#ABC", "accent": "#F80A"},
                "#E63946FF",
            ),
            (
                "dict_nested",
                'palette:\n  ui:\n    primary: "#102030"\n  foreground:\n    text: ["#EAEAEA"]\n  accent:\n    hot: "#FF5500"\n  danger:\n    alert: "#CC1122"\n',
                {"bg": "#102030", "fg": "#EAEAEA", "accent": "#FF5500"},
                "#CC1122",
            ),
            (
                "injection_and_invalid",
                (
                    'palette:\n'
                    '  ui: "\\"><script>alert(1)</script>"\n'
                    '  background: "rgb(1,2,3)"\n'
                    '  foreground: ["not-hex", "#12345"]\n'
                    '  accent:\n    bad: "\\" onload=\\"evil()"\n'
                    '  danger: 12345\n'
                ),
                {"bg": "#141622", "fg": "#E8DFD1", "accent": "#FF6B35"},
                "#E63946",
            ),
        )
        for label, sb_yaml, expected_pal, expected_dng in cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as td:
                root = Path(td).resolve()
                (root / "project.yaml").write_text("schema_version: 3\n", encoding="utf-8")
                sb = root / "design" / "art" / "style-bible.yaml"
                sb.parent.mkdir(parents=True, exist_ok=True)
                sb.write_text(f"style_bible_version: 1\n{sb_yaml}", encoding="utf-8")

                out_heart = root / "assets" / "ui" / "icon_heart.svg"
                res = generate_svg_icon("heart", out_heart, root=root)
                self.assertEqual(res["status"], "PASS", res)
                self.assertEqual(res["palette"], expected_pal)
                svg_text = out_heart.read_text(encoding="utf-8")
                self.assertNotIn("<script>", svg_text)
                self.assertNotIn("onload=", svg_text)
                self.assertIn(f'fill="{expected_dng}"', svg_text)
                parsed = ET.fromstring(svg_text)
                self.assertTrue(parsed.tag.endswith("svg"))

    def test_master_audio_validates_kind_enum(self) -> None:
        for bad in ("podcast", "", "bgm", "loud", "sfx_ui"):
            with self.subTest(kind=bad), self.assertRaises(ValueError):
                master_audio("in.wav", "out.wav", kind=bad, force_missing=True)
        for good in (*AUDIO_MASTER_KINDS, " SFX ", "Music"):
            with self.subTest(kind=good):
                res = master_audio("in.wav", "out.wav", kind=good, force_missing=True)
                self.assertEqual(res["status"], "TOOL_MISSING")

    def test_master_audio_probes_mp3_and_flac_duration_and_peak(self) -> None:
        fake_tools = {
            "available": {"pillow": False, "imagemagick": False, "ffmpeg": True, "blender": False},
            "paths": {"imagemagick": None, "ffmpeg": "ffmpeg", "blender": None},
            "install_hints": {},
        }
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            mp3_short = root / "sfx_hit.mp3"
            mp3_long = root / "bgm_theme.mp3"
            flac_short = root / "sfx_jump.flac"
            for fp in (mp3_short, mp3_long, flac_short):
                fp.write_bytes(b"FAKEAUDIO")

            # 1) Short .mp3 with ffprobe JSON -> auto classifies as 'sfx' + probes volumedetect peak
            cmds_1: list[list[str]] = []

            def _run_mp3_short(cmd, **_kw):
                cmds_1.append(list(cmd))
                if cmd[0] == "ffprobe":
                    return subprocess.CompletedProcess(cmd, 0, json.dumps({"format": {"duration": "0.45"}}), "")
                if "-af" in cmd and cmd[cmd.index("-af") + 1] == "volumedetect":
                    return subprocess.CompletedProcess(cmd, 0, "", "Duration: 00:00:00.45\nmax_volume: -15.0 dB\n")
                return subprocess.CompletedProcess(cmd, 0, "", "")

            with (
                mock.patch("ags.media_workshop.detect_workshop_tools", return_value=fake_tools),
                mock.patch("ags.media_workshop.shutil.which", return_value="ffprobe"),
                mock.patch("ags.media_workshop.subprocess.run", side_effect=_run_mp3_short),
            ):
                res1 = master_audio(mp3_short, root / "out_short.ogg", kind="auto", root=root)
            self.assertEqual(res1["status"], "PASS", res1)
            self.assertEqual(res1["kind"], "sfx")
            self.assertEqual(len(cmds_1), 3)
            af_1 = cmds_1[-1][cmds_1[-1].index("-af") + 1]
            self.assertIn("volume=12.00dB", af_1)

            # 2) Long .mp3 with ffprobe -> auto classifies as 'music' and skips volumedetect
            cmds_2: list[list[str]] = []

            def _run_mp3_long(cmd, **_kw):
                cmds_2.append(list(cmd))
                if cmd[0] == "ffprobe":
                    return subprocess.CompletedProcess(cmd, 0, "120.0\n", "")
                return subprocess.CompletedProcess(cmd, 0, "", "")

            with (
                mock.patch("ags.media_workshop.detect_workshop_tools", return_value=fake_tools),
                mock.patch("ags.media_workshop.shutil.which", return_value="ffprobe"),
                mock.patch("ags.media_workshop.subprocess.run", side_effect=_run_mp3_long),
            ):
                res2 = master_audio(mp3_long, root / "out_long.ogg", kind="auto", root=root)
            self.assertEqual(res2["status"], "PASS", res2)
            self.assertEqual(res2["kind"], "music")
            self.assertEqual(len(cmds_2), 2)
            self.assertIn("loudnorm=I=-16.0", cmds_2[-1][cmds_2[-1].index("-af") + 1])

            # 3) Short .flac without ffprobe -> single ffmpeg fallback probes BOTH duration & peak
            cmds_3: list[list[str]] = []

            def _run_flac_fallback(cmd, **_kw):
                cmds_3.append(list(cmd))
                if "-af" in cmd and cmd[cmd.index("-af") + 1] == "volumedetect":
                    return subprocess.CompletedProcess(cmd, 0, "", "Duration: 00:00:00.35, start: 0.0\nmax_volume: -11.0 dB\n")
                return subprocess.CompletedProcess(cmd, 0, "", "")

            with (
                mock.patch("ags.media_workshop.detect_workshop_tools", return_value=fake_tools),
                mock.patch("ags.media_workshop.shutil.which", return_value=None),
                mock.patch("ags.media_workshop.subprocess.run", side_effect=_run_flac_fallback),
            ):
                res3 = master_audio(flac_short, root / "out_flac.ogg", kind="auto", root=root)
            self.assertEqual(res3["status"], "PASS", res3)
            self.assertEqual(res3["kind"], "sfx")
            self.assertEqual(len(cmds_3), 2)
            self.assertIn("volume=8.00dB", cmds_3[-1][cmds_3[-1].index("-af") + 1])

    def test_master_audio_probes_ogg_peak_volume_via_volumedetect(self) -> None:
        fake_tools = {
            "available": {"pillow": False, "imagemagick": False, "ffmpeg": True, "blender": False},
            "paths": {"imagemagick": None, "ffmpeg": "ffmpeg", "blender": None},
            "install_hints": {},
        }
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            ogg = root / "sfx_laser.ogg"
            ogg.write_bytes(b"OggS" + b"\x00" * 64)

            for kind, peak_str, expected_gain in (
                ("sfx", "-14.5", "volume=11.50dB"),
                ("ui", "-12.0", "volume=6.00dB"),
                ("auto", "-14.5", "volume=11.50dB"),
            ):
                with self.subTest(kind=kind):
                    seen_cmds: list[list[str]] = []

                    def _run_ogg(cmd, **_kw):
                        seen_cmds.append(list(cmd))
                        if "-af" in cmd and cmd[cmd.index("-af") + 1] == "volumedetect":
                            return subprocess.CompletedProcess(cmd, 0, "", f"max_volume: {peak_str} dB\n")
                        return subprocess.CompletedProcess(cmd, 0, "", "")

                    with (
                        mock.patch("ags.media_workshop.detect_workshop_tools", return_value=fake_tools),
                        mock.patch(
                            "ags.media_workshop.check_audio",
                            return_value={"status": "PASS", "metrics": {"duration_ms": 400.0, "sample_rate_hz": 48000}},
                        ),
                        mock.patch("ags.media_workshop.subprocess.run", side_effect=_run_ogg),
                    ):
                        res = master_audio(ogg, root / f"out_{kind}.ogg", kind=kind, root=root)
                    self.assertEqual(res["status"], "PASS", res)
                    self.assertEqual(res["kind"], "ui" if kind == "ui" else "sfx")
                    self.assertEqual(len(seen_cmds), 2)
                    self.assertEqual(seen_cmds[0][seen_cmds[0].index("-af") + 1], "volumedetect")
                    self.assertIn(expected_gain, seen_cmds[1][seen_cmds[1].index("-af") + 1])

    def test_clean_3d_validates_category_enum(self) -> None:
        for bad in ("character", "weapon", "", "boss"):
            with self.subTest(category=bad), self.assertRaises(ValueError):
                clean_3d("mesh.glb", category=bad, force_missing=True)
        for good in (*CLEAN_3D_CATEGORIES, " HERO ", "Env"):
            with self.subTest(category=good):
                res = clean_3d("mesh.glb", category=good, force_missing=True)
                self.assertEqual(res["status"], "TOOL_MISSING")


if __name__ == "__main__":
    unittest.main()
