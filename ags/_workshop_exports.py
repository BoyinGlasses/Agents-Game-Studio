"""Archive source revisions and publish validated Blender exports."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import tempfile
import zlib
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from ags._media_codecs import PNG_SIG

_HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
_FFMPEG_DUR_RE = re.compile(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)")
_FFMPEG_MAX_VOL_RE = re.compile(r"max_volume:\s*(-?\d+(?:\.\d+)?)\s*dB")


def probe_audio_ffmpeg_stats(
    src: Path, ffmpeg_path: str, runner: Any = subprocess.run,
) -> tuple[float | None, float | None]:
    """Probe `(duration_ms, peak_dbfs)` in one `ffmpeg -af volumedetect` pass."""
    try:
        proc = runner(
            [ffmpeg_path, "-nostdin", "-i", str(src), "-af", "volumedetect", "-f", "null", "-"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, check=False,
        )
        text = f"{proc.stderr or ''}\n{proc.stdout or ''}"
        dur_ms: float | None = None
        if m_dur := _FFMPEG_DUR_RE.search(text):
            sec = int(m_dur.group(1)) * 3600.0 + int(m_dur.group(2)) * 60.0 + float(m_dur.group(3))
            if sec > 0.0:
                dur_ms = sec * 1000.0
        peak_db: float | None = None
        if m_pk := _FFMPEG_MAX_VOL_RE.search(text):
            peak_db = float(m_pk.group(1))
        return dur_ms, peak_db
    except (OSError, subprocess.SubprocessError, ValueError):
        return None, None


def probe_audio_duration_ms(
    src: Path, ffmpeg_path: str, ffprobe_path: str | None = None, runner: Any = subprocess.run,
) -> tuple[float | None, float | None, bool]:
    """Probe duration via `ffprobe` (or `ffmpeg` fallback), returning `(dur_ms, peak_dbfs, ran_ffmpeg)`."""
    if ffprobe_path:
        try:
            proc = runner(
                [ffprobe_path, "-v", "error", "-show_entries", "format=duration:stream=duration", "-of", "json", str(src)],
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15, check=False,
            )
            raw_out = (proc.stdout or "").strip()
            if proc.returncode == 0 and raw_out:
                if raw_out.startswith("{"):
                    data = json.loads(raw_out)
                    cand = (data.get("format") or {}).get("duration") if isinstance(data, dict) else None
                    if cand is None and isinstance(data, dict):
                        streams = data.get("streams") or []
                        cand = next((s.get("duration") for s in streams if isinstance(s, dict) and s.get("duration") is not None), None)
                else:
                    cand = raw_out.splitlines()[0].strip()
                if cand is not None:
                    sec = float(cand)
                    if sec > 0.0:
                        return sec * 1000.0, None, False
        except (OSError, subprocess.SubprocessError, ValueError, TypeError):
            pass
    dur_ms, peak_db = probe_audio_ffmpeg_stats(src, ffmpeg_path, runner=runner)
    return dur_ms, peak_db, True


def _first_valid_hex(val: Any) -> str | None:
    if isinstance(val, str):
        s = val.strip()
        return s if _HEX_COLOR_RE.fullmatch(s) else None
    if isinstance(val, (list, tuple)):
        for item in val:
            if (found := _first_valid_hex(item)) is not None:
                return found
    elif isinstance(val, dict):
        for item in val.values():
            if (found := _first_valid_hex(item)) is not None:
                return found
    return None


def resolve_palette_hex(pal: dict[str, Any], keys: tuple[str, ...], default: str) -> str:
    """Coerce palette entry (`list`, `str`, or `dict`) to a validated SVG hex color or `default`."""
    for key in keys:
        if (found := _first_valid_hex(pal.get(key))) is not None:
            return found
    return default


def _digest(path: Path) -> bytes:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while block := stream.read(1024 * 1024):
            digest.update(block)
    return digest.digest()


def _archive(src: Path, raw_dir: Path) -> tuple[Path, bytes]:
    content = _digest(src)
    key = hashlib.sha256(os.fsencode(os.path.normcase(src.resolve())) + content).hexdigest()
    raw_dir.mkdir(parents=True, exist_ok=True)
    backup = raw_dir / f"{src.stem}_{key}_raw{src.suffix}"
    if backup.exists():
        if backup.is_symlink() or _digest(backup) != content:
            raise ValueError(f"Raw backup differs from the source: {backup}")
    else:
        target = backup.open("xb")
        try:
            with target, src.open("rb") as source:
                shutil.copyfileobj(source, target)
            if _digest(backup) != content:
                raise ValueError(f"Source changed while creating the backup: {src}")
        except (OSError, ValueError):
            backup.unlink(missing_ok=True)
            raise
    return backup, content


def _validate_meshes(document: dict, path: Path) -> None:
    """Check Blender's uncompressed positions and indices against their buffer views."""
    def objects(parent: dict, key: str) -> list:
        items = parent.get(key)
        if not isinstance(items, list) or not items or not all(isinstance(item, dict) for item in items):
            raise ValueError(f"Missing or invalid GLB {key}: {path.name}")
        return items

    def lookup(items: list, index: int) -> dict:
        if type(index) is not int or not 0 <= index < len(items):
            raise ValueError(f"Invalid GLB mesh reference: {path.name}")
        return items[index]

    accessors = objects(document, "accessors")

    def check_accessor(index: int, *, indices: bool = False) -> None:
        accessor = lookup(accessors, index)
        view = lookup(document["bufferViews"], accessor.get("bufferView"))
        component = accessor.get("componentType")
        sizes = {5121: 1, 5123: 2, 5125: 4} if indices else {5126: 12}
        if type(component) is not int or component not in sizes or accessor.get("type") != ("SCALAR" if indices else "VEC3"):
            raise ValueError(f"Invalid GLB mesh accessor type: {path.name}")
        width = sizes[component]
        count, offset = accessor.get("count"), accessor.get("byteOffset", 0)
        stride = view.get("byteStride", width)
        if (type(count) is not int or count <= 0 or type(offset) is not int or offset < 0
                or type(stride) is not int or not width <= stride <= 252
                or offset + (count - 1) * stride + width > view["byteLength"]):
            raise ValueError(f"Invalid GLB mesh accessor bounds: {path.name}")

    for mesh in objects(document, "meshes"):
        for primitive in objects(mesh, "primitives"):
            attrs = primitive.get("attributes")
            if not isinstance(attrs, dict) or "POSITION" not in attrs:
                raise ValueError(f"Missing GLB mesh positions: {path.name}")
            check_accessor(attrs["POSITION"])
            if "indices" in primitive:
                check_accessor(primitive["indices"], indices=True)


