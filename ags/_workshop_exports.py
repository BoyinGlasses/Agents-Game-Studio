"""Archive source revisions and publish validated Blender exports."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import struct
import tempfile
import zlib
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from ags._media_codecs import PNG_SIG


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
