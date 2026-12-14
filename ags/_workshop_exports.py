"""Archive source revisions and publish validated Blender exports."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import struct
import tempfile
from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
from pathlib import Path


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


def _validate_glb(path: Path) -> None:
    """Check Blender's GLB 2.0 JSON and optional embedded BIN chunk without loading mesh data."""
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
        if not remaining and "buffers" not in document and "bufferViews" not in document:
            return
        buffers = document.get("buffers")
        if not isinstance(buffers, list) or len(buffers) != 1 or not isinstance(buffers[0], dict):
            raise ValueError(f"Invalid GLB buffers: {path.name}")
        length = buffers[0].get("byteLength")
        if type(length) is not int or length <= 0 or "uri" in buffers[0] or not 0 <= remaining - 8 - length <= 3:
            raise ValueError(f"Invalid GLB buffer length: {path.name}")
        if stream.read(8) != struct.pack("<I4s", remaining - 8, b"BIN\0"):
            raise ValueError(f"Invalid GLB binary chunk: {path.name}")
        views = document.get("bufferViews", [])
        if not isinstance(views, list):
            raise ValueError(f"Invalid GLB buffer views: {path.name}")
        for view in views:
            if not isinstance(view, dict) or view.get("buffer") != 0:
                raise ValueError(f"Invalid GLB buffer reference: {path.name}")
            offset, count = view.get("byteOffset", 0), view.get("byteLength")
            if type(offset) is not int or type(count) is not int or offset < 0 or count <= 0 or offset + count > length:
                raise ValueError(f"Invalid GLB buffer view bounds: {path.name}")


def _revision(path: Path) -> tuple[int, int, int] | None:
    try:
        stat = path.stat()
    except FileNotFoundError:
        return None
    return stat.st_ino, stat.st_size, stat.st_mtime_ns


@contextmanager
def staged_3d_export(src: Path, dst: Path, turntable: Path, raw_dir: Path) -> Iterator[tuple[Path, Path, Path]]:
    """Stage each output on its destination volume. Publish the primary model last."""
    backup, content = _archive(src, raw_dir)
    dst.parent.mkdir(parents=True, exist_ok=True)
    turntable.parent.mkdir(parents=True, exist_ok=True)
    lods = [dst.with_name(f"{dst.stem}_lod{level}.glb") for level in (1, 2)]
    before = {path: _revision(path) for path in (dst, turntable, *lods)}
    with tempfile.TemporaryDirectory(dir=dst.parent) as models, tempfile.TemporaryDirectory(dir=turntable.parent) as images:
        model = Path(models) / f"{dst.stem}.glb"
        image = Path(images) / turntable.name
        yield backup, model, image

        _validate_glb(model)
        sidecars = []
        for lod in lods:
            staged = model.parent / lod.name
            if staged.exists():
                _validate_glb(staged)
                sidecars.append((staged, lod))
        if image.is_file():
            sidecars.append((image, turntable))
        for staged, path in sidecars:
            if staged.is_symlink() or path.is_symlink() or path.resolve() == src.resolve():
                raise ValueError(f"Conflicting export path: {path}")
            if before[path] is not None:
                shutil.copy2(path, staged.with_suffix(".previous"))
        if dst.is_symlink() or dst.resolve() == backup.resolve():
            raise ValueError(f"Conflicting export path: {dst}")
        if _digest(src) != content:
            raise ValueError(f"Source changed during export: {src}")
        for _, path in [*sidecars, (model, dst)]:
            if _revision(path) != before[path]:
                raise ValueError(f"Destination changed during export: {path}")
        with ExitStack() as rollback:
            for staged, path in sidecars:
                os.replace(staged, path)
                if before[path] is None:
                    rollback.callback(path.unlink, missing_ok=True)
                else:
                    rollback.callback(os.replace, staged.with_suffix(".previous"), path)
            os.replace(model, dst)
            rollback.pop_all()