def _validate_glb(path: Path) -> None:
    """Check Blender's GLB 2.0 JSON and embedded BIN chunk without loading mesh data."""
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected output not created: {path.name}")
    size = path.stat().st_size
    with path.open("rb") as stream:
        header = stream.read(20)
        if len(header) != 20:
            raise ValueError(f"Truncated GLB header: {path.name}")
        magic, version, declared, length, kind = struct.unpack("<4sIII4s", header)
        if magic != b"glTF" or version != 2 or declared != size or size % 4:
            raise ValueError(f"Invalid GLB header: {path.name}")
        if kind != b"JSON" or not length or length % 4 or length > size - 20:
            raise ValueError(f"Invalid GLB JSON chunk: {path.name}")
        document = json.loads(stream.read(length).decode("utf-8"))
        asset = document.get("asset") if isinstance(document, dict) else None
        if not isinstance(asset, dict) or asset.get("version") != "2.0":
            raise ValueError(f"Expected a glTF 2.0 asset: {path.name}")
        remaining = size - stream.tell()
        buffers = document.get("buffers")
        if not isinstance(buffers, list) or len(buffers) != 1 or not isinstance(buffers[0], dict):
            raise ValueError(f"Invalid GLB buffers: {path.name}")
        length = buffers[0].get("byteLength")
        if type(length) is not int or length <= 0 or "uri" in buffers[0] or not 0 <= remaining - 8 - length <= 3:
            raise ValueError(f"Invalid GLB buffer length: {path.name}")
        if stream.read(8) != struct.pack("<I4s", remaining - 8, b"BIN\0"):
            raise ValueError(f"Invalid GLB binary chunk: {path.name}")
        views = document.get("bufferViews")
        if not isinstance(views, list) or not views:
            raise ValueError(f"Invalid GLB buffer views: {path.name}")
        for view in views:
            if not isinstance(view, dict) or type(view.get("buffer")) is not int or view["buffer"] != 0:
                raise ValueError(f"Invalid GLB buffer reference: {path.name}")
            offset, count = view.get("byteOffset", 0), view.get("byteLength")
            if type(offset) is not int or type(count) is not int or offset < 0 or count <= 0 or offset + count > length:
                raise ValueError(f"Invalid GLB buffer view bounds: {path.name}")
        _validate_meshes(document, path)


