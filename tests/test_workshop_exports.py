"""Exercise clean-3d on disk with a simulated Blender process."""

from __future__ import annotations

import ast
import json
import os
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ags import media_workshop as workshop
from ags._media_codecs import encode_png_rgba


def _glb(document: bytes, binary: bytes = b"") -> bytes:
    document += b" " * (-len(document) % 4)
    chunks = struct.pack("<I4s", len(document), b"JSON") + document
    if binary:
        chunks += struct.pack("<I4s", len(binary), b"BIN\0") + binary
    return struct.pack("<4sII", b"glTF", 2, len(chunks) + 12) + chunks


def _triangle(name: str) -> bytes:
    document = {
        "asset": {"version": "2.0"}, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": name}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
        "accessors": [{"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3",
                       "min": [0, 0, 0], "max": [1, 1, 0]}],
        "bufferViews": [{"buffer": 0, "byteLength": 36}], "buffers": [{"byteLength": 36}],
    }
    return _glb(json.dumps(document).encode(), struct.pack("<9f", 0, 0, 0, 1, 0, 0, 0, 1, 0))


class TestWorkshopExports(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.raw = self.root / "design" / "assets" / "raw"
        self.src = self.root / "model.glb"
        self.original = _triangle("original")
        self.src.write_bytes(self.original)
        self.cleaned = _triangle("cleaned")
        self.turntable = self.root / "production" / "qa" / "evidence" / "model_turntable.png"
        self.lod = self.root / "model_lod1.glb"

    def _export(self, produce, src="model.glb", dst=None):
        def blender(cmd, **kwargs):
            script = Path(cmd[cmd.index("--python") + 1]).read_text(encoding="utf-8")
            paths = next(line for line in script.splitlines() if line.startswith("IN_PATH,"))
            source, model, image = map(Path, ast.literal_eval(paths.partition("=")[2].strip()))
            self.staged = model
            code = produce(source, model, image)
            return subprocess.CompletedProcess(cmd, code or 0, "", "export failed" if code else "")

        tools = {"available": {"blender": True}, "paths": {"blender": "blender"}, "install_hints": {}}
        with (
            mock.patch.object(workshop, "detect_workshop_tools", return_value=tools),
            mock.patch.object(workshop.subprocess, "run", side_effect=blender),
        ):
            return workshop.clean_3d(src, dst, root=self.root)

    def test_current_input_and_backups_follow_path_and_full_contents(self) -> None:
        self.raw.mkdir(parents=True)
        legacy = self.raw / "room_raw.fbx"
        legacy.write_bytes(b"legacy")
        seen = []

        def export(source, model, image):
            seen.append((source, source.read_bytes()))
            model.write_bytes(self.cleaned)

        a, b = Path("a/room.fbx"), Path("b/room.fbx")
        versions = [(a, b"first"), (a, b"other"), (b, b"other"), (a, b"first")]
        backups = []
        for path, data in versions:
            (self.root / path).parent.mkdir(exist_ok=True)
            (self.root / path).write_bytes(data)
            result = self._export(export, path)
            self.assertEqual(result["status"], "PASS", result)
            self.assertEqual((self.root / path.with_suffix(".glb")).read_bytes(), self.cleaned)
            backups.append(Path(result["backup"]))
        self.assertEqual(seen, [(self.root / path, data) for path, data in versions])
        self.assertEqual(len(set(backups)), 3)
        self.assertEqual(backups[0], backups[-1])
        for backup, (_, data) in zip(backups, versions):
            self.assertTrue(backup.is_relative_to(self.raw))
            self.assertEqual(backup.read_bytes(), data)
        self.assertEqual(legacy.read_bytes(), b"legacy")

    def test_in_place_export_stages_then_publishes_model_lods_and_turntable(self) -> None:
        picture = encode_png_rgba(1, 1, bytearray([10, 20, 30, 255]))

        def export(source, model, image):
            self.assertEqual(source, self.src)
            self.assertNotEqual(model, self.src)
            self.assertEqual(model.suffix, ".glb")
            model.write_bytes(self.cleaned)
            for level in (1, 2):
                model.with_name(f"{model.stem}_lod{level}.glb").write_bytes(_triangle(str(level)))
            image.write_bytes(picture)
            self.assertEqual(self.src.read_bytes(), self.original)
            self.assertFalse(self.turntable.exists())

        result = self._export(export)
        self.assertEqual(result["status"], "PASS", result)
        self.assertEqual(Path(result["path"]), self.src)
        self.assertEqual(self.src.read_bytes(), self.cleaned)
        self.assertEqual(Path(result["backup"]).read_bytes(), self.original)
        self.assertEqual(Path(result["turntable"]), self.turntable)
        self.assertEqual(self.turntable.read_bytes(), picture)
        self.assertEqual(self.lod.read_bytes(), _triangle("1"))
        self.assertEqual((self.root / "model_lod2.glb").read_bytes(), _triangle("2"))
        self.assertFalse(self.staged.exists())

    def test_success_exit_with_missing_or_malformed_glb_keeps_existing_destination(self) -> None:
        out = self.root / "existing.glb"
        valid = self.cleaned
        bad_outputs = {
            "missing": None, "empty": b"", "garbage": b"not a model", "truncated": valid[:-4],
            "bad magic": b"JSON" + valid[4:],
            "wrong version": valid[:4] + struct.pack("<I", 1) + valid[8:],
            "no chunks": struct.pack("<4sII", b"glTF", 2, 12),
            "invalid JSON": _glb(b"{bad"), "missing asset": _glb(b"{}"),
            "wrong chunk": valid.replace(b"JSON", b"BIN\0", 1),
            "overrun": valid[:12] + struct.pack("<I", len(valid)) + valid[16:],
            "short binary": valid.replace(b'"byteLength": 36', b'"byteLength": 48'),
            "invalid buffer view": valid.replace(b'"byteLength": 36', b'"byteLength": 48', 1),
            "invalid buffers": _glb(b'{"asset":{"version":"2.0"}, "buffers":null}'),
            "bad BIN header": valid.replace(b"BIN\0", b"JSON"),
        }
        for label, payload in bad_outputs.items():
            with self.subTest(label=label):
                out.write_bytes(self.original)

                def export(source, model, image):
                    if payload is not None:
                        model.write_bytes(payload)

                result = self._export(export, dst=out)
                self.assertEqual(result["status"], "FAIL", result)
                self.assertEqual(out.read_bytes(), self.original)
                self.assertEqual(self.src.read_bytes(), self.original)
                self.assertFalse(self.staged.exists())

    def test_failure_after_writes_keeps_original_and_previous_sidecars(self) -> None:
        self.turntable.parent.mkdir(parents=True)
        for failure in ("nonzero", "timeout", "invalid LOD"):
            with self.subTest(failure=failure):
                self.src.write_bytes(self.original)
                self.turntable.write_bytes(b"old turntable")
                self.lod.write_bytes(b"old LOD")

                def export(source, model, image):
                    model.write_bytes(self.cleaned)
                    image.write_bytes(b"new turntable")
                    lod = b"invalid" if failure == "invalid LOD" else self.cleaned
                    model.with_name(f"{model.stem}_lod1.glb").write_bytes(lod)
                    if failure == "timeout":
                        raise subprocess.TimeoutExpired("blender", 180)
                    return 1 if failure == "nonzero" else 0

                result = self._export(export)
                self.assertEqual(result["status"], "FAIL", result)
                self.assertEqual(self.src.read_bytes(), self.original)
                self.assertEqual(self.turntable.read_bytes(), b"old turntable")
                self.assertEqual(self.lod.read_bytes(), b"old LOD")
                self.assertFalse(self.staged.exists())

    def test_source_edited_during_in_place_export_is_preserved(self) -> None:
        edited = _triangle("edited")

        def export(source, model, image):
            model.write_bytes(self.cleaned)
            self.src.write_bytes(edited)

        result = self._export(export)
        self.assertEqual(result["status"], "FAIL", result)
        self.assertEqual(self.src.read_bytes(), edited)

    def test_destination_edited_during_export_is_preserved(self) -> None:
        out = self.root / "publish.glb"
        out.write_bytes(self.original)

        def export(source, model, image):
            model.write_bytes(self.cleaned)
            out.write_bytes(b"manual edit")

        result = self._export(export, dst=out)
        self.assertEqual(result["status"], "FAIL", result)
        self.assertEqual(out.read_bytes(), b"manual edit")

    def test_failed_atomic_model_replace_restores_sidecars(self) -> None:
        self.lod.write_bytes(b"previous LOD")
        replace = os.replace

        def export(source, model, image):
            model.write_bytes(self.cleaned)
            image.write_bytes(b"turntable")
            model.with_name(f"{model.stem}_lod1.glb").write_bytes(self.cleaned)

        def fail_model_replace(source, target):
            if Path(target) == self.src:
                raise PermissionError("model locked")
            return replace(source, target)

        with mock.patch.object(os, "replace", side_effect=fail_model_replace):
            result = self._export(export)
        self.assertEqual(result["status"], "FAIL", result)
        self.assertIn("model locked", result["error"])
        self.assertEqual(self.src.read_bytes(), self.original)
        self.assertEqual(self.lod.read_bytes(), b"previous LOD")
        self.assertFalse(self.turntable.exists())

    def test_edited_raw_backup_is_never_overwritten_or_used_for_in_place_cleanup(self) -> None:
        def export(source, model, image):
            model.write_bytes(self.cleaned)

        result = self._export(export, dst="separate.glb")
        self.assertEqual(result["status"], "PASS", result)
        backup = Path(result["backup"])
        backup.write_bytes(b"user changed this file")
        result = self._export(export)
        self.assertEqual(result["status"], "FAIL", result)
        self.assertEqual(backup.read_bytes(), b"user changed this file")
        self.assertEqual(self.src.read_bytes(), self.original)

    def test_missing_tool_leaves_original_and_destination_untouched(self) -> None:
        out = self.root / "existing.glb"
        out.write_bytes(b"previous")
        result = workshop.clean_3d(self.src, out, root=self.root, force_missing=True)
        self.assertEqual(result["status"], "TOOL_MISSING")
        self.assertEqual(self.src.read_bytes(), self.original)
        self.assertEqual(out.read_bytes(), b"previous")
        self.assertFalse(self.raw.exists())
