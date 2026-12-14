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


def _triangle(name: str, *, stride=None, offset=0) -> bytes:
    document = {
        "asset": {"version": "2.0"}, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": name}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
        "accessors": [{"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3",
                       "min": [0, 0, 0], "max": [1, 1, 0]}],
        "bufferViews": [{"buffer": 0, "byteLength": 36}], "buffers": [{"byteLength": 36}],
    }
    if offset:
        document["accessors"][0]["byteOffset"] = offset
    if stride is not None:
        document["bufferViews"][0]["byteStride"] = stride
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
        self.picture = encode_png_rgba(1, 1, bytearray([10, 20, 30, 255]))
        self.lod = self.root / "model_lod1.glb"
        self.lod2 = self.root / "model_lod2.glb"

    def _write_export(self, source, model, image):
        model.write_bytes(self.cleaned)
        for level in (1, 2):
            model.with_name(f"{model.stem}_lod{level}.glb").write_bytes(_triangle(str(level)))
        image.write_bytes(self.picture)

    def _export(self, produce, src="model.glb", dst=None, make_lods=True):
        def blender(cmd, **kwargs):
            script = Path(cmd[cmd.index("--python") + 1]).read_text(encoding="utf-8")
            paths = next(line for line in script.splitlines() if line.startswith("IN_PATH,"))
            source, model, image = map(Path, ast.literal_eval(paths.partition("=")[2].strip()))
            self.staged, self.staged_image = model, image
            code = produce(source, model, image)
            return subprocess.CompletedProcess(cmd, code or 0, "", "export failed" if code else "")

        tools = {"available": {"blender": True}, "paths": {"blender": "blender"}, "install_hints": {}}
        with (
            mock.patch.object(workshop, "detect_workshop_tools", return_value=tools),
            mock.patch.object(workshop.subprocess, "run", side_effect=blender),
        ):
            return workshop.clean_3d(src, dst, root=self.root, make_lods=make_lods)

    def test_current_input_and_backups_follow_path_and_full_contents(self) -> None:
        self.raw.mkdir(parents=True)
        legacy = self.raw / "room_raw.fbx"
        legacy.write_bytes(b"legacy")
        seen = []

        def export(source, model, image):
            seen.append((source, source.read_bytes()))
            self._write_export(source, model, image)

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
        def export(source, model, image):
            self.assertEqual(source, self.src)
            self.assertNotEqual(model, self.src)
            self.assertEqual(model.suffix, ".glb")
            self._write_export(source, model, image)
            self.assertEqual(self.src.read_bytes(), self.original)
            self.assertFalse(self.turntable.exists())

        result = self._export(export)
        self.assertEqual(result["status"], "PASS", result)
        self.assertEqual(Path(result["path"]), self.src)
        self.assertEqual(self.src.read_bytes(), self.cleaned)
        self.assertEqual(Path(result["backup"]).read_bytes(), self.original)
        self.assertEqual(Path(result["turntable"]), self.turntable)
        self.assertEqual(self.turntable.read_bytes(), self.picture)
        self.assertEqual(self.lod.read_bytes(), _triangle("1"))
        self.assertEqual(self.lod2.read_bytes(), _triangle("2"))
        self.assertFalse(self.staged.exists())

    def test_lods_disabled_preserves_existing_lod(self) -> None:
        self.lod.write_bytes(self.original)

        def export(source, model, image):
            model.write_bytes(self.cleaned)
            image.write_bytes(self.picture)

        result = self._export(export, make_lods=False)
        self.assertEqual(result["status"], "PASS", result)
        self.assertEqual(self.lod.read_bytes(), self.original)
        self.assertFalse(self.lod2.exists())
        self.assertEqual(self.turntable.read_bytes(), self.picture)

    def test_binary_export_refuses_gltf_destination(self) -> None:
        out = self.root / "model.gltf"
        out.write_bytes(b'{"asset":{"version":"2.0"}}')
        result = self._export(self._write_export, dst=out)
        self.assertEqual(result["status"], "FAIL", result)
        self.assertIn(".glb", result["error"])
        self.assertEqual(out.read_bytes(), b'{"asset":{"version":"2.0"}}')
        self.assertFalse(self.lod.exists())

    def test_success_exit_with_missing_or_malformed_glb_keeps_existing_destination(self) -> None:
        out = self.root / "existing.glb"
        valid = self.cleaned
        bad_outputs = {
            "missing": None, "empty": b"", "garbage": b"not a model", "truncated": valid[:-4],
            "bad magic": b"JSON" + valid[4:],
            "wrong version": valid[:4] + struct.pack("<I", 1) + valid[8:],
            "no chunks": struct.pack("<4sII", b"glTF", 2, 12),
            "invalid JSON": _glb(b"{bad"), "missing asset": _glb(b"{}"),
            "meshless": _glb(b'{"asset":{"version":"2.0"}}'),
            "no meshes": valid.replace(b'"meshes"', b'"extras"'),
            "missing positions": valid.replace(b'"POSITION"', b'"TANGENTS"'),
            "bad accessor index": valid.replace(b'"POSITION": 0', b'"POSITION": 1'),
            "position overrun": valid.replace(b'"count": 3', b'"count": 9'),
            "position offset overrun": _triangle("offset", offset=4),
            "position stride overrun": _triangle("stride", stride=16),
            "invalid position type": valid.replace(b'"VEC3"', b'"VEC2"'),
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
                    self._write_export(source, model, image)
                    if payload is None:
                        model.unlink()
                    else:
                        model.write_bytes(payload)

                result = self._export(export, dst=out)
                self.assertEqual(result["status"], "FAIL", result)
                self.assertEqual(out.read_bytes(), self.original)
                self.assertEqual(self.src.read_bytes(), self.original)
                self.assertFalse(self.staged.exists())

    def test_missing_or_invalid_sidecars_leave_previous_set_intact(self) -> None:
        self.turntable.parent.mkdir(parents=True)
        previous = {self.src: self.original, self.lod: self.original, self.lod2: self.original,
                    self.turntable: encode_png_rgba(1, 1, b"\xff\xff\xff\xff")}
        for target, payload in (
            (self.lod, None), (self.lod2, None), (self.lod2, b""),
            (self.lod2, self.cleaned.replace(b'"count": 3', b'"count": 9')),
            (self.turntable, None), (self.turntable, b""), (self.turntable, b"invalid PNG"),
            (self.turntable, self.picture[:-12]), (self.turntable, self.picture.replace(b"IDAT", b"JUNK")),
            (self.turntable, self.picture[:42] + b"\0\0\0" + self.picture[45:]),
        ):
            with self.subTest(target=target.name, size=len(payload) if payload is not None else None):
                for path, data in previous.items():
                    path.write_bytes(data)

                def export(source, model, image):
                    self._write_export(source, model, image)
                    staged = image if target == self.turntable else model.with_name(target.name)
                    if payload is None:
                        staged.unlink()
                    else:
                        staged.write_bytes(payload)

                result = self._export(export)
                self.assertEqual(result["status"], "FAIL", result)
                for path, data in previous.items():
                    self.assertEqual(path.read_bytes(), data)

    def test_failure_after_writes_keeps_original_and_previous_sidecars(self) -> None:
        self.turntable.parent.mkdir(parents=True)
        for failure in ("nonzero", "timeout", "invalid LOD"):
            with self.subTest(failure=failure):
                self.src.write_bytes(self.original)
                self.turntable.write_bytes(b"old turntable")
                self.lod.write_bytes(b"old LOD")

                def export(source, model, image):
                    self._write_export(source, model, image)
                    if failure == "invalid LOD":
                        model.with_name(self.lod.name).write_bytes(b"invalid")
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
            self._write_export(source, model, image)
            self.src.write_bytes(edited)

        result = self._export(export)
        self.assertEqual(result["status"], "FAIL", result)
        self.assertEqual(self.src.read_bytes(), edited)

    def test_same_size_and_timestamp_edit_during_export_is_preserved(self) -> None:
        out = self.root / "publish.glb"
        lod = out.with_name("publish_lod1.glb")
        for target in (out, lod):
            with self.subTest(target=target.name):
                out.write_bytes(self.original)
                lod.write_bytes(self.original)
                stat = target.stat()
                edit = self.original.replace(b"original", b"revision")

                def export(source, model, image):
                    self._write_export(source, model, image)
                    target.write_bytes(edit)
                    os.utime(target, ns=(stat.st_atime_ns, stat.st_mtime_ns))

                result = self._export(export, dst=out)
                self.assertEqual(result["status"], "FAIL", result)
                self.assertEqual(target.read_bytes(), edit)
                self.assertEqual(out.read_bytes(), edit if target == out else self.original)

    def test_lost_or_edited_backup_blocks_in_place_publication(self) -> None:
        for remove in (True, False):
            with self.subTest(remove=remove):
                self.src.write_bytes(self.original)

                def export(source, model, image):
                    self._write_export(source, model, image)
                    backup = next(self.raw.glob("*_raw.glb"))
                    if remove:
                        backup.unlink()
                    else:
                        backup.write_bytes(b"edited backup")

                result = self._export(export)
                self.assertEqual(result["status"], "FAIL", result)
                self.assertEqual(self.src.read_bytes(), self.original)
                self.assertFalse(self.lod.exists())
                self.assertFalse(self.turntable.exists())

    def test_edit_after_lods_blocks_final_publish_and_restores_sidecars(self) -> None:
        replace = os.replace
        for edit in ("source", "destination", "backup", "staged model", "staged image", "published LOD"):
            with self.subTest(edit=edit):
                out = self.root / "published" / self.src.name
                out.parent.mkdir(exist_ok=True)
                out.write_bytes(self.original)
                self.src.write_bytes(self.original)
                lod = out.with_name(self.lod.name)
                lod.write_bytes(self.original)

                def edit_after_lods(source, target):
                    replace(source, target)
                    if target == out.with_name(self.lod2.name):
                        if edit == "backup":
                            next(self.raw.glob("*_raw.glb")).unlink()
                        elif edit == "staged model":
                            self.staged.write_bytes(b"")
                        elif edit == "staged image":
                            self.staged_image.write_bytes(b"")
                        elif edit == "published LOD":
                            lod.write_bytes(b"late edit")
                        else:
                            (self.src if edit == "source" else out).write_bytes(b"late edit")

                with mock.patch.object(os, "replace", side_effect=edit_after_lods):
                    result = self._export(self._write_export, dst=out)
                self.assertEqual(result["status"], "FAIL", result)
                self.assertEqual(self.src.read_bytes(), b"late edit" if edit == "source" else self.original)
                self.assertEqual(out.read_bytes(), b"late edit" if edit == "destination" else self.original)
                self.assertEqual(lod.read_bytes(), b"late edit" if edit == "published LOD" else self.original)
                self.assertFalse(out.with_name(self.lod2.name).exists())
                self.assertFalse(self.turntable.exists())

    def test_failed_atomic_model_replace_restores_sidecars(self) -> None:
        self.lod.write_bytes(b"previous LOD")
        replace = os.replace

        def fail_model_replace(source, target):
            if Path(target) == self.src:
                raise PermissionError("model locked")
            return replace(source, target)

        with mock.patch.object(os, "replace", side_effect=fail_model_replace):
            result = self._export(self._write_export)
        self.assertEqual(result["status"], "FAIL", result)
        self.assertIn("model locked", result["error"])
        self.assertEqual(self.src.read_bytes(), self.original)
        self.assertEqual(self.lod.read_bytes(), b"previous LOD")
        self.assertFalse(self.turntable.exists())

    def test_failed_rollback_keeps_and_reports_only_copy_of_previous_lod(self) -> None:
        old = _triangle("old LOD")
        self.lod.write_bytes(old)
        replace = os.replace

        def lock_model_and_new_lod(source, target):
            if target == self.src:
                raise PermissionError("model locked")
            if target == self.lod and self.lod.read_bytes() != old:
                raise PermissionError("LOD locked")
            replace(source, target)

        with mock.patch.object(os, "replace", side_effect=lock_model_and_new_lod):
            result = self._export(self._write_export)
        self.assertEqual(result["status"], "FAIL", result)
        self.assertEqual(self.src.read_bytes(), self.original)
        self.assertEqual(self.lod.read_bytes(), _triangle("1"))
        self.assertFalse(self.lod2.exists())
        self.assertFalse(self.turntable.exists())
        saved = [p for p in self.root.rglob("*") if p.is_file() and p.read_bytes() == old]
        self.assertEqual(len(saved), 1, result)
        self.assertIn(saved[0].as_posix(), result["error"].replace("\\", "/"))
        self.assertIn("model locked", result["error"])
        self.assertIn("LOD locked", result["error"])

    def test_edited_raw_backup_is_never_overwritten_or_used_for_in_place_cleanup(self) -> None:
        result = self._export(self._write_export, dst="separate.glb")
        self.assertEqual(result["status"], "PASS", result)
        backup = Path(result["backup"])
        backup.write_bytes(b"user changed this file")
        result = self._export(self._write_export)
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
