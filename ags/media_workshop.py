"""Hybrid Tier-A (pure-stdlib) + Tier-B (auto-detected Pillow/ImageMagick/FFmpeg/Blender) media workshop."""

from __future__ import annotations

import array
import importlib.util
import math
import os
import random
import re
import shutil
import struct
import subprocess
from pathlib import Path
from typing import Any

from ags._media_codecs import clean_sprite_rgba, decode_png_rgba, encode_png_rgba, parse_palette_entries
from ags._workshop_exports import (
    build_clean_3d_bpy_script, probe_audio_duration_ms, probe_audio_ffmpeg_stats, resolve_palette_hex, staged_3d_export,
)
from ags.config import find_project_root
from ags.media import check_audio, load_style_bible

SFX_PRESETS: tuple[str, ...] = (
    "ui_hover", "ui_confirm", "ui_back", "ui_deny",
    "hit_light", "hit_heavy", "parry_clang", "jump",
    "land", "footstep", "laser", "explosion", "pickup", "whoosh",
)
SVG_ICON_KINDS: tuple[str, ...] = ("reticle", "heart", "shield", "sword", "coin", "panel-9slice", "badge")
AUDIO_MASTER_KINDS: tuple[str, ...] = ("auto", "sfx", "ui", "music", "ambience", "vo")
CLEAN_3D_CATEGORIES: tuple[str, ...] = ("hero", "prop", "env")
WORKSHOP_OPERATIONS: tuple[str, ...] = ("tools", "synth-sfx", "svg-icon", "contact-sheet", "clean-sprite", "master-audio", "clean-3d")


def detect_workshop_tools() -> dict[str, Any]:
    """Detect optional local Tier-B tools without silently installing anything."""
    has_pil = importlib.util.find_spec("PIL") is not None
    magick = shutil.which("magick") or (shutil.which("convert") if os.name != "nt" else None)
    ffmpeg = shutil.which("ffmpeg")
    blender = shutil.which("blender")
    avail = {"pillow": has_pil, "imagemagick": bool(magick), "ffmpeg": bool(ffmpeg), "blender": bool(blender)}
    hints: dict[str, str] = {}
    if not has_pil and not magick:
        hints["clean-sprite"] = "pip install pillow  # or install ImageMagick (magick)"
    if not ffmpeg:
        hints["master-audio"] = "Install FFmpeg (winget install Gyan.FFmpeg | brew install ffmpeg | apt install ffmpeg)"
    if not blender:
        hints["clean-3d"] = "Install Blender 3.6+/4.x LTS (https://www.blender.org/download/)"
    return {
        "available": avail,
        "paths": {"imagemagick": magick, "ffmpeg": ffmpeg, "blender": blender, "blender_mcp_url": os.environ.get("BLENDER_MCP_URL") or None},
        "install_hints": hints,
    }