def _validate_turntable(path: Path) -> None:
    """Require a complete, non-interlaced RGB or RGBA PNG from Blender's 512px canvas."""
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected output not created: {path.name}")
    data = path.read_bytes()
    invalid = f"Invalid turntable PNG: {path.name}"
    if len(data) < 33 or not data.startswith(PNG_SIG + b"\0\0\0\rIHDR"):
        raise ValueError(invalid)
    w, h, depth, color, compression, filtering, interlace = struct.unpack_from(">IIBBBBB", data, 16)
    if not (0 < w <= 512 and 0 < h <= 512 and depth in (8, 16) and color in (2, 6)) or compression or filtering or interlace:
        raise ValueError(invalid)
    pos, compressed = 8, bytearray()
    while pos + 12 <= len(data):
        length, kind = struct.unpack_from(">I4s", data, pos)
        end = pos + 8 + length
        if end + 4 > len(data) or zlib.crc32(data[pos + 4:end]) != struct.unpack_from(">I", data, end)[0]:
            raise ValueError(invalid)
        if kind == b"IDAT":
            compressed.extend(data[pos + 8:end])
        if kind == b"IEND" and length == 0 and end + 4 == len(data):
            break
        pos = end + 4
    else:
        raise ValueError(invalid)
    stride = 1 + w * (4 if color == 6 else 3) * (depth // 8)
    decoder = zlib.decompressobj()
    try:
        pixels = decoder.decompress(compressed, h * stride + 1)
    except zlib.error as exc:
        raise ValueError(invalid) from exc
    if not decoder.eof or decoder.unused_data or len(pixels) != h * stride or max(pixels[::stride]) > 4:
        raise ValueError(invalid)


def _revision(path: Path) -> tuple[int, int, int, bytes] | None:
    if path.is_symlink():
        raise ValueError(f"Conflicting export path: {path}")
    try:
        stat = path.stat()
    except FileNotFoundError:
        return None
    return stat.st_ino, stat.st_size, stat.st_mtime_ns, _digest(path)


@contextmanager
def _publish_sidecars(sidecars: list[tuple[Path, Path]], before: dict) -> Iterator[None]:
    previous, published = {}, {}
    validated = {staged: _revision(staged) for staged, _ in sidecars}
    for staged in validated:
        if staged.suffix == ".glb":
            _validate_glb(staged)
        else:
            _validate_turntable(staged)
    try:
        for staged, path in sidecars:
            if before[path] is not None:
                # Recovery copies must survive automatic cleanup of Blender's staging directories.
                with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".previous", delete=False) as tmp:
                    previous[path] = Path(tmp.name)
                shutil.copy2(path, previous[path])
                if _digest(previous[path]) != before[path][-1]:
                    raise ValueError(f"Sidecar changed during backup: {path}")
            if _revision(staged) != validated[staged]:
                raise ValueError(f"Staged output changed during export: {staged.name}")
            if _revision(path) != before[path]:
                raise ValueError(f"Destination changed during export: {path}")
            os.replace(staged, path)
            published[path] = validated[staged]
        for path, revision in published.items():
            if _revision(path) != revision:
                raise ValueError(f"Sidecar changed after publication: {path}")
        yield
    except BaseException as error:
        failures = []
        for path, revision in reversed(published.items()):
            try:
                if _revision(path) != revision:
                    raise ValueError("Sidecar changed after publication")
                if path in previous:
                    os.replace(previous[path], path)
                else:
                    path.unlink(missing_ok=True)
            except (OSError, ValueError) as exc:
                recovery = previous.pop(path, None)
                failures.append(f"{path}: {exc}" + (f" (recover from {recovery})" if recovery else ""))
        if failures:
            raise OSError(f"{error}; rollback failed: {'; '.join(failures)}") from error
        raise
    finally:
        for saved in previous.values():
            saved.unlink(missing_ok=True)


