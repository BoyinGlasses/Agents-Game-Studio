"""Pure-stdlib deterministic media QA engine (PNG sprites/squint, glTF/GLB, WAV/OGG, fonts, shaders)."""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

from ags._media_codecs import (
    LSTAR_LUT, SRGB_TO_LIN, aggregate_dir_checks, analyze_wav_metrics, check_contact_sheet_png,
    check_pbr_data_map, check_turntable_png, compute_frame_stats, count_bright_halo_pixels,
    decode_png_rgba, delta_e76, detect_sprite_grid, extract_gltf_summary, fast_file_digest,
    hex_to_lab, iter_dir_files, read_png_dimensions, rgb_to_lab, strip_font_comments,
)
from ags.config import DEFAULT_BANNED_DEFAULT_FONTS, find_project_root, load_yaml, resolve_code_root, resolve_config

MEDIA_CHECK_KINDS: tuple[str, ...] = ("sprite", "value", "gltf", "audio", "font", "shader", "all")
AUDIO_EXTS: frozenset[str] = frozenset({".wav", ".ogg"})
SHADER_EXTS: frozenset[str] = frozenset({".gdshader", ".shader", ".hlsl", ".usf", ".ush", ".wgsl", ".glsl"})
FONT_EXTS: frozenset[str] = frozenset({".ttf", ".otf", ".woff2"})
MEDIA_HASH_EXTS: frozenset[str] = frozenset(
    {".png", ".jpg", ".jpeg", ".webp", ".glb", ".gltf", ".bin", ".wav", ".ogg", ".mp3", ".hdr", ".exr", ".ktx2"}
    | SHADER_EXTS | FONT_EXTS
)
_SKIP_DIRS: frozenset[str] = frozenset(
    {".git", ".ags", ".godot", "Library", "Temp", "Obj", "Binaries", "Intermediate", "DerivedDataCache", "Saved", "node_modules", "__pycache__", "target"}
)
_PBR_DATA_MAP_RE = re.compile(r"(?:^|_)(?:normal|nrm|roughness|metallic|orm|ao|height|mask)(?:_|$)", re.I)
_SPRITE_NAME_RE = re.compile(r"(?:^spr_|^sheet_|_(?:sheet|strip|anim)(?:_|$))", re.I)
_UNITY_SINGLE_SPRITE_META_RE = re.compile(r"^\s*spriteMode:\s*1\s*$", re.M)
_VIEWPORT_NAME_RE = re.compile(r"(?:_screenshot|_capture|_viewport)", re.I)
_FONT_CONTEXT_RE = re.compile(
    r"(?:font-family\s*:\s*[^;\n{}]+|-unity-font(?:-definition)?\s*:\s*[^;\n{}]+"
    r"|font_names\s*=\s*[^\n]+|SystemFont[^\n]*|CreateDynamicFontFromOSFont\s*\([^\n)]+\)"
    r"|Resources\.GetBuiltinResource\s*<\s*Font\s*>\s*\([^\n)]+\)"
    r"|Engine/Content/Slate/Fonts/[A-Za-z0-9_./-]+|LegacyRuntime\.ttf"
    r"|theme_override_fonts/[^\n]+|FontFile[^\n]*"
    r"|\b[A-Za-z0-9_]*font[A-Za-z0-9_]*\s*(?:=|:|\()\s*[\"'][^\"'\n]+[\"']"
    r"|[\"'][^\"'\n]+\.(?:ttf|otf|woff2)[\"'])",
    re.I,
)


def load_style_bible(root: Path | None = None) -> tuple[dict[str, Any], bool]:
    proj_root = find_project_root(root)
    cfg = resolve_config(proj_root)
    rel = str((cfg.get("creative") or {}).get("style_bible") or "design/art/style-bible.yaml")
    sb_path = proj_root / rel
    return (load_yaml(sb_path).data, True) if sb_path.is_file() else ({}, False)


def _sb_val(sb: dict[str, Any], path: str, default: Any = None) -> Any:
    cur: Any = sb
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return default
        cur = cur[part]
    return cur if cur is not None else default


def _sb_num(sb: dict[str, Any], path: str, default: float) -> float:
    try:
        return float(_sb_val(sb, path, default))
    except (TypeError, ValueError):
        return default


def is_media_hash_path(rel: str) -> bool:
    """Return True if repo-relative path contributes to two-speed `media_hash`."""
    low = rel.replace("\\", "/").lstrip("./").lower()
    if low == "design/art/style-bible.yaml" or low.startswith("design/art/anchors/"):
        return True
    if low.startswith(("design/assets/raw/", "production/stories/", "production/epics/", "production/sprints/", "production/session-")):
        return False
    if low.startswith("production/qa/evidence/"):
        return low.endswith(".png")
    ext = Path(low).suffix
    return ext in MEDIA_HASH_EXTS or (ext in (".import", ".meta") and low.startswith(("assets/", "content/")))


