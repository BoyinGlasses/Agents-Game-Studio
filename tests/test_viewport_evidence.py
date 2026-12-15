"""Viewport checks must use visible pixels and distinguish file identity from capture provenance."""

import hashlib
import json
import struct
import tempfile
import unittest
import zlib
from pathlib import Path

from ags._media_codecs import encode_png_rgba
from ags.media import check_media_all, check_value


class TestViewportEvidence(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "project.yaml").write_text("schema_version: 3\n", encoding="utf-8")
        self.evidence = self.root / "production/qa/evidence"
        self.evidence.mkdir(parents=True)
        self.path = self.evidence / "menu_capture.png"
        self.dark = bytes((24, 28, 44, 255))
        self.light = bytes((215, 200, 170, 255))
        self.scene = (self.light * 80 + self.dark * 240) * 180

    def test_hidden_contrast_cannot_qualify_as_evidence(self) -> None:
        hidden = bytearray(self.scene)
        hidden[3::4] = bytes(320 * 180)
        self.path.write_bytes(encode_png_rgba(320, 180, hidden))
        result = check_value(self.path, force_stdlib=True)
        self.assertEqual(result["status"], "FAIL", result)
        self.assertEqual(result["metrics"]["alpha_coverage_pct"], 0)
        self.assertIn("alpha", " ".join(result["issues"]).lower())
        receipt = check_media_all(self.root, write_receipt=False)
        self.assertEqual(receipt["verdict"], "FAIL")
        self.assertEqual(receipt["viewport_pngs"], [])
        self.assertEqual(receipt["evidence_pngs"], [])

    def test_nearly_invisible_or_sparse_contrast_fails(self) -> None:
        for alpha, coverage in ((bytes([1]) * (320 * 180), 0.39), (bytes([255]) * (320 * 9) + bytes(320 * 171), 5.0)):
            with self.subTest(coverage=coverage):
                scene = bytearray(self.scene)
                scene[3::4] = alpha
                self.path.write_bytes(encode_png_rgba(320, 180, scene))
                result = check_value(self.path, force_stdlib=True)
                self.assertEqual(result["status"], "FAIL", result)
                self.assertEqual(result["metrics"]["alpha_coverage_pct"], coverage)

    def test_stride_aligned_sparse_pixels_do_not_inflate_coverage(self) -> None:
        # Only one opaque pixel per 3x3 block, exactly where a stride of three would sample.
        row = (self.light + bytes(8)) * 80 + (self.dark + bytes(8)) * 240
        self.path.write_bytes(encode_png_rgba(960, 540, (row + bytes(960 * 4 * 2)) * 180))
        for stdlib in (True, False):
            with self.subTest(stdlib=stdlib):
                result = check_value(self.path, force_stdlib=stdlib)
                self.assertEqual(result["status"], "FAIL", result)
                self.assertEqual(result["metrics"]["alpha_coverage_pct"], 11.11)

    def test_empty_color_sample_is_distinct_from_empty_image(self) -> None:
        # Only the sampled pixels are transparent. No value statistics can be inferred from them.
        row = (bytes(4) + self.dark * 2) * 320
        self.path.write_bytes(encode_png_rgba(960, 540, (row + self.dark * 1920) * 180))
        result = check_value(self.path, force_stdlib=True)
        self.assertEqual(result["status"], "NOT_ASSESSED", result)
        self.assertEqual(result["metrics"]["alpha_coverage_pct"], 88.89)
        self.assertEqual(result["metrics"]["sample_stride"], 3)
        receipt = check_media_all(self.root, write_receipt=False)
        self.assertEqual(receipt["verdict"], "NOT_ASSESSED")
        self.assertEqual(receipt["viewport_pngs"], [])
        self.assertEqual(receipt["evidence_pngs"], [])

    def test_transparent_pixels_neither_clip_nor_create_focal_contrast(self) -> None:
        hidden_white = bytes((255, 255, 255, 0)) * 160
        row = self.light * 40 + self.dark * 120 + hidden_white
        self.path.write_bytes(encode_png_rgba(320, 180, row * 180))
        result = check_value(self.path, force_stdlib=True)
        self.assertEqual(result["status"], "PASS", result)
        metrics = result["metrics"]
        self.assertEqual(metrics["alpha_coverage_pct"], 50)
        self.assertEqual(metrics["dominant_rgb_pct"], 75)
        self.assertEqual(metrics["clipped_highlight_pct"], 0)

        hidden_light = bytes((215, 200, 170, 0)) * 80
        self.path.write_bytes(encode_png_rgba(320, 180, (hidden_light + self.dark * 240) * 180))
        flat = check_value(self.path, force_stdlib=True)
        self.assertEqual(flat["status"], "FAIL", flat)
        self.assertEqual(flat["metrics"]["dominant_rgb_pct"], 100)
        self.assertEqual(flat["metrics"]["focal_luma_delta"], 0)

    def test_partial_opacity_weights_clipping_and_focal_contrast(self) -> None:
        # A third-opacity white stripe contributes 1/28 of the visible image.
        stripe = bytes((255, 255, 255, 85)) * 32
        row = self.light * 72 + self.dark * 216 + stripe
        self.path.write_bytes(encode_png_rgba(320, 180, row * 180))
        result = check_value(self.path, force_stdlib=True)
        self.assertEqual(result["status"], "PASS", result)
        self.assertEqual(result["metrics"]["clipped_highlight_pct"], 3.57)
        self.assertEqual(result["metrics"]["alpha_coverage_pct"], 93.33)

        # A barely visible stripe must not move the 95th percentile or a zone median.
        row = bytes((215, 200, 170, 1)) * 80 + (self.dark + bytes((25, 28, 44, 255))) * 120
        self.path.write_bytes(encode_png_rgba(320, 180, row * 180))
        flat = check_value(self.path, force_stdlib=True)
        self.assertEqual(flat["status"], "FAIL", flat)
        self.assertLess(flat["metrics"]["focal_luma_delta"], 0.01)

    def test_a_nearly_invisible_zone_cannot_supply_focal_contrast(self) -> None:
        dim_zone = bytes((215, 200, 170, 1)) * 107
        row = dim_zone + (self.dark + bytes((25, 28, 44, 255))) * 106 + self.dark
        self.path.write_bytes(encode_png_rgba(320, 180, row * 180))
        result = check_value(self.path, force_stdlib=True)
        self.assertEqual(result["status"], "FAIL", result)
        self.assertLess(result["metrics"]["focal_luma_delta"], 0.01)

    def test_unreconstructed_adam7_does_not_claim_measured_coverage(self) -> None:
        png = bytearray(encode_png_rgba(320, 180, self.scene))
        png[28] = 1
        png[29:33] = struct.pack(">I", zlib.crc32(png[12:29]))
        self.path.write_bytes(png)
        result = check_value(self.path, force_stdlib=True)
        self.assertEqual(result["status"], "NOT_ASSESSED", result)
        self.assertIn("Adam7", " ".join(result["issues"]))
        self.assertNotIn("alpha_coverage_pct", result["metrics"])

    def test_receipt_records_file_identity_without_authenticating_filenames(self) -> None:
        png = encode_png_rgba(320, 180, self.scene)
        names = {
            "bridge-capture-20261215_012345.png": "bridge_filename",
            "bridge-capture-20261215_012345_654321.png": "bridge_filename",
            "menu_capture.png": "viewport_filename",
            "shot.png": "unknown",
        }
        for name in names:
            (self.evidence / name).write_bytes(png)
        check_media_all(self.root)
        receipt = json.loads((self.root / ".ags/state/media-receipt.json").read_text(encoding="utf-8"))
        self.assertEqual(receipt["verdict"], "PASS")
        self.assertEqual(receipt["viewport_pngs"], sorted(f"production/qa/evidence/{name}" for name in names))
        for check in receipt["checks"]:
            with self.subTest(target=check["target"]):
                metrics = check["metrics"]
                self.assertEqual(metrics.get("evidence_source"), names[Path(check["target"]).name])
                self.assertIs(metrics.get("source_verified"), False)
                self.assertEqual(metrics["source_sha256"], hashlib.sha256(png).hexdigest())
                self.assertEqual(metrics["alpha_coverage_pct"], 100)