@contextmanager
def staged_3d_export(
    src: Path, dst: Path, turntable: Path, raw_dir: Path, make_lods: bool = True,
) -> Iterator[tuple[Path, Path, Path]]:
    """Stage each output on its destination volume. Publish the primary model last."""
    if dst.suffix.lower() != ".glb":
        raise ValueError(f"Blender output requires a .glb destination: {dst}")
    backup, content = _archive(src, raw_dir)
    dst.parent.mkdir(parents=True, exist_ok=True)
    turntable.parent.mkdir(parents=True, exist_ok=True)
    lods = [dst.with_name(f"{dst.stem}_lod{level}.glb") for level in (1, 2)] if make_lods else []
    before = {path: _revision(path) for path in (dst, turntable, *lods)}

    def check_model() -> None:
        if backup.is_symlink() or not backup.is_file() or _digest(backup) != content:
            raise ValueError(f"Raw backup changed during export: {backup}")
        current = _revision(dst)
        if dst.resolve() == backup.resolve() or current != before[dst]:
            raise ValueError(f"Conflicting or changed destination: {dst}")
        source_digest = current[-1] if src == dst and current else _digest(src)
        if source_digest != content:
            raise ValueError(f"Source changed during export: {src}")

    with tempfile.TemporaryDirectory(dir=dst.parent) as models, tempfile.TemporaryDirectory(dir=turntable.parent) as images:
        model = Path(models) / f"{dst.stem}.glb"
        image = Path(images) / turntable.name
        yield backup, model, image

        validated_model = _revision(model)
        _validate_glb(model)
        if model.with_name(model.name + ".armature").is_file():
            lods = []
        sidecars = [(model.parent / lod.name, lod) for lod in lods]
        sidecars.append((image, turntable))
        for _, path in sidecars:
            if path.resolve() in (src.resolve(), backup.resolve()):
                raise ValueError(f"Conflicting export path: {path}")
        check_model()
        with _publish_sidecars(sidecars, before):
            if _revision(model) != validated_model:
                raise ValueError(f"Staged model changed during export: {model.name}")
            check_model()
            os.replace(model, dst)