def _write_wav_pcm16(path: Path, samples: list[float], sample_rate: int = 48000, peak_dbfs: float = -3.5) -> None:
    peak = max((abs(s) for s in samples), default=1.0) or 1.0
    gain = (10.0 ** (peak_dbfs / 20.0)) / peak
    fade_n = min(len(samples) // 4, max(1, int(sample_rate * 0.005)))
    pcm = array.array("h")
    n = len(samples)
    for i, s in enumerate(samples):
        env = ((n - 1 - i) / fade_n) if (fade_n > 0 and i >= n - fade_n) else 1.0
        v = max(-0.98, min(0.98, s * gain * env))
        pcm.append(int(round(v * 32767.0)))
    raw = pcm.tobytes()
    hdr = struct.pack("<4sI4s4sIHHIIHH4sI", b"RIFF", 36 + len(raw), b"WAVE", b"fmt ", 16, 1, 1, sample_rate, sample_rate * 2, 2, 16, b"data", len(raw))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(hdr + raw)


def _render_sfx_preset(preset: str, rng: random.Random, sr: int = 48000, duration: float | None = None) -> list[float]:
    p = preset.lower()
    jit = rng.uniform(0.94, 1.06)
    dur_map = {
        "ui_hover": 0.06, "ui_confirm": 0.14, "ui_back": 0.12, "ui_deny": 0.18,
        "hit_light": 0.11, "hit_heavy": 0.24, "parry_clang": 0.32, "jump": 0.16,
        "land": 0.12, "footstep": 0.09, "laser": 0.22, "explosion": 0.48, "pickup": 0.20, "whoosh": 0.25,
    }
    dur = float(duration) if duration and duration > 0.02 else dur_map[p]
    n = max(64, int(sr * dur))
    out: list[float] = []
    phase = 0.0
    lp = 0.0
    for i in range(n):
        t = i / sr
        u = i / max(1, n - 1)
        env = math.exp(-u * 6.0)
        if p == "ui_hover":
            freq = (720.0 + 180.0 * u) * jit
            val = math.sin(2.0 * math.pi * freq * t) * math.exp(-u * 7.5)
        elif p == "ui_confirm":
            freq = (520.0 if u < 0.4 else 780.0) * jit
            val = (0.7 * math.sin(2.0 * math.pi * freq * t) + 0.3 * math.sin(4.0 * math.pi * freq * t)) * math.exp(-u * 5.0)
        elif p == "ui_back":
            freq = (540.0 - 220.0 * u) * jit
            val = math.sin(2.0 * math.pi * freq * t) * math.exp(-u * 6.0)
        elif p == "ui_deny":
            freq = (180.0 - 30.0 * u) * jit
            val = (1.0 if math.sin(2.0 * math.pi * freq * t) >= 0 else -1.0) * 0.55 * math.exp(-u * 4.5)
        elif p == "hit_light":
            freq = (240.0 * (1.0 - 0.65 * u) + 60.0) * jit
            val = (0.6 * math.sin(2.0 * math.pi * freq * t) + 0.4 * rng.uniform(-1.0, 1.0)) * math.exp(-u * 9.0)
        elif p == "hit_heavy":
            freq = (130.0 * (1.0 - 0.6 * u) + 38.0) * jit
            val = math.tanh(2.2 * (0.75 * math.sin(2.0 * math.pi * freq * t) + 0.45 * rng.uniform(-1.0, 1.0))) * math.exp(-u * 5.5)
        elif p == "parry_clang":
            val = (0.5 * math.sin(2.0 * math.pi * 1180.0 * jit * t) + 0.35 * math.sin(2.0 * math.pi * 2390.0 * jit * t) + 0.25 * math.sin(2.0 * math.pi * 3710.0 * jit * t)) * math.exp(-u * 4.2)
        elif p == "jump":
            phase += 2.0 * math.pi * ((240.0 + 520.0 * (u ** 0.7)) * jit) / sr
            val = math.sin(phase) * math.exp(-u * 4.0)
        elif p == "land":
            phase += 2.0 * math.pi * ((160.0 * (1.0 - 0.7 * u) + 40.0) * jit) / sr
            val = (0.7 * math.sin(phase) + 0.3 * rng.uniform(-1.0, 1.0)) * math.exp(-u * 8.5)
        elif p == "footstep":
            lp = 0.72 * lp + 0.28 * rng.uniform(-1.0, 1.0)
            val = (0.65 * lp + 0.35 * math.sin(2.0 * math.pi * 115.0 * jit * t)) * math.exp(-u * 10.0)
        elif p == "laser":
            phase += 2.0 * math.pi * ((1500.0 * math.exp(-u * 2.5) + 180.0) * jit) / sr
            val = (0.6 * math.sin(phase) + 0.4 * ((phase / math.pi) % 2.0 - 1.0)) * math.exp(-u * 3.8)
        elif p == "explosion":
            lp = 0.85 * lp + 0.15 * rng.uniform(-1.0, 1.0)
            val = math.tanh(1.8 * (lp + 0.5 * math.sin(2.0 * math.pi * 55.0 * jit * t))) * math.exp(-u * 3.6)
        elif p == "pickup":
            freq = (587.0 if u < 0.33 else (880.0 if u < 0.66 else 1175.0)) * jit
            val = (0.8 * math.sin(2.0 * math.pi * freq * t) + 0.2 * math.sin(4.0 * math.pi * freq * t)) * math.exp(-u * 3.5)
        else:  # whoosh
            lp = 0.80 * lp + 0.20 * rng.uniform(-1.0, 1.0)
            val = lp * math.sin(math.pi * u) * 1.1 * (0.5 + 0.5 * env)
        out.append(val)
    return out


def _variant_paths(out_path: Path, variations: int) -> list[Path]:
    if variations <= 1:
        return [out_path]
    m = re.match(r"^(.*_)(\d+)$", out_path.stem)
    if m:
        prefix, start_num, width = m.group(1), int(m.group(2)), max(2, len(m.group(2)))
    else:
        prefix, start_num, width = f"{out_path.stem}_", 1, 2
    ext = out_path.suffix or ".wav"
    return [out_path.parent / f"{prefix}{start_num + i:0{width}d}{ext}" for i in range(variations)]


def _safe_output_path(out_path: str | Path, proj_root: Path) -> Path:
    """Resolve an output path strictly within `proj_root` and block protected `.ags/` writes."""
    if out_path is None or not str(out_path).strip():
        raise ValueError("Output path must be a non-empty path inside the project root")
    root_res = proj_root.resolve()
    raw = Path(out_path)
    resolved = (raw if raw.is_absolute() else (root_res / raw)).resolve()
    if not resolved.is_relative_to(root_res):
        raise ValueError(f"Output path escapes project root: {out_path}")
    if resolved == root_res:
        raise ValueError(f"Output path cannot be the project root directory: {out_path}")
    rel = resolved.relative_to(root_res)
    parts = tuple(p.lower() for p in rel.parts)
    if len(parts) >= 2 and parts[0] == ".ags" and parts[1] in ("state", "cli.py"):
        raise ValueError(f"Refusing to write inside protected AGS path: {rel.as_posix()}")
    return resolved


def _safe_input_path(in_path: str | Path, proj_root: Path) -> Path:
    """Resolve an input path strictly within `proj_root`."""
    if in_path is None or not str(in_path).strip():
        raise ValueError("Input path must be a non-empty path inside the project root")
    root_res = proj_root.resolve()
    raw = Path(in_path)
    resolved = (raw if raw.is_absolute() else (root_res / raw)).resolve()
    if not resolved.is_relative_to(root_res):
        raise ValueError(f"Input path escapes project root: {in_path}")
    return resolved


def synth_sfx(
    preset: str, out_path: str | Path, variations: int = 1, seed: int = 42,
    duration: float | None = None, root: Path | None = None,
) -> dict[str, Any]:
    """Synthesize 48kHz clip-free 16-bit PCM WAV SFX preset(s) and verify with `check_audio()`."""
    p = preset.strip().lower()
    if p not in SFX_PRESETS:
        raise ValueError(f"Unknown synth-sfx preset '{preset}' (choices: {', '.join(SFX_PRESETS)})")
    proj_root = find_project_root(root)
    base = _safe_output_path(out_path, proj_root)
    paths = [_safe_output_path(fp, proj_root) for fp in _variant_paths(base, max(1, int(variations)))]
    peak_target = -6.5 if p == "ui_hover" else -3.5
    emitted: list[dict[str, Any]] = []
    for idx, fp in enumerate(paths):
        rng = random.Random(int(seed) + idx * 997)
        samples = _render_sfx_preset(p, rng, sr=48000, duration=duration)
        _write_wav_pcm16(fp, samples, sample_rate=48000, peak_dbfs=peak_target)
        qa = check_audio(fp, root=proj_root, loop=False)
        emitted.append({"path": str(fp).replace("\\", "/"), "qa_status": qa["status"], "metrics": qa["metrics"]})
    all_ok = all(e["qa_status"] != "FAIL" for e in emitted)
    return {"status": "PASS" if all_ok else "FAIL", "operation": "synth-sfx", "preset": p, "files": emitted}


def generate_svg_icon(kind: str, out_path: str | Path, root: Path | None = None, size: int = 64) -> dict[str, Any]:
    """Emit a palette-locked pure-stdlib SVG icon reading hexes from `design/art/style-bible.yaml`."""
    k = kind.strip().lower()
    if k not in SVG_ICON_KINDS:
        raise ValueError(f"Unknown svg-icon kind '{kind}' (choices: {', '.join(SVG_ICON_KINDS)})")
    proj_root = find_project_root(root)
    dest = _safe_output_path(out_path, proj_root)
    sb, _ = load_style_bible(proj_root)
    pal = sb.get("palette") if isinstance(sb.get("palette"), dict) else {}
    bg = resolve_palette_hex(pal, ("ui", "background"), "#141622")
    fg = resolve_palette_hex(pal, ("foreground",), "#E8DFD1")
    acc = resolve_palette_hex(pal, ("accent",), "#FF6B35")
    dng = resolve_palette_hex(pal, ("danger",), "#E63946")
    shapes = {
        "reticle": f'<circle cx="32" cy="32" r="20" fill="none" stroke="{fg}" stroke-width="3"/><circle cx="32" cy="32" r="4" fill="{acc}"/><path d="M32 6v10M32 48v10M6 32h10M48 32h10" stroke="{fg}" stroke-width="3"/>',
        "heart": f'<path d="M32 54L12 34a12 12 0 0 1 17-17l3 3 3-3a12 12 0 0 1 17 17z" fill="{dng}" stroke="{fg}" stroke-width="2.5"/>',
        "shield": f'<path d="M32 6l22 8v16c0 14-9 23-22 28C19 53 10 44 10 30V14z" fill="{bg}" stroke="{acc}" stroke-width="3"/>',
        "sword": f'<path d="M48 10L24 34l6 6L54 16zM20 32l12 12-4 4-4-4-10 10-4-4 10-10-4-4z" fill="{fg}" stroke="{acc}" stroke-width="2"/>',
        "coin": f'<circle cx="32" cy="32" r="22" fill="{acc}" stroke="{fg}" stroke-width="3"/><circle cx="32" cy="32" r="14" fill="none" stroke="{bg}" stroke-width="2"/>',
        "panel-9slice": f'<path d="M8 2h48l6 6v48l-6 6H8l-6-6V8z" fill="{bg}" stroke="{acc}" stroke-width="3"/><path d="M12 6h40l4 4v44l-4 4H12l-4-4V10z" fill="none" stroke="{fg}" stroke-width="1.5" opacity="0.6"/>',
        "badge": f'<polygon points="32,6 54,18 54,46 32,58 10,46 10,18" fill="{bg}" stroke="{acc}" stroke-width="3"/><polygon points="32,16 37,27 49,28 40,36 42,48 32,42 22,48 24,36 15,28 27,27" fill="{fg}"/>',
    }
    sz = max(1, int(size))
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{sz}" height="{sz}" viewBox="0 0 64 64">{shapes[k]}</svg>\n'
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(svg, encoding="utf-8")
    return {"status": "PASS", "operation": "svg-icon", "kind": k, "path": str(dest).replace("\\", "/"), "palette": {"bg": bg, "fg": fg, "accent": acc}}


def build_contact_sheet(
    inputs: list[str | Path], out_path: str | Path, cols: int = 4, pad: int = 4,
    bg: tuple[int, int, int, int] = (26, 29, 38, 255), root: Path | None = None,
) -> dict[str, Any]:
    """Pure-Python RGBA PNG compositor stitching input PNGs onto a neutral inspection grid."""
    proj_root = find_project_root(root)
    dest = _safe_output_path(out_path, proj_root)
    decoded: list[tuple[int, int, bytearray]] = []
    for raw_in in inputs:
        p = _safe_input_path(raw_in, proj_root)
        if not p.is_file():
            return {"status": "FAIL", "operation": "contact-sheet", "error": f"Input PNG not found: {raw_in}"}
        w, h, rgba, _ = decode_png_rgba(p)
        decoded.append((w, h, rgba))
    if not decoded:
        return {"status": "FAIL", "operation": "contact-sheet", "error": "No input PNGs supplied"}
    cw = max(d[0] for d in decoded)
    ch = max(d[1] for d in decoded)
    cols = max(1, min(int(cols), len(decoded)))
    rows = (len(decoded) + cols - 1) // cols
    out_w = cols * cw + (cols + 1) * pad
    out_h = rows * ch + (rows + 1) * pad
    canvas = bytearray(bytes(bg) * (out_w * out_h))
    for idx, (iw, ih, rgba) in enumerate(decoded):
        r_i, c_i = divmod(idx, cols)
        ox = pad + c_i * (cw + pad) + (cw - iw) // 2
        oy = pad + r_i * (ch + pad) + (ch - ih) // 2
        for y in range(ih):
            s_off = y * iw * 4
            d_off = ((oy + y) * out_w + ox) * 4
            for x in range(iw):
                sp, dp = s_off + x * 4, d_off + x * 4
                a = rgba[sp + 3]
                if a == 255:
                    canvas[dp : dp + 4] = rgba[sp : sp + 4]
                elif a > 0:
                    inv = 255 - a
                    canvas[dp] = (rgba[sp] * a + canvas[dp] * inv) // 255
                    canvas[dp + 1] = (rgba[sp + 1] * a + canvas[dp + 1] * inv) // 255
                    canvas[dp + 2] = (rgba[sp + 2] * a + canvas[dp + 2] * inv) // 255
                    canvas[dp + 3] = 255
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(encode_png_rgba(out_w, out_h, canvas))
    return {"status": "PASS", "operation": "contact-sheet", "path": str(dest).replace("\\", "/"), "width": out_w, "height": out_h, "count": len(decoded)}


def clean_sprite(
    input_path: str | Path, out_path: str | Path, root: Path | None = None,
    gutter: int = 2, force_missing: bool = False,
) -> dict[str, Any]:
    """Tier-B sprite cleanup (opaque-corner flood-fill, fringe/pixel_art alpha, CIE Lab quantize, gutter+extrusion)."""
    proj_root = find_project_root(root)
    src = _safe_input_path(input_path, proj_root)
    dst = _safe_output_path(out_path, proj_root)
    tools = detect_workshop_tools()
    if force_missing or (not tools["available"]["pillow"] and not tools["available"]["imagemagick"]):
        return {"status": "TOOL_MISSING", "operation": "clean-sprite", "missing_tool": "pillow|imagemagick", "install_hint": tools["install_hints"].get("clean-sprite", "pip install pillow")}
    if not src.is_file():
        return {"status": "FAIL", "operation": "clean-sprite", "error": f"Input not found: {input_path}"}
    dst.parent.mkdir(parents=True, exist_ok=True)
    sb, _ = load_style_bible(proj_root)
    s2d = sb.get("sprites_2d") if isinstance(sb.get("sprites_2d"), dict) else {}
    render_mode, cc = str(s2d.get("render_mode") or "hd_hand_painted").lower(), s2d.get("cell_px")
    max_de = float(((sb.get("palette") or {}) if isinstance(sb.get("palette"), dict) else {}).get("max_delta_e") or 28.0)
    if tools["available"]["pillow"]:
        from PIL import Image
        with Image.open(src) as im:
            rgba = im.convert("RGBA")
            cpx = (int(cc[0]), int(cc[1])) if isinstance(cc, list) and len(cc) == 2 and all(str(v).isdigit() and int(v) > 0 for v in cc) and rgba.width % int(cc[0]) == 0 and rgba.height % int(cc[1]) == 0 else None
            ow, oh, cleaned = clean_sprite_rgba(*rgba.size, bytearray(rgba.tobytes()), gutter=gutter, render_mode=render_mode, pal_entries=parse_palette_entries(sb), max_de=max_de, cell_px=cpx)
            Image.frombytes("RGBA", (ow, oh), bytes(cleaned)).save(dst, "PNG")
        return {"status": "PASS", "operation": "clean-sprite", "tool": "pillow", "path": str(dst).replace("\\", "/"), "width": ow, "height": oh}
    try:
        proc = subprocess.run([str(tools["paths"]["imagemagick"]), str(src), "-fuzz", "6%", "-fill", "none", "-draw", "color 0,0 floodfill", "-bordercolor", "none", "-border", str(max(2, int(gutter))), str(dst)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"status": "FAIL", "operation": "clean-sprite", "tool": "imagemagick", "error": str(exc)}
    if proc.returncode != 0:
        return {"status": "FAIL", "operation": "clean-sprite", "tool": "imagemagick", "error": (proc.stderr or proc.stdout).strip()}
    return {"status": "PASS", "operation": "clean-sprite", "tool": "imagemagick", "path": str(dst).replace("\\", "/")}


def master_audio(
    input_path: str | Path, out_path: str | Path, kind: str = "auto",
    loop_fade_ms: int = 0, root: Path | None = None, force_missing: bool = False,
) -> dict[str, Any]:
    """Tier-B duration-aware FFmpeg mastering (<1.5s Peak+HPF+5ms fade vs >=1.5s EBU R128 loudnorm)."""
    eff_kind = str(kind).strip().lower()
    if eff_kind not in AUDIO_MASTER_KINDS:
        raise ValueError(f"Unknown master-audio kind '{kind}' (choices: {', '.join(AUDIO_MASTER_KINDS)})")
    proj_root = find_project_root(root)
    src = _safe_input_path(input_path, proj_root)
    dst = _safe_output_path(out_path, proj_root)
    tools = detect_workshop_tools()
    if force_missing or not tools["available"]["ffmpeg"]:
        return {"status": "TOOL_MISSING", "operation": "master-audio", "missing_tool": "ffmpeg", "install_hint": tools["install_hints"].get("master-audio", "Install FFmpeg")}
    if not src.is_file():
        return {"status": "FAIL", "operation": "master-audio", "error": f"Input not found: {input_path}"}
    qmetrics = (check_audio(src, root=proj_root).get("metrics") or {}) if src.suffix.lower() in (".wav", ".ogg") else {}
    ffmpeg_bin = str(tools["paths"]["ffmpeg"])
    ffprobe_bin = tools["paths"].get("ffprobe") or shutil.which("ffprobe")
    probed_pk: float | None = None
    vol_probed = False
    if eff_kind == "auto":
        dur = float(qmetrics.get("duration_ms") or 0.0)
        if dur <= 0.0:
            probed_dur, probed_pk, vol_probed = probe_audio_duration_ms(src, ffmpeg_bin, ffprobe_bin, runner=subprocess.run)
            dur = float(probed_dur or 0.0)
        eff_kind = "sfx" if (dur > 0 and dur < 1500.0) else "music"
    if eff_kind in ("sfx", "ui"):
        target_pk = -6.0 if eff_kind == "ui" else -3.0
        lim_lin = 0.501 if eff_kind == "ui" else 0.708
        meas_pk = qmetrics.get("peak_dbfs")
        if not isinstance(meas_pk, (int, float)):
            meas_pk = probed_pk if vol_probed else probe_audio_ffmpeg_stats(src, ffmpeg_bin, runner=subprocess.run)[1]
        gain_db = max(-18.0, min(24.0, target_pk - float(meas_pk))) if isinstance(meas_pk, (int, float)) and meas_pk > -60.0 else 0.0
        vol_flt = f",volume={gain_db:.2f}dB" if abs(gain_db) >= 0.1 else ""
        af = f"highpass=f=60,silenceremove=start_periods=1:start_threshold=-45dB{vol_flt},alimiter=limit={lim_lin}:level=false,areverse,afade=t=in:d=0.005,areverse"
    else:
        target_lufs = -22.0 if eff_kind == "ambience" else -16.0
        af = f"loudnorm=I={target_lufs}:TP=-1.0:LRA=11"
        if loop_fade_ms > 0:
            fd = f"{loop_fade_ms / 1000.0:.3f}"
            af += f",afade=t=in:d={fd},areverse,afade=t=in:d={fd},areverse"
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        proc = subprocess.run([str(tools["paths"]["ffmpeg"]), "-y", "-i", str(src), "-af", af, "-ar", "48000", str(dst)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"status": "FAIL", "operation": "master-audio", "error": str(exc)}
    if proc.returncode != 0:
        return {"status": "FAIL", "operation": "master-audio", "error": (proc.stderr or proc.stdout).strip()}
    return {"status": "PASS", "operation": "master-audio", "kind": eff_kind, "path": str(dst).replace("\\", "/")}


def clean_3d(
    input_path: str | Path, out_path: str | Path | None = None, category: str = "prop",
    make_lods: bool = True, root: Path | None = None, force_missing: bool = False,
) -> dict[str, Any]:
    """Tier-B Blender headless 3D mesh cleaner archiving originals to `design/assets/raw/`."""
    cat = str(category).strip().lower()
    if cat not in CLEAN_3D_CATEGORIES:
        raise ValueError(f"Unknown clean-3d category '{category}' (choices: {', '.join(CLEAN_3D_CATEGORIES)})")
    proj_root = find_project_root(root)
    src = _safe_input_path(input_path, proj_root)
    dst = _safe_output_path(src.with_suffix(".glb") if out_path is None else out_path, proj_root)
    tools = detect_workshop_tools()
    if force_missing or not tools["available"]["blender"]:
        return {"status": "TOOL_MISSING", "operation": "clean-3d", "missing_tool": "blender", "install_hint": tools["install_hints"].get("clean-3d", "Install Blender 3.6+/4.x LTS")}
    if not src.is_file():
        return {"status": "FAIL", "operation": "clean-3d", "error": f"Input not found: {input_path}"}
    tt_path = _safe_output_path(proj_root / "production" / "qa" / "evidence" / f"{dst.stem}_turntable.png", proj_root)
    sb, _ = load_style_bible(proj_root)
    a3 = sb.get("assets_3d") if isinstance(sb.get("assets_3d"), dict) else {}
    max_tris = int(a3.get("env_chunk_max_tris" if cat == "env" else f"{cat}_max_tris", {"hero": 15000, "prop": 3000, "env": 40000}[cat]))
    try:
        with staged_3d_export(src, dst, tt_path, proj_root / "design" / "assets" / "raw", make_lods) as (backup, model, image):
            script = build_clean_3d_bpy_script(src, model, image, max_tris=max_tris, pivot_rule=str(a3.get("pivot_rule", "bottom_center")), make_lods=make_lods)
            script_path = model.parent / "clean.py"
            script_path.write_text(script, encoding="utf-8")
            proc = subprocess.run([str(tools["paths"]["blender"]), "--background", "--python-exit-code", "1", "--python", str(script_path)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180, check=False)
            if proc.returncode:
                raise ValueError((proc.stderr or proc.stdout or f"Blender exited with code {proc.returncode}").strip())
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return {"status": "FAIL", "operation": "clean-3d", "error": str(exc)}
    return {"status": "PASS", "operation": "clean-3d", "backup": str(backup).replace("\\", "/"), "path": str(dst).replace("\\", "/"), "turntable": str(tt_path).replace("\\", "/")}


def run_media_process(operation: str, params: dict[str, Any] | None = None, root: Path | None = None) -> dict[str, Any]:
    """Unified dispatcher for CLI & MCP `ags_media_process`."""
    op = operation.strip().lower()
    p = params or {}
    if op == "tools": return {"status": "PASS", "operation": "tools", **detect_workshop_tools()}
    if op == "synth-sfx": return synth_sfx(str(p.get("preset") or "ui_confirm"), str(p.get("out") or "assets/audio/sfx_ui_confirm_01.wav"), variations=int(p.get("variations", 1)), seed=int(p.get("seed", 42)), duration=p.get("duration"), root=root)
    if op == "svg-icon": return generate_svg_icon(str(p.get("kind") or "badge"), str(p.get("out") or "assets/ui/icon_badge.svg"), root=root, size=int(p.get("size", 64)))
    if op == "contact-sheet": return build_contact_sheet(list(p.get("inputs") or []), str(p.get("out") or "production/qa/evidence/sheet_contact.png"), cols=int(p.get("cols", 4)), pad=int(p.get("pad", 4)), root=root)
    if op == "clean-sprite": return clean_sprite(str(p.get("input") or ""), str(p.get("out") or ""), root=root, gutter=int(p.get("gutter", 2)))
    if op == "master-audio": return master_audio(str(p.get("input") or ""), str(p.get("out") or ""), kind=str(p.get("kind") or "auto"), loop_fade_ms=int(p.get("loop_fade_ms", 0)), root=root)
    if op == "clean-3d": return clean_3d(str(p.get("input") or ""), p.get("out"), category=str(p.get("category") or "prop"), make_lods=bool(p.get("make_lods", True)), root=root)
    raise ValueError(f"Unknown media process operation: {operation}")