def compute_media_hash(root: Path | None = None) -> str:
    """Compute <25ms deterministic two-speed SHA-256 over style-bible, anchors, evidence PNGs, and media."""
    proj_root = find_project_root(root)
    entries: list[str] = []
    if proj_root.is_dir():
        for dirpath, dirnames, filenames in os.walk(proj_root):
            dirnames[:] = sorted(d for d in dirnames if d not in _SKIP_DIRS)
            dp = Path(dirpath)
            rel_dir = "" if dp == proj_root else dp.relative_to(proj_root).as_posix()
            if rel_dir.lower().startswith(("design/assets/raw", "production/stories", "production/epics", "production/sprints", "production/session-")):
                dirnames[:] = []
                continue
            for fn in sorted(filenames):
                rel = f"{rel_dir}/{fn}" if rel_dir else fn
                if is_media_hash_path(rel):
                    try:
                        sz, dig = fast_file_digest(dp / fn)
                        entries.append(f"{rel}:{sz}:{dig}")
                    except OSError:
                        pass
    outer = hashlib.sha256()
    for line in sorted(entries):
        outer.update((line + "\n").encode("utf-8"))
    return outer.hexdigest()


def _is_unity_single_sprite(tpath: Path) -> bool:
    """Return True if an adjacent Unity TextureImporter .meta marks this PNG as a single sprite (spriteMode: 1)."""
    meta = tpath.with_name(tpath.name + ".meta")
    if not meta.is_file():
        return False
    try:
        text = meta.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return False
    return "TextureImporter:" in text and bool(_UNITY_SINGLE_SPRITE_META_RE.search(text))