def build_clean_3d_bpy_script(
    in_path: Path, out_path: Path, turntable_path: Path, max_tris: int = 3000,
    pivot_rule: str = "bottom_center", make_lods: bool = True,
) -> str:
    """Build Blender 3.6 LTS & 4.x LTS headless `bpy` script preserving UV0 & Armature, plus LODs + turntable."""
    return (
        "import bpy, math, mathutils, os, tempfile\n"
        f"IN_PATH, OUT_PATH, TURNTABLE_PATH = {str(in_path)!r}, {str(out_path)!r}, {str(turntable_path)!r}\n"
        f"MAX_TRIS, PIVOT_RULE, MAKE_LODS = {int(max_tris)}, {pivot_rule!r}, {bool(make_lods)!r}\n"
        "bpy.ops.wm.read_factory_settings(use_empty=True)\n"
        "bpy.ops.import_scene.fbx(filepath=IN_PATH) if IN_PATH.lower().endswith('.fbx') else bpy.ops.import_scene.gltf(filepath=IN_PATH)\n"
        "meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']\n"
        "if not meshes: raise RuntimeError('No meshes imported')\n"
        "has_armature = any(o.type == 'ARMATURE' for o in bpy.context.scene.objects)\n"
        "for obj in meshes:\n"
        "    bpy.ops.object.select_all(action='DESELECT')\n"
        "    bpy.context.view_layer.objects.active = obj; obj.select_set(True)\n"
        "    has_base_tex = any(getattr(n, 'type', '') == 'TEX_IMAGE' for m in obj.data.materials if m and m.use_nodes for n in m.node_tree.nodes)\n"
        "    if not has_armature:\n"
        "        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')\n"
        "        bpy.ops.mesh.remove_doubles(threshold=0.0001); bpy.ops.mesh.normals_make_consistent(inside=False)\n"
        "        bpy.ops.object.mode_set(mode='OBJECT')\n"
        "        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)\n"
        "        tris = sum(max(1, len(p.vertices) - 2) for p in obj.data.polygons)\n"
        "        if tris > MAX_TRIS:\n"
        "            mod = obj.modifiers.new('AGS_Decimate', 'DECIMATE')\n"
        "            mod.ratio = max(0.05, MAX_TRIS / float(tris)); mod.delimit = {'UV', 'MATERIAL', 'SEAM'}\n"
        "            bpy.ops.object.modifier_apply(modifier=mod.name)\n"
        "        if not obj.data.uv_layers and not has_base_tex:\n"
        "            bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15); bpy.ops.object.mode_set(mode='OBJECT')\n"
        "        if len(obj.data.uv_layers) < 2: obj.data.uv_layers.new(name='TEXCOORD_1')\n"
        "    if bpy.app.version >= (4, 1, 0): bpy.ops.object.shade_smooth_by_angle(angle=0.523599)\n"
        "    else: obj.data.use_auto_smooth = True; obj.data.auto_smooth_angle = 0.523599\n"
        "if meshes and not has_armature and PIVOT_RULE == 'bottom_center':\n"
        "    bpy.context.view_layer.update()\n    all_bb = [o.matrix_world @ mathutils.Vector(c) for o in meshes for c in o.bound_box]\n"
        "    dx, dy, dz = -0.5 * (min(v.x for v in all_bb) + max(v.x for v in all_bb)), -0.5 * (min(v.y for v in all_bb) + max(v.y for v in all_bb)), -min(v.z for v in all_bb)\n"
        "    roots = []\n    for o in meshes:\n        r = o\n        while r.parent: r = r.parent\n        if r not in roots: roots.append(r)\n"
        "    for r in roots:\n        r.matrix_world = mathutils.Matrix.Translation((dx, dy, dz)) @ r.matrix_world\n    bpy.context.view_layer.update()\n    for r in roots:\n        if r.type == 'MESH' and not r.children:\n            bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = r; r.select_set(True); bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)\n"
        "rna_props = {p.identifier for p in bpy.ops.export_scene.gltf.get_rna_type().properties}\n"
        "def _export_glb(fp):\n"
        "    kw = {'filepath': fp, 'export_format': 'GLB'}\n"
        "    if 'export_tangents' in rna_props: kw['export_tangents'] = True\n"
        "    bpy.ops.export_scene.gltf(**kw)\n"
        "_export_glb(OUT_PATH)\n"
        "sc = bpy.context.scene; cam_d = bpy.data.cameras.new('AGS_Cam'); cam_d.type = 'ORTHO'\n"
        "cam = bpy.data.objects.new('AGS_Cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam\n"
        "sun = bpy.data.objects.new('AGS_Sun', bpy.data.lights.new('AGS_Sun', type='SUN')); sun.data.energy = 3.0; sun.rotation_euler = (0.7, 0.2, 0.6); sc.collection.objects.link(sun)\n"
        "pts = [o.matrix_world @ mathutils.Vector(c) for o in meshes for c in o.bound_box] or [mathutils.Vector((0, 0, 0)), mathutils.Vector((1, 1, 1))]\n"
        "ctr = sum(pts, mathutils.Vector()) / len(pts); span = max(0.5, max((p - ctr).length for p in pts) * 2.4); cam_d.ortho_scale = span\n"
        "sc.world = sc.world or bpy.data.worlds.new('AGS_W'); sc.world.color = (0.12, 0.13, 0.16); sc.render.image_settings.file_format = 'PNG'; sc.render.resolution_x = sc.render.resolution_y = 256\n"
        "try:\n    sc.render.engine = 'CYCLES'\n    if hasattr(sc, 'cycles'): sc.cycles.device = 'CPU'; sc.cycles.samples = 16\nexcept Exception: pass\n"
        "tiles = []\n"
        "views = [(math.radians(a), math.radians(15)) for a in (0, 90, 180, 270)] + [(0.0, math.radians(89))]\n"
        "with tempfile.TemporaryDirectory() as td:\n"
        "    for vi, (yaw, pitch) in enumerate(views):\n"
        "        cam.location = ctr + mathutils.Vector((math.sin(yaw)*math.cos(pitch), -math.cos(yaw)*math.cos(pitch), math.sin(pitch))) * span\n"
        "        cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()\n"
        "        fp = os.path.join(td, f'v{vi}.png'); sc.render.filepath = fp; bpy.ops.render.render(write_still=True)\n"
        "        im = bpy.data.images.load(fp); tiles.append(list(im.pixels[:])); bpy.data.images.remove(im)\n"
        "out_im = bpy.data.images.new('AGS_TT', width=512, height=512, alpha=True)\n"
        "px = [0.12, 0.13, 0.16, 1.0] * (512 * 512)\n"
        "for qi, (qx, qy) in enumerate(((0, 256), (256, 256), (0, 0), (256, 0))):\n"
        "    t = tiles[qi]\n"
        "    for y in range(256):\n"
        "        o0, o1 = y * 256 * 4, ((qy + y) * 512 + qx) * 4; px[o1 : o1 + 1024] = t[o0 : o0 + 1024]\n"
        "top_t = tiles[4]\n"
        "for y in range(128):\n"
        "    for x in range(128):\n"
        "        s0, d0 = ((y * 2) * 256 + (x * 2)) * 4, ((192 + y) * 512 + (192 + x)) * 4; px[d0 : d0 + 4] = top_t[s0 : s0 + 4]\n"
        "out_im.pixels.foreach_set(px); out_im.filepath_raw = TURNTABLE_PATH; out_im.file_format = 'PNG'; out_im.save()\n"
        "bpy.data.objects.remove(cam, do_unlink=True); bpy.data.objects.remove(sun, do_unlink=True)\n"
        "if MAKE_LODS and not has_armature:\n"
        "    stem, ext = os.path.splitext(OUT_PATH)\n"
        "    for tag, ratio in (('_lod1', 0.5), ('_lod2', 0.5)):\n"
        "        for obj in meshes:\n"
        "            bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = obj; obj.select_set(True)\n"
        "            m = obj.modifiers.new('AGS_LOD', 'DECIMATE'); m.ratio = ratio; m.delimit = {'UV', 'MATERIAL', 'SEAM'}\n"
        "            bpy.ops.object.modifier_apply(modifier=m.name)\n"
        "        _export_glb(f'{stem}{tag}{ext}')\n"
        "elif MAKE_LODS: open(OUT_PATH + '.armature', 'x').close()\n"
    )