def check_sprite(
    target: str | Path, root: Path | None = None, anchor: str | Path | None = None,
    cols: int | None = None, rows: int | None = None, cell: str | tuple[int, int] | None = None,
    allow_burst: bool = False, style_bible: dict[str, Any] | None = None, force_stdlib: bool = False,
) -> dict[str, Any]:
    """Inspect 2D sprite sheet PNG for 3-band color drift, scale drift, pivot jitter, mixels/halos, and Lab palette."""
    tpath = Path(target)
    if not tpath.is_file():
        return {"kind": "sprite", "target": str(target), "status": "FAIL", "metrics": {}, "issues": [f"File not found: {target}"]}
    sb, sb_exists = (style_bible, True) if style_bible is not None else load_style_bible(root or tpath.parent)
    issues: list[str] = []
    warns: list[str] = []
    try:
        w, h, rgba, dec_warns = decode_png_rgba(tpath, force_stdlib=force_stdlib)
        warns.extend(dec_warns)
    except Exception as exc:
        return {"kind": "sprite", "target": str(tpath), "status": "FAIL", "metrics": {}, "issues": [f"PNG decode failed: {exc}"]}

    ox = oy = 0
    if cell is not None:
        cw, ch = (int(x) for x in cell.lower().split("x")) if isinstance(cell, str) else (int(cell[0]), int(cell[1]))
        grid = detect_sprite_grid(w, h, rgba, cw, ch)
        if grid is None:
            return {"kind": "sprite", "target": str(tpath), "status": "FAIL", "metrics": {"width": w, "height": h}, "issues": [f"Grid not divisible by cell {cw}x{ch}"]}
        cols, rows, ox, oy, fw, fh = grid
    elif cols is not None or rows is not None:
        cols, rows = cols or 1, rows or 1
        if w % cols != 0 or h % rows != 0:
            return {"kind": "sprite", "target": str(tpath), "status": "FAIL", "metrics": {"width": w, "height": h}, "issues": [f"Grid {w}x{h} not divisible by {cols}x{rows}"]}
        fw, fh = w // max(1, cols), h // max(1, rows)
    else:
        if _is_unity_single_sprite(tpath):
            cols, rows, fw, fh = 1, 1, w, h
        else:
            cc = _sb_val(sb, "sprites_2d.cell_px")
            has_cc = sb_exists and isinstance(cc, list) and len(cc) == 2 and all(str(v).isdigit() for v in cc)
            grid = detect_sprite_grid(w, h, rgba, int(cc[0]), int(cc[1])) if has_cc else None
            if grid is not None:
                cols, rows, ox, oy, fw, fh = grid
            else:
                if has_cc:
                    issues.append(f"Grid {w}x{h} not divisible by style-bible cell_px {cc[0]}x{cc[1]}")
                cols, rows = (w // h, 1) if (w > h and w % h == 0) else (1, 1)
                fw, fh = w // max(1, cols), h // max(1, rows)
    max_drift = _sb_num(sb, "sprites_2d.max_band_color_drift", 0.28)
    max_scale = _sb_num(sb, "sprites_2d.max_scale_drift_pct", 18.0)
    max_jitter = _sb_num(sb, "sprites_2d.max_pivot_jitter_px", 3.0)
    render_mode = str(_sb_val(sb, "sprites_2d.render_mode", "hd_hand_painted")).lower()
    max_de = _sb_num(sb, "palette.max_delta_e", 28.0)
    pal_dict = sb.get("palette") if isinstance(sb.get("palette"), dict) else {}
    pal_labs = [lb for k, vals in pal_dict.items() if k != "max_delta_e" and isinstance(vals, list) for hx in vals if (lb := hex_to_lab(str(hx))) is not None]

    frames: list[tuple[int, dict[str, Any]]] = []
    idx = 0
    for r_i in range(rows):
        for c_i in range(cols):
            st = compute_frame_stats(rgba, w, ox + c_i * fw, oy + r_i * fh, fw, fh, pal_labs, max_de)
            if not st["empty"]:
                frames.append((idx, st))
            idx += 1
    if not frames:
        return {"kind": "sprite", "target": str(tpath), "status": "FAIL", "metrics": {"frames": 0}, "issues": ["All frames are fully transparent"]}

    geom_ref = color_ref = frames[0][1]
    ap = (Path(root) / anchor if (root and not Path(anchor).is_absolute() and (Path(root) / anchor).is_file()) else Path(anchor)) if anchor else None
    if ap and ap.is_file():
        aw, ah, argba, _ = decode_png_rgba(ap, force_stdlib=force_stdlib)
        ast = compute_frame_stats(argba, aw, 0, 0, aw, ah, pal_labs, max_de)
        if not ast["empty"]:
            color_ref = ast

    max_seen_drift = max_seen_scale = 0.0
    is_emissive = "_emissive" in tpath.stem.lower()
    for fidx, st in frames:
        for bi, bname in enumerate(("top", "mid", "bottom")):
            dist = 0.5 * sum(abs(a - b) for a, b in zip(st["hists"][bi], color_ref["hists"][bi]))
            max_seen_drift = max(max_seen_drift, dist)
            if dist > max_drift:
                issues.append(f"frame {fidx} {bname} band color drift {dist:.3f} > max_band_color_drift ({max_drift})")
        if not allow_burst:
            h_drift = abs(st["height"] - geom_ref["height"]) / max(1, geom_ref["height"]) * 100.0
            m_drift = abs(st["opaque"] - geom_ref["opaque"]) / max(1, geom_ref["opaque"]) * 100.0
            max_seen_scale = max(max_seen_scale, h_drift, m_drift)
            if h_drift > max_scale or m_drift > max_scale:
                issues.append(f"frame {fidx} opaque scale drift (h={h_drift:.1f}%, mass={m_drift:.1f}%) > max_scale_drift_pct ({max_scale}%)")
        if abs(st["foot_y"] - geom_ref["foot_y"]) > max_jitter or abs(st["cx"] - geom_ref["cx"]) > max_jitter * 2.0:
            issues.append(f"frame {fidx} foot-pivot jitter exceeds max_pivot_jitter_px ({max_jitter}px)")
        if render_mode == "pixel_art":
            semi_pct = 100.0 * st["semi"] / max(1, st["opaque"] + st["semi"])
            if semi_pct > 2.0:
                issues.append(f"frame {fidx} pixel_art semi-transparent anti-alias edge {semi_pct:.1f}% > 2.0%")
            if st["mixel_ratio"] > 0.08:
                warns.append(f"frame {fidx} pixel_art inconsistent fat-pixel texel runs (mixel ratio {st['mixel_ratio']:.2f})")
        elif not is_emissive and st["halo"] > 5 and (100.0 * st["halo"] / max(1, st["semi"])) > 25.0:
            warns.append(f"frame {fidx} bright unpremultiplied white alpha halo ({st['halo']} px)")
        if pal_labs and st["in_pal_pct"] < 60.0:
            issues.append(f"frame {fidx} CIE Lab Delta-E76 palette match {st['in_pal_pct']:.1f}% < 60% (max_delta_e={max_de})")
        elif pal_labs and st["in_pal_pct"] < 85.0:
            warns.append(f"frame {fidx} CIE Lab Delta-E76 palette match {st['in_pal_pct']:.1f}% < 85% (max_delta_e={max_de})")

    status = "FAIL" if issues else ("WARN" if warns else "PASS")
    return {
        "kind": "sprite", "target": str(tpath).replace("\\", "/"), "status": status,
        "metrics": {
            "width": w, "height": h, "cols": cols, "rows": rows, "active_frames": len(frames),
            "max_band_color_drift": round(max_seen_drift, 4), "max_scale_drift_pct": round(max_seen_scale, 2),
            "min_palette_match_pct": round(min(st["in_pal_pct"] for _, st in frames), 2),
        },
        "issues": issues + warns,
    }


def check_value(target: str | Path, root: Path | None = None, style_bible: dict[str, Any] | None = None, force_stdlib: bool = False) -> dict[str, Any]:
    """Rule-of-Thirds BT.709 grayscale squint test, clear-color void trap, and dark_mood check."""
    tpath = Path(target)
    if not tpath.is_file():
        return {"kind": "value", "target": str(target), "status": "FAIL", "metrics": {}, "issues": [f"File not found: {target}"]}
    dims = read_png_dimensions(tpath)
    if dims is None:
        return {"kind": "value", "target": str(tpath), "status": "FAIL", "metrics": {}, "issues": ["Invalid PNG header"]}
    orig_w, orig_h = dims
    if orig_w < 320 or orig_h < 180:
        return {"kind": "value", "target": str(tpath), "status": "FAIL", "metrics": {"width": orig_w, "height": orig_h}, "issues": [f"Viewport {orig_w}x{orig_h} below minimum 320x180"]}
    sb, _ = (style_bible, True) if style_bible is not None else load_style_bible(root or tpath.parent)
    stride = max(1, math.isqrt((orig_w * orig_h) // (320 * 180))) if orig_w * orig_h > 640 * 360 else 1
    try:
        w, h, rgba, warns = decode_png_rgba(tpath, stride=stride, force_stdlib=force_stdlib)
    except Exception as exc:
        return {"kind": "value", "target": str(tpath), "status": "FAIL", "metrics": {}, "issues": [f"PNG decode failed: {exc}"]}

    total = w * h
    clipped = crushed = clear_hits = 0
    rgb_counts: dict[int, int] = {}
    all_lstar: list[float] = []
    zone_lstar: list[list[float]] = [[] for _ in range(9)]
    srgb_lut, l_lut = SRGB_TO_LIN, LSTAR_LUT
    for y in range(h):
        zy3 = min(2, (y * 3) // h) * 3
        ro = y * w * 4
        for x in range(w):
            p = ro + x * 4
            r, g, b = rgba[p], rgba[p + 1], rgba[p + 2]
            key = (r << 16) | (g << 8) | b
            rgb_counts[key] = rgb_counts.get(key, 0) + 1
            if (abs(r - 77) <= 4 and abs(g - 77) <= 4 and abs(b - 77) <= 4) or (abs(r - 49) <= 4 and abs(g - 77) <= 4 and abs(b - 121) <= 4):
                clear_hits += 1
            sluma = 0.2126 * r + 0.7152 * g + 0.0722 * b
            if sluma >= 250.0: clipped += 1
            if sluma <= 12.0: crushed += 1
            ylin = 0.2126 * srgb_lut[r] + 0.7152 * srgb_lut[g] + 0.0722 * srgb_lut[b]
            lstar = l_lut[min(4095, int(ylin * 4095.0 + 0.5))]
            all_lstar.append(lstar)
            zone_lstar[zy3 + min(2, (x * 3) // w)].append(lstar)

    dom_pct = 100.0 * max(rgb_counts.values()) / max(1, total)
    clear_pct = 100.0 * clear_hits / max(1, total)
    clipped_pct = 100.0 * clipped / max(1, total)
    crushed_pct = 100.0 * crushed / max(1, total)
    all_lstar.sort()
    p50 = all_lstar[len(all_lstar) // 2]
    p95 = all_lstar[min(len(all_lstar) - 1, int(len(all_lstar) * 0.95))]
    focal_delta = max(max((abs(sorted(z)[len(z) // 2] - p50) for z in zone_lstar if z), default=0.0), p95 - p50)

    max_clip = _sb_num(sb, "lighting.max_clipped_highlight_pct", 5.0)
    dark_mood = str(_sb_val(sb, "lighting.dark_mood", "false")).lower() == "true"
    eff_crush = max(70.0, _sb_num(sb, "lighting.max_crushed_shadow_pct", 35.0)) if dark_mood else _sb_num(sb, "lighting.max_crushed_shadow_pct", 35.0)
    min_delta = _sb_num(sb, "lighting.min_fg_bg_luma_delta", 0.14)

    issues: list[str] = []
    if dom_pct >= 88.0 or clear_pct >= 88.0:
        issues.append(f"Engine clear-color / flat void trap (dominant={dom_pct:.1f}%, default_clear={clear_pct:.1f}%)")
    if clipped_pct > max_clip:
        issues.append(f"Bloom highlight clipping {clipped_pct:.1f}% > max_clipped_highlight_pct ({max_clip}%)")
    if focal_delta < min_delta:
        issues.append(f"Rule-of-Thirds focal separation {focal_delta:.3f} < min_fg_bg_luma_delta ({min_delta})")
    if crushed_pct > eff_crush:
        warns.append(f"Crushed shadows {crushed_pct:.1f}% > threshold ({eff_crush}%, dark_mood={dark_mood})")

    return {
        "kind": "value", "target": str(tpath).replace("\\", "/"), "status": "FAIL" if issues else ("WARN" if warns else "PASS"),
        "metrics": {
            "width": orig_w, "height": orig_h, "dominant_rgb_pct": round(dom_pct, 2), "clear_color_pct": round(clear_pct, 2),
            "clipped_highlight_pct": round(clipped_pct, 2), "crushed_shadow_pct": round(crushed_pct, 2),
            "focal_luma_delta": round(focal_delta, 4), "dark_mood": dark_mood,
        },
        "issues": issues + warns,
    }


def check_gltf(target: str | Path, root: Path | None = None, category: str | None = None, style_bible: dict[str, Any] | None = None) -> dict[str, Any]:
    """Inspect .glb/.gltf 2.0 world-space AABB, tris, UVs/normals, materials, skins, and embedded textures."""
    tpath = Path(target)
    if not tpath.is_file():
        return {"kind": "gltf", "target": str(target), "status": "FAIL", "metrics": {}, "issues": [f"File not found: {target}"]}
    sb, _ = (style_bible, True) if style_bible is not None else load_style_bible(root or tpath.parent)
    try:
        info = extract_gltf_summary(tpath)
    except Exception as exc:
        return {"kind": "gltf", "target": str(tpath), "status": "FAIL", "metrics": {}, "issues": [str(exc)]}

    stem_l = tpath.stem.lower()
    cat = category or ("hero" if stem_l.startswith(("char_", "hero_", "enemy_", "boss_", "npc_")) else ("env" if stem_l.startswith(("env_", "lvl_", "terrain_", "tile_")) else "prop"))
    issues: list[str] = []
    warns: list[str] = list(info["unapplied_scales"])
    tri_cap = int(_sb_num(sb, f"assets_3d.{cat}_max_tris" if cat != "env" else "assets_3d.env_chunk_max_tris", {"hero": 15000, "prop": 3000, "env": 40000}[cat]))
    if info["total_tris"] > tri_cap: issues.append(f"Triangle count {info['total_tris']} > {cat} budget ({tri_cap})")
    if info["missing_norm"]: issues.append("Mesh primitive missing NORMAL attribute")
    if info["missing_uv"]: issues.append("Mesh primitive missing TEXCOORD_0 attribute")
    if info["missing_skin_attrs"]: issues.append("Skinned mesh primitive missing JOINTS_0 or WEIGHTS_0")
    mat_cap = int(_sb_num(sb, f"assets_3d.max_materials_per_mesh.{cat}", {"hero": 4, "prop": 2, "env": 6}[cat]))
    if info["materials"] > mat_cap: issues.append(f"Material count {info['materials']} > max_materials_per_mesh.{cat} ({mat_cap})")
    max_joints = int(_sb_num(sb, "assets_3d.max_skin_joints", 128))
    for si, jcnt in enumerate(info["skin_joint_counts"]):
        if jcnt > max_joints:
            issues.append(f"Skin {si} joints ({jcnt}) > max_skin_joints ({max_joints})")
    if info["has_bounds"] and str(_sb_val(sb, "assets_3d.pivot_rule", "bottom_center")).lower() == "bottom_center" and abs(info["world_min_y"]) > 0.05:
        issues.append(f"World min_y={info['world_min_y']:.3f}m violates bottom_center pivot (|min_y| > 0.05m)")
    if info["has_bounds"] and cat in ("hero", "prop"):
        hr = _sb_val(sb, f"assets_3d.unit_height_range_m.{cat}", [0.4, 4.5] if cat == "hero" else [0.05, 15.0])
        if isinstance(hr, list) and len(hr) == 2 and not (float(hr[0]) <= info["height_m"] <= float(hr[1])):
            issues.append(f"World height {info['height_m']:.2f}m outside unit_height_range_m.{cat} [{hr[0]}, {hr[1]}] (100x cm/m mismatch?)")
    tex_cap = int(_sb_num(sb, f"assets_3d.max_texture_px.{cat}", {"hero": 2048, "prop": 1024, "env": 2048}[cat]))
    max_tex_px = 0
    for ii, tw, th in info["tex_dims"]:
        max_tex_px = max(max_tex_px, tw, th)
        if max(tw, th) > tex_cap:
            issues.append(f"Embedded texture {ii} ({tw}x{th}) > max_texture_px.{cat} ({tex_cap}px)")
    return {
        "kind": "gltf", "target": str(tpath).replace("\\", "/"), "status": "FAIL" if issues else ("WARN" if warns else "PASS"),
        "metrics": {"category": cat, "triangles": info["total_tris"], "materials": info["materials"], "world_min_y": round(info["world_min_y"], 4), "height_m": round(info["height_m"], 4), "max_texture_px": max_tex_px},
        "issues": issues + warns,
    }


def check_audio(target: str | Path | None = None, root: Path | None = None, loop: bool = False, style_bible: dict[str, Any] | None = None) -> dict[str, Any]:
    """Analyze WAV (PCM + 32-bit IEEE_FLOAT via stdlib array) or OGG file(s)."""
    tpath = find_project_root(root) if target is None else Path(target)
    if tpath.is_dir():
        proj_root = find_project_root(root or tpath)
        base = root.resolve() if root is not None else proj_root.resolve()
        sb, _ = (style_bible, True) if style_bible is not None else load_style_bible(proj_root)
        checks = []
        for fp in iter_dir_files(tpath, AUDIO_EXTS, _SKIP_DIRS):
            is_lp = loop or fp.stem.lower().startswith(("bgm_", "mus_", "amb_")) or "_loop" in fp.stem.lower()
            r = check_audio(fp, root=proj_root, loop=is_lp, style_bible=sb)
            r["target"] = fp.resolve().relative_to(base).as_posix() if fp.resolve().is_relative_to(base) else str(fp).replace("\\", "/")
            checks.append(r)
        return aggregate_dir_checks("audio", tpath, checks, {"failed": sum(c["status"] == "FAIL" for c in checks), "warned": sum(c["status"] == "WARN" for c in checks)})
    if not tpath.is_file():
        return {"kind": "audio", "target": str(target), "status": "FAIL", "metrics": {}, "issues": [f"File not found: {target}"]}
    sb, _ = (style_bible, True) if style_bible is not None else load_style_bible(root or tpath.parent)
    raw = tpath.read_bytes()
    if tpath.suffix.lower() == ".ogg":
        issues: list[str] = []
        if len(raw) < 64 or raw[:4] != b"OggS":
            issues.append("Invalid OggS container header")
        elif b"\x01vorbis" not in raw[:128] and b"OpusHead" not in raw[:128]:
            issues.append("Missing Vorbis/Opus ID header in OGG stream")
        metrics: dict[str, Any] = {"ogg_container_verified": not issues, "bytes": len(raw)}
        ffp = shutil.which("ffprobe")
        if not issues and ffp:
            try:
                pr = subprocess.run([ffp, "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=sample_rate,duration:format=duration", "-of", "json", str(tpath)], capture_output=True, text=True, timeout=5, check=False)
                if pr.returncode == 0 and pr.stdout.strip():
                    pdata = json.loads(pr.stdout)
                    st = (pdata.get("streams") or [{}])[0]
                    if st.get("sample_rate"): metrics["sample_rate_hz"] = int(st["sample_rate"])
                    dur_s = st.get("duration") or (pdata.get("format") or {}).get("duration")
                    if dur_s and str(dur_s) != "N/A": metrics["duration_ms"] = round(float(dur_s) * 1000.0, 2)
            except Exception:
                pass
        return {"kind": "audio", "target": str(tpath).replace("\\", "/"), "status": "FAIL" if issues else "PASS", "metrics": metrics, "issues": issues}
    try:
        m = analyze_wav_metrics(raw)
    except Exception as exc:
        return {"kind": "audio", "target": str(tpath), "status": "FAIL", "metrics": {}, "issues": [str(exc)]}
    issues, warns = [], []
    if m["peak_dbfs"] >= -0.3: issues.append(f"Audio clipping peak {m['peak_dbfs']:.2f} dBFS >= -0.3 dBFS")
    if m["rms_dbfs"] < -45.0: issues.append(f"Audio silent RMS {m['rms_dbfs']:.2f} dBFS < -45 dBFS")
    elif m["rms_dbfs"] > -5.0: warns.append(f"Audio crushed RMS {m['rms_dbfs']:.2f} dBFS > -5 dBFS")
    if abs(m["dc_offset"]) > 0.02: warns.append(f"Audio DC offset {m['dc_offset']:.4f} > 0.02")
    target_sr = int(_sb_num(sb, "audio.sample_rate_hz", 48000))
    if m["sample_rate_hz"] != target_sr: warns.append(f"Sample rate {m['sample_rate_hz']} Hz != style-bible {target_sr} Hz")
    max_lead = _sb_num(sb, "audio.max_leading_silence_ms", 25.0)
    if not loop and m["leading_silence_ms"] > max_lead: issues.append(f"Leading silence {m['leading_silence_ms']:.1f}ms > max_leading_silence_ms ({max_lead}ms)")
    if loop and m["loop_seam_delta"] > 0.15: issues.append(f"Loop wrap-boundary click delta {m['loop_seam_delta']:.3f} > 0.15")
    return {"kind": "audio", "target": str(tpath).replace("\\", "/"), "status": "FAIL" if issues else ("WARN" if warns else "PASS"), "metrics": {k: v for k, v in m.items() if k != "dc_offset"}, "issues": issues + warns}


def scan_banned_fonts_in_text(rel: str, text: str, banned_fonts: list[str] | None = None) -> list[str]:
    """Scan UI/code text for banned default fonts strictly inside font-assignment contexts (ignoring comments)."""
    fonts = banned_fonts or list(DEFAULT_BANNED_DEFAULT_FONTS)
    hits: list[str] = []
    for lineno, line in enumerate(strip_font_comments(text, Path(rel).suffix), 1):
        for m_ctx in _FONT_CONTEXT_RE.finditer(line):
            span = m_ctx.group(0)
            for fname in fonts:
                if re.search(rf"(?<![A-Za-z0-9_]){re.escape(fname)}(?![A-Za-z0-9_])", span, re.I):
                    hits.append(f"{rel}:{lineno}: banned default font '{fname}' in font assignment")
                    break
    return hits


def check_font(target: str | Path, root: Path | None = None, style_bible: dict[str, Any] | None = None) -> dict[str, Any]:
    """Validate font binary headers (.ttf/.otf/.woff2) or context-scoped slop fonts in UI/code."""
    tpath = Path(target)
    if not tpath.exists():
        return {"kind": "font", "target": str(target), "status": "FAIL", "metrics": {}, "issues": [f"Path not found: {target}"]}
    sb, _ = (style_bible, True) if style_bible is not None else load_style_bible(root or tpath.parent)
    banned = _sb_val(sb, "typography.banned_defaults", list(DEFAULT_BANNED_DEFAULT_FONTS))
    issues: list[str] = []
    checked = 0
    files = [tpath] if tpath.is_file() else [p for p in sorted(tpath.rglob("*")) if p.is_file() and not any(d in _SKIP_DIRS for d in p.parts)]
    for fp in files:
        ext = fp.suffix.lower()
        if ext in FONT_EXTS:
            checked += 1
            hdr = fp.read_bytes()[:4]
            ok = (ext == ".ttf" and hdr in (b"\x00\x01\x00\x00", b"true", b"typ1")) or (ext == ".otf" and hdr == b"OTTO") or (ext == ".woff2" and hdr == b"wOF2")
            if not ok:
                issues.append(f"{fp.name}: invalid {ext} binary header")
        elif ext in (".css", ".uss", ".uxml", ".tres", ".tscn", ".gd", ".cs", ".ts", ".tsx", ".js", ".cpp", ".h", ".rs", ".lua"):
            checked += 1
            issues.extend(scan_banned_fonts_in_text(str(fp).replace("\\", "/"), fp.read_text(encoding="utf-8-sig", errors="replace"), banned))
    return {"kind": "font", "target": str(tpath).replace("\\", "/"), "status": "FAIL" if issues else "PASS", "metrics": {"checked": checked}, "issues": issues}


def check_shader_text(rel_path: str, text: str) -> dict[str, Any]:
    """Static NaN-safe pow(), source_color, balanced braces, and hot-loop texture fetch shader validator."""
    norm = rel_path.replace("\\", "/")
    ext = Path(norm).suffix.lower()
    stripped = re.sub(r"//[^\n]*", "", text)
    stripped = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), stripped, flags=re.S)
    errors: list[str] = []
    warns: list[str] = []
    if stripped.count("{") != stripped.count("}"):
        errors.append(f"SHADER: {norm}: unbalanced braces")
    if ext == ".gdshader" and stripped.strip():
        if not re.search(r"\bshader_type\s+(?:spatial|canvas_item|particles|sky|fog)\s*;", stripped):
            errors.append(f"SHADER: {norm}: missing valid `shader_type <mode>;` declaration")
        for m in re.finditer(r"uniform\s+vec[34]\s+([A-Za-z0-9_]+)\s*([^;\n]*);", stripped):
            if re.search(r"color|albedo|tint|emiss|glow|outline|rim|fog|sky", m.group(1), re.I) and "source_color" not in m.group(2):
                warns.append(f"SHADER: {norm}: color uniform `{m.group(1)}` missing `: source_color` hint")
    for m in re.finditer(r"\bpow\s*\(", stripped):
        lineno = stripped[: m.start()].count("\n") + 1
        i, depth, buf = m.end(), 1, []
        while i < len(stripped) and depth > 0:
            ch = stripped[i]
            if ch == "(": depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0: break
            elif ch == "," and depth == 1: break
            buf.append(ch)
            i += 1
        arg1 = "".join(buf).strip()
        if arg1 and not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?f?", arg1) and not re.search(r"\b(?:clamp|saturate|max|abs)\s*\(", arg1):
            errors.append(f"SHADER: {norm}:{lineno}: unguarded pow({arg1}, ...) risks negative-base NaN in HDR bloom")
    tex_re = re.compile(r"\b(?:texture|tex2D|SAMPLE_TEXTURE2D|Texture2DSample|textureSample)\s*\(")
    loop_depth, pending = 0, False
    for lineno, ln in enumerate(stripped.splitlines(), 1):
        in_loop = loop_depth > 0 or pending
        m_lp = re.search(r"\b(?:for|while)\s*\(", ln)
        if m_lp:
            tail = ln[m_lp.end():]
            opens, closes = tail.count("{"), tail.count("}")
            if opens > 0:
                loop_depth += max(0, opens - closes)
                in_loop = True
            else:
                if tex_re.search(tail): in_loop = True
                if not ln.rstrip().endswith(";"): pending = True
        elif pending:
            if "{" in ln:
                loop_depth += max(0, ln.count("{") - ln.count("}"))
                pending = False
            elif ln.rstrip().endswith(";"): pending = False
        elif loop_depth > 0:
            loop_depth = max(0, loop_depth + ln.count("{") - ln.count("}"))
        if in_loop and tex_re.search(ln):
            warns.append(f"SHADER: {norm}:{lineno}: texture fetch inside hot loop")
    if len(re.findall(r"\bPass\s*\{", stripped, re.I)) >= 2 and not re.search(r"pso|warmup", text, re.I):
        warns.append(f"SHADER: {norm}: multi-pass shader missing PSO warmup note")
    return {"kind": "shader", "target": norm, "status": "FAIL" if errors else ("WARN" if warns else "PASS"), "metrics": {"errors": len(errors), "warnings": len(warns)}, "errors": errors, "warnings": warns, "issues": errors + warns}


def check_shader(target: str | Path | None = None, root: Path | None = None) -> dict[str, Any]:
    tpath = find_project_root(root) if target is None else Path(target)
    if tpath.is_dir():
        base = root.resolve() if root is not None else tpath.resolve()
        checks = [
            check_shader_text(
                fp.resolve().relative_to(base).as_posix() if fp.resolve().is_relative_to(base) else str(fp).replace("\\", "/"),
                fp.read_text(encoding="utf-8-sig", errors="replace"),
            )
            for fp in iter_dir_files(tpath, SHADER_EXTS, _SKIP_DIRS)
        ]
        return aggregate_dir_checks("shader", tpath, checks, {"errors": sum(len(c.get("errors", [])) for c in checks), "warnings": sum(len(c.get("warnings", [])) for c in checks)})
    if not tpath.is_file():
        return {"kind": "shader", "target": str(target), "status": "FAIL", "metrics": {}, "issues": [f"File not found: {target}"]}
    rel = tpath.resolve().relative_to(root.resolve()).as_posix() if (root and tpath.resolve().is_relative_to(root.resolve())) else str(tpath).replace("\\", "/")
    return check_shader_text(rel, tpath.read_text(encoding="utf-8-sig", errors="replace"))


def check_media_all(root: Path | None = None, write_receipt: bool = True) -> dict[str, Any]:
    """Run whole-project media QA and emit `.ags/state/media-receipt.json` (scope='project')."""
    proj_root = find_project_root(root)
    sb, _ = load_style_bible(proj_root)
    code_root, _ = resolve_code_root(proj_root)
    scan_roots = [d for d in (proj_root / "assets", proj_root / "Assets", proj_root / "Content", proj_root / "production" / "qa" / "evidence", (proj_root / code_root) if code_root else None) if d and d.is_dir()]
    seen: set[Path] = set()
    checks, evidence_pngs, viewport_pngs = [], [], []
    for sroot in scan_roots:
        for fp in sorted(sroot.rglob("*")):
            if not fp.is_file() or fp in seen or any(d in _SKIP_DIRS for d in fp.relative_to(proj_root).parts):
                continue
            seen.add(fp)
            rel = fp.relative_to(proj_root).as_posix()
            low, ext, stem_l = rel.lower(), fp.suffix.lower(), fp.stem.lower()
            if low.startswith(("design/art/anchors/", "design/assets/raw/")):
                continue
            if ext == ".png":
                in_ev = low.startswith("production/qa/evidence/")
                if _PBR_DATA_MAP_RE.search(stem_l):
                    checks.append(check_pbr_data_map(fp, rel))
                elif stem_l.endswith("_turntable"):
                    res = check_turntable_png(fp, rel)
                    checks.append(res)
                    if in_ev and res["status"] != "FAIL":
                        evidence_pngs.append(rel)
                elif stem_l.endswith("_contact"):
                    res = check_contact_sheet_png(fp, rel)
                    checks.append(res)
                    if in_ev and res["status"] != "FAIL":
                        evidence_pngs.append(rel)
                elif (_SPRITE_NAME_RE.search(stem_l) or "/sprites/" in f"/{low}") and not _VIEWPORT_NAME_RE.search(stem_l):
                    res = check_sprite(fp, root=proj_root, style_bible=sb)
                    res["target"] = rel
                    checks.append(res)
                    dims = read_png_dimensions(fp)
                    if in_ev and dims and res["status"] != "FAIL":
                        evidence_pngs.append(rel)
                elif in_ev or _VIEWPORT_NAME_RE.search(stem_l):
                    res = check_value(fp, root=proj_root, style_bible=sb)
                    res["target"] = rel
                    checks.append(res)
                    dims = read_png_dimensions(fp)
                    if in_ev and dims:
                        evidence_pngs.append(rel)
                        if dims[0] >= 320 and dims[1] >= 180 and res["status"] != "FAIL":
                            viewport_pngs.append(rel)
                else:
                    try:
                        w, h, halo, semi, dw = count_bright_halo_pixels(fp, skip_emissive=("_emissive" in stem_l))
                        warns = list(dw) + ([f"{rel}: bright white alpha halo ({halo} px)"] if (halo > 5 and (100.0 * halo / max(1, semi)) > 25.0) else [])
                        checks.append({"kind": "image", "target": rel, "status": "WARN" if warns else "PASS", "metrics": {"width": w, "height": h}, "issues": warns})
                    except Exception as exc:
                        checks.append({"kind": "image", "target": rel, "status": "FAIL", "metrics": {}, "issues": [f"{rel}: PNG decode failed ({exc})"]})
            elif ext in (".glb", ".gltf"):
                res = check_gltf(fp, root=proj_root, style_bible=sb)
                res["target"] = rel
                checks.append(res)
            elif ext in (".wav", ".ogg"):
                res = check_audio(fp, root=proj_root, loop=stem_l.startswith(("bgm_", "mus_", "amb_")) or "_loop" in stem_l, style_bible=sb)
                res["target"] = rel
                checks.append(res)
            elif ext in FONT_EXTS:
                res = check_font(fp, root=proj_root, style_bible=sb)
                res["target"] = rel
                checks.append(res)
            elif ext in SHADER_EXTS:
                checks.append(check_shader_text(rel, fp.read_text(encoding="utf-8-sig", errors="replace")))

    verdict = "NOT_ASSESSED" if not checks else ("FAIL" if any(c["status"] == "FAIL" for c in checks) else ("WARN" if any(c["status"] == "WARN" for c in checks) else "PASS"))
    try:
        from ags.media_workshop import detect_workshop_tools

        tools = detect_workshop_tools()["available"]
    except Exception:
        tools = {"pillow": False, "imagemagick": False, "ffmpeg": bool(shutil.which("ffmpeg")), "blender": bool(shutil.which("blender"))}

    receipt: dict[str, Any] = {
        "schema_version": 1, "scope": "project",
        "generated_at": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "media_hash": compute_media_hash(proj_root), "verdict": verdict,
        "evidence_pngs": sorted(set(evidence_pngs)), "viewport_pngs": sorted(set(viewport_pngs)),
        "checks": checks, "workshop_tools": tools,
    }
    if write_receipt:
        state_dir = proj_root / ".ags" / "state"
        state_dir.mkdir(parents=True, exist_ok=True)
        (state_dir / "media-receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return receipt


def run_media_check(
    kind: str, target: str | Path | None = None, root: Path | None = None,
    anchor: str | Path | None = None, cols: int | None = None, rows: int | None = None,
    cell: str | None = None, category: str | None = None, loop: bool = False,
    allow_burst: bool = False, write_receipt: bool = False,
) -> dict[str, Any]:
    """Dispatch media check; ONLY `kind == 'all'` may write `.ags/state/media-receipt.json`."""
    k = kind.strip().lower()
    if k not in MEDIA_CHECK_KINDS:
        raise ValueError(f"Unknown media check kind: {kind}")
    proj_root = find_project_root(root)
    if k == "all":
        return check_media_all(root=proj_root, write_receipt=bool(write_receipt))
    if target is None:
        if k == "font":
            return check_font(proj_root, root=proj_root)
        if k == "shader":
            return check_shader(proj_root, root=proj_root)
        if k == "audio":
            return check_audio(proj_root, root=proj_root, loop=loop)
        raise ValueError(f"media check '{k}' requires a target path")
    tpath = Path(target)
    if not tpath.is_absolute() and (root is not None or (proj_root / target).exists() or not tpath.exists()):
        tpath = proj_root / target
    if k == "sprite": return check_sprite(tpath, root=proj_root, anchor=anchor, cols=cols, rows=rows, cell=cell, allow_burst=allow_burst)
    if k == "value": return check_value(tpath, root=proj_root)
    if k == "gltf": return check_gltf(tpath, root=proj_root, category=category)
    if k == "audio": return check_audio(tpath, root=proj_root, loop=loop)
    if k == "font": return check_font(tpath, root=proj_root)
    return check_shader(tpath, root=proj_root)
