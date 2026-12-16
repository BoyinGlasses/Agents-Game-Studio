"""Internal pure-stdlib binary codecs (PNG, CIE Lab LUT, glTF math/headers, WAV RIFF) for AGS v4 media modules."""

from __future__ import annotations

import array
import base64
import datetime as _dt
import hashlib
import io
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path
from typing import Any

PNG_SIG = b"\x89PNG\r\n\x1a\n"

SRGB_TO_LIN: tuple[float, ...] = tuple(
    (c / 255.0) / 12.92 if (c / 255.0) <= 0.04045 else (((c / 255.0) + 0.055) / 1.055) ** 2.4
    for c in range(256)
)
LSTAR_LUT: tuple[float, ...] = tuple(
    max(0.0, min(1.0, (1.16 * ((i / 4095.0) ** (1.0 / 3.0)) - 0.16) if (i / 4095.0) > 0.008856 else (9.033 * (i / 4095.0))))
    for i in range(4096)
)
_LAB_555_CACHE: dict[int, tuple[float, float, float]] = {}


def _lab_f(t: float) -> float:
    return t ** (1.0 / 3.0) if t > 0.008856 else (7.787 * t + 16.0 / 116.0)


def rgb_to_lab(r: int, g: int, b: int) -> tuple[float, float, float]:
    """Convert 8-bit sRGB to CIE Lab via 5-5-5 quantized cache (<=32,768 buckets)."""
    key = ((r >> 3) << 10) | ((g >> 3) << 5) | (b >> 3)
    cached = _LAB_555_CACHE.get(key)
    if cached is not None:
        return cached
    rl, gl, bl = SRGB_TO_LIN[r], SRGB_TO_LIN[g], SRGB_TO_LIN[b]
    x = (0.4124564 * rl + 0.3575761 * gl + 0.1804375 * bl) / 0.95047
    y = 0.2126729 * rl + 0.7151522 * gl + 0.0721750 * bl
    z = (0.0193339 * rl + 0.1191920 * gl + 0.9503041 * bl) / 1.08883
    fx, fy, fz = _lab_f(x), _lab_f(y), _lab_f(z)
    lab = (116.0 * fy - 16.0, 500.0 * (fx - fy), 200.0 * (fy - fz))
    _LAB_555_CACHE[key] = lab
    return lab


def delta_e76(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def hex_to_lab(hex_str: str) -> tuple[float, float, float] | None:
    s = hex_str.strip().lstrip("#")
    if len(s) == 3:
        s = "".join(ch * 2 for ch in s)
    if len(s) < 6:
        return None
    try:
        return rgb_to_lab(int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
    except ValueError:
        return None


def parse_palette_entries(sb: dict[str, Any]) -> list[tuple[tuple[int, int, int], tuple[float, float, float]]]:
    """Extract `((r,g,b), lab)` pairs from a parsed `style-bible.yaml` dict."""
    pal = sb.get("palette") if isinstance(sb.get("palette"), dict) else {}
    entries: list[tuple[tuple[int, int, int], tuple[float, float, float]]] = []
    for k, vals in pal.items():
        if k == "max_delta_e" or not isinstance(vals, list):
            continue
        for hx in vals:
            s = str(hx).strip().lstrip("#")
            if len(s) == 3:
                s = "".join(c * 2 for c in s)
            if len(s) >= 6 and (lab := hex_to_lab(s)) is not None:
                try:
                    entries.append(((int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)), lab))
                except ValueError:
                    pass
    return entries


def read_png_dimensions(source: Path | bytes) -> tuple[int, int] | None:
    """Read `(width, height)` from a PNG header; return None if invalid PNG."""
    try:
        raw = source if isinstance(source, (bytes, bytearray)) else source.read_bytes()[:33]
    except OSError:
        return None
    if len(raw) < 24 or raw[:8] != PNG_SIG or raw[12:16] != b"IHDR":
        return None
    w, h = struct.unpack(">II", raw[16:24])
    return (w, h) if (w > 0 and h > 0) else None


def _png_chunk(ctype: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF)


def encode_png_rgba(width: int, height: int, rgba: bytes | bytearray) -> bytes:
    """Pure-stdlib RGBA PNG encoder."""
    row_len = width * 4
    raw = bytearray((row_len + 1) * height)
    for y in range(height):
        dst = y * (row_len + 1)
        raw[dst] = 0
        src = y * row_len
        raw[dst + 1 : dst + 1 + row_len] = rgba[src : src + row_len]
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return PNG_SIG + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + _png_chunk(b"IEND", b"")


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    return a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)


def decode_png_stdlib(raw: bytes, stride: int = 1) -> tuple[int, int, bytearray, list[str]]:
    """Pure-stdlib PNG decoder supporting 1/2/4/8/16-bit and color types 0,2,3(PLTE+tRNS),4,6."""
    if len(raw) < 33 or raw[:8] != PNG_SIG:
        raise ValueError("Not a valid PNG signature")
    pos = 8
    ihdr: bytes | None = None
    plte = b""
    trns = b""
    idats: list[bytes] = []
    while pos + 12 <= len(raw):
        clen, ctype = struct.unpack_from(">I4s", raw, pos)
        cstart, cend = pos + 8, pos + 8 + clen
        if cend + 4 > len(raw):
            break
        chunk = raw[cstart:cend]
        if ctype == b"IHDR":
            ihdr = chunk
        elif ctype == b"PLTE":
            plte = chunk
        elif ctype == b"tRNS":
            trns = chunk
        elif ctype == b"IDAT":
            idats.append(chunk)
        elif ctype == b"IEND":
            break
        pos = cend + 4
    if ihdr is None or len(ihdr) < 13:
        raise ValueError("Missing PNG IHDR chunk")
    w, h, bd, ct, _comp, _flt, interlace = struct.unpack(">IIBBBBB", ihdr[:13])
    stride = max(1, stride)
    out_w, out_h = (w + stride - 1) // stride, (h + stride - 1) // stride
    if interlace == 1:
        return out_w, out_h, bytearray(out_w * out_h * 4), ["Adam7 interlaced PNG: stdlib fallback skips reconstruction"]
    ch_map = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
    if ct not in ch_map or bd not in (1, 2, 4, 8, 16):
        raise ValueError(f"Unsupported PNG color_type={ct} bit_depth={bd}")
    channels = ch_map[ct]
    bpp = max(1, (channels * bd) // 8)
    row_bytes = (w * channels * bd + 7) // 8
    raw_scan = zlib.decompress(b"".join(idats))
    rgba = bytearray(out_w * out_h * 4)
    prev = bytearray(row_bytes)
    trns_gray = struct.unpack(">H", trns[:2])[0] if (ct == 0 and len(trns) >= 2) else None
    trns_rgb = struct.unpack(">HHH", trns[:6]) if (ct == 2 and len(trns) >= 6) else None
    max_sub = (1 << bd) - 1 if bd < 8 else 255
    idx_out = off = 0
    for y in range(h):
        if off >= len(raw_scan):
            break
        ftype = raw_scan[off]
        off += 1
        cur = bytearray(raw_scan[off : off + row_bytes])
        off += row_bytes
        if len(cur) < row_bytes:
            cur.extend(bytes(row_bytes - len(cur)))
        if ftype == 1:
            for i in range(bpp, row_bytes):
                cur[i] = (cur[i] + cur[i - bpp]) & 0xFF
        elif ftype == 2:
            for i in range(row_bytes):
                cur[i] = (cur[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(row_bytes):
                cur[i] = (cur[i] + (((cur[i - bpp] if i >= bpp else 0) + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(row_bytes):
                a = cur[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa = p - a if p >= a else a - p
                pb = p - b if p >= b else b - p
                pc = p - c if p >= c else c - p
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                cur[i] = (cur[i] + pr) & 0xFF
        elif ftype != 0:
            raise ValueError(f"Invalid PNG filter type {ftype}")
        prev = cur
        if y % stride != 0:
            continue
        if ct == 6 and bd == 8 and stride == 1:
            rgba[idx_out : idx_out + w * 4] = cur[: w * 4]
            idx_out += w * 4
            continue
        for x in range(0, w, stride):
            if ct == 6:
                p = x * (4 if bd == 8 else 8)
                r, g, b, a = (cur[p], cur[p + 1], cur[p + 2], cur[p + 3]) if bd == 8 else (cur[p], cur[p + 2], cur[p + 4], cur[p + 6])
            elif ct == 2:
                if bd == 8:
                    p = x * 3
                    r, g, b = cur[p], cur[p + 1], cur[p + 2]
                    a = 0 if (trns_rgb is not None and (r, g, b) == trns_rgb) else 255
                else:
                    r16, g16, b16 = struct.unpack_from(">HHH", cur, x * 6)
                    r, g, b = r16 >> 8, g16 >> 8, b16 >> 8
                    a = 0 if (trns_rgb is not None and (r16, g16, b16) == trns_rgb) else 255
            elif ct == 4:
                p = x * (2 if bd == 8 else 4)
                r = g = b = cur[p]
                a = cur[p + (1 if bd == 8 else 2)]
            elif ct == 0:
                if bd == 16:
                    v16 = struct.unpack_from(">H", cur, x * 2)[0]
                    r = g = b = v16 >> 8
                    a = 0 if (trns_gray is not None and v16 == trns_gray) else 255
                else:
                    rv = cur[x] if bd == 8 else ((cur[(x * bd) >> 3] >> (8 - bd - ((x * bd) & 7))) & max_sub)
                    r = g = b = (rv * 255) // max_sub
                    a = 0 if (trns_gray is not None and rv == trns_gray) else 255
            else:
                pi = cur[x] if bd == 8 else ((cur[(x * bd) >> 3] >> (8 - bd - ((x * bd) & 7))) & max_sub)
                po = pi * 3
                r, g, b = (plte[po], plte[po + 1], plte[po + 2]) if po + 3 <= len(plte) else (0, 0, 0)
                a = trns[pi] if pi < len(trns) else 255
            rgba[idx_out : idx_out + 4] = bytes((r, g, b, a))
            idx_out += 4
    return out_w, out_h, rgba, []


def decode_png_rgba(source: Path | bytes, stride: int = 1, force_stdlib: bool = False) -> tuple[int, int, bytearray, list[str]]:
    """Decode PNG to RGBA bytearray using Pillow fast-path if installed, else pure-stdlib fallback."""
    raw = source if isinstance(source, (bytes, bytearray)) else source.read_bytes()
    if len(raw) < 24 or raw[:8] != PNG_SIG:
        raise ValueError("Not a valid PNG signature")
    warns: list[str] = []
    if len(raw) >= 29 and raw[12:16] == b"IHDR" and raw[28] == 1:
        warns.append("Adam7 interlaced PNG (prefer non-interlaced for runtime streaming)")
    if not force_stdlib:
        try:
            from PIL import Image

            with Image.open(io.BytesIO(raw)) as im:
                if im.mode.startswith("I;16") or im.mode == "I":
                    if not (len(raw) >= 29 and raw[12:16] == b"IHDR" and raw[28] == 1):
                        w, h, rgba, sw = decode_png_stdlib(raw, stride=stride)
                        return w, h, rgba, (sw if sw else warns)
                    im = im.point(lambda v: (v >> 8) & 0xFF, "L")
                im_rgba = im.convert("RGBA")
                w, h = im_rgba.size
                if stride > 1:
                    im_rgba = im_rgba.resize((max(1, (w + stride - 1) // stride), max(1, (h + stride - 1) // stride)), Image.Resampling.NEAREST)
                    w, h = im_rgba.size
                return w, h, bytearray(im_rgba.tobytes()), warns
        except Exception:
            pass
    w, h, rgba, sw = decode_png_stdlib(raw, stride=stride)
    return w, h, rgba, (sw if sw else warns)


def mat4_mul(a: list[float], b: list[float]) -> list[float]:
    out = [0.0] * 16
    for c in range(4):
        bc = c * 4
        for r in range(4):
            out[bc + r] = a[r] * b[bc] + a[4 + r] * b[bc + 1] + a[8 + r] * b[bc + 2] + a[12 + r] * b[bc + 3]
    return out


def trs_to_mat4(node: dict[str, Any]) -> list[float]:
    mat = node.get("matrix")
    if isinstance(mat, list) and len(mat) == 16:
        return [float(v) for v in mat]
    t = node.get("translation") or [0.0, 0.0, 0.0]
    r = node.get("rotation") or [0.0, 0.0, 0.0, 1.0]
    s = node.get("scale") or [1.0, 1.0, 1.0]
    x, y, z, w = float(r[0]), float(r[1]), float(r[2]), float(r[3])
    sx, sy, sz = float(s[0]), float(s[1]), float(s[2])
    xx, yy, zz = x * x, y * y, z * z
    xy, xz, yz = x * y, x * z, y * z
    wx, wy, wz = w * x, w * y, w * z
    return [
        (1.0 - 2.0 * (yy + zz)) * sx, (2.0 * (xy + wz)) * sx, (2.0 * (xz - wy)) * sx, 0.0,
        (2.0 * (xy - wz)) * sy, (1.0 - 2.0 * (xx + zz)) * sy, (2.0 * (yz + wx)) * sy, 0.0,
        (2.0 * (xz + wy)) * sz, (2.0 * (yz - wx)) * sz, (1.0 - 2.0 * (xx + yy)) * sz, 0.0,
        float(t[0]), float(t[1]), float(t[2]), 1.0,
    ]


def transform_pt(m: list[float], p: tuple[float, float, float]) -> tuple[float, float, float]:
    x, y, z = p
    return (
        m[0] * x + m[4] * y + m[8] * z + m[12],
        m[1] * x + m[5] * y + m[9] * z + m[13],
        m[2] * x + m[6] * y + m[10] * z + m[14],
    )


def probe_image_dims(data: bytes) -> tuple[int, int] | None:
    """Inspect PNG, KTX2, WebP, or JPEG image headers for `(width, height)`."""
    if len(data) >= 24 and data[:8] == PNG_SIG and data[12:16] == b"IHDR":
        return struct.unpack(">II", data[16:24])
    if len(data) >= 28 and data[:12] == b"\xabKTX 20\xbb\r\n\x1a\n":
        return struct.unpack("<II", data[20:28])
    if len(data) >= 30 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        ck = data[12:16]
        if ck == b"VP8X":
            return 1 + (data[24] | (data[25] << 8) | (data[26] << 16)), 1 + (data[27] | (data[28] << 8) | (data[29] << 16))
        if ck == b"VP8 ":
            w, h = struct.unpack("<HH", data[26:30])
            return w & 0x3FFF, h & 0x3FFF
        if ck == b"VP8L":
            bits = struct.unpack("<I", data[21:25])[0]
            return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    if len(data) >= 4 and data[:2] == b"\xff\xd8":
        pos = 2
        while pos + 9 <= len(data):
            if data[pos] != 0xFF:
                pos += 1
                continue
            mk = data[pos + 1]
            if mk == 0xFF:
                pos += 1
                continue
            if mk == 0x00 or mk in (0xD8, 0xD9) or (0xD0 <= mk <= 0xD7):
                pos += 2
                continue
            if mk in (0xC0, 0xC1, 0xC2, 0xC3, 0xC9, 0xCA, 0xCB):
                h, w = struct.unpack(">HH", data[pos + 5 : pos + 9])
                return w, h
            pos += 2 + max(2, struct.unpack(">H", data[pos + 2 : pos + 4])[0])
    return None


def parse_wav_samples(raw: bytes) -> tuple[int, int, int, int, array.array, float, float]:
    """Parse RIFF WAV (8/16/24/32 PCM + 32-bit IEEE_FLOAT) into C-speed `array` + `(scale, bias)`."""
    if len(raw) < 44 or raw[:4] != b"RIFF" or raw[8:12] != b"WAVE":
        raise ValueError("Invalid RIFF/WAVE header")
    end = 8 + struct.unpack_from("<I", raw, 4)[0]
    if end > len(raw):
        raise ValueError("Truncated RIFF/WAVE file")
    fmt_tag = channels = sample_rate = bits = 0
    pcm = b""
    pos = 12
    while pos < end:
        if pos + 8 > end:
            raise ValueError("Truncated WAV chunk header")
        cid = raw[pos : pos + 4]
        csz = struct.unpack_from("<I", raw, pos + 4)[0]
        if pos + 8 + csz > end:
            raise ValueError("Truncated WAV chunk")
        body = raw[pos + 8 : pos + 8 + csz]
        if cid == b"fmt " and len(body) >= 16:
            fmt_tag, channels, sample_rate, _, _, bits = struct.unpack_from("<HHIIHH", body, 0)
            if fmt_tag == 0xFFFE and len(body) >= 26:
                fmt_tag = struct.unpack_from("<H", body, 24)[0]
        elif cid == b"data":
            pcm = body
        pos += 8 + csz + (csz & 1)
    if not pcm or channels < 1 or sample_rate < 1:
        raise ValueError("Missing WAV fmt/data chunk")
    if bits < 8 or len(pcm) % (channels * (bits // 8)):
        raise ValueError("Incomplete WAV frame")
    swap = sys.byteorder != "little"
    if fmt_tag == 3 and bits == 32:
        arr = array.array("f")
        arr.frombytes(pcm)
        if swap:
            arr.byteswap()
        return fmt_tag, channels, sample_rate, bits, arr, 1.0, 0.0
    if fmt_tag == 1 and bits == 16:
        arr = array.array("h")
        arr.frombytes(pcm)
        if swap:
            arr.byteswap()
        return fmt_tag, channels, sample_rate, bits, arr, 1.0 / 32768.0, 0.0
    if fmt_tag == 1 and bits == 8:
        arr = array.array("B")
        arr.frombytes(pcm)
        return fmt_tag, channels, sample_rate, bits, arr, 1.0 / 128.0, -128.0
    if fmt_tag == 1 and bits == 32:
        arr = array.array("i")
        arr.frombytes(pcm)
        if swap:
            arr.byteswap()
        return fmt_tag, channels, sample_rate, bits, arr, 1.0 / 2147483648.0, 0.0
    if fmt_tag == 1 and bits == 24:
        nsamp = len(pcm) // 3
        buf = bytearray(nsamp * 4)
        mv = memoryview(pcm)
        buf[1::4], buf[2::4], buf[3::4] = mv[0::3], mv[1::3], mv[2::3]
        arr = array.array("i")
        arr.frombytes(buf)
        if swap:
            arr.byteswap()
        return fmt_tag, channels, sample_rate, bits, arr, 1.0 / 2147483648.0, 0.0
    raise ValueError(f"Unsupported WAV format={fmt_tag} bits={bits}")


def compute_frame_stats(
    rgba: bytearray, img_w: int, fx: int, fy: int, fw: int, fh: int,
    pal_labs: list[tuple[float, float, float]], max_de: float,
) -> dict[str, Any]:
    """Compute per-frame 3-band RGB histograms, opaque bounds, pivot, semi-alpha/halo, mixels, and Lab palette match."""
    min_x, min_y, max_x, max_y = fw, fh, -1, -1
    opaque = semi = halo = sum_x = in_pal = 0
    coords: list[tuple[int, int, int, int]] = []
    runs: list[int] = []
    for ly in range(fh):
        ro = ((fy + ly) * img_w + fx) * 4
        prev_c: tuple[int, int, int] | None = None
        run_len = 0
        for lx in range(fw):
            p = ro + lx * 4
            r, g, b, a = rgba[p], rgba[p + 1], rgba[p + 2], rgba[p + 3]
            if 1 <= a <= 254:
                semi += 1
                if a < 180 and r > 220 and g > 220 and b > 220:
                    halo += 1
            if a >= 128:
                opaque += 1
                sum_x += lx
                if lx < min_x: min_x = lx
                if lx > max_x: max_x = lx
                if ly < min_y: min_y = ly
                if ly > max_y: max_y = ly
                coords.append((ly, r, g, b))
                if pal_labs and min(delta_e76(rgb_to_lab(r, g, b), pl) for pl in pal_labs) <= max_de:
                    in_pal += 1
                c = (r, g, b)
                if c == prev_c:
                    run_len += 1
                else:
                    if run_len > 0: runs.append(run_len)
                    prev_c, run_len = c, 1
            elif run_len > 0:
                runs.append(run_len)
                prev_c, run_len = None, 0
        if run_len > 0:
            runs.append(run_len)
    if opaque == 0:
        return {"empty": True, "opaque": 0, "semi": semi, "halo": halo}
    bh = max(1, max_y - min_y + 1)
    hists = [[0] * 64, [0] * 64, [0] * 64]
    bcnt = [0, 0, 0]
    for ly, r, g, b in coords:
        ry = (ly - min_y) / bh
        bi = 0 if ry < (1.0 / 3.0) else (1 if ry < (2.0 / 3.0) else 2)
        hists[bi][((r >> 6) << 4) | ((g >> 6) << 2) | (b >> 6)] += 1
        bcnt[bi] += 1
    even_runs = sum(1 for rn in runs if rn >= 2 and rn % 2 == 0)
    odd_1px = sum(1 for rn in runs if rn == 1)
    mixel_ratio = (odd_1px / len(runs)) if (len(runs) >= 8 and even_runs >= len(runs) * 0.5) else 0.0
    return {
        "empty": False, "opaque": opaque, "semi": semi, "halo": halo, "height": bh, "foot_y": max_y,
        "cx": sum_x / opaque, "hists": [[c / max(1, bcnt[i]) for c in hists[i]] for i in range(3)],
        "in_pal_pct": (100.0 * in_pal / opaque) if pal_labs else 100.0, "mixel_ratio": mixel_ratio,
    }


def _median(vals: list[float]) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    m = len(s)
    return s[m // 2] if (m & 1) else 0.5 * (s[m // 2 - 1] + s[m // 2])


def _frame_pair_diff(a: bytes, b: bytes) -> float:
    """Normalized pixel/silhouette difference over opaque union in [0.0, 1.0]."""
    union = 0
    diff = 0.0
    for p in range(0, len(a), 4):
        oa = a[p + 3] >= 128
        ob = b[p + 3] >= 128
        if oa or ob:
            union += 1
            if oa != ob:
                diff += 1.0
            else:
                diff += (abs(a[p] - b[p]) + abs(a[p + 1] - b[p + 1]) + abs(a[p + 2] - b[p + 2])) / 765.0
    return (diff / union) if union else 0.0


def analyze_sprite_continuity(
    rgba: bytearray,
    img_w: int,
    cols: int,
    rows: int,
    ox: int,
    oy: int,
    fw: int,
    fh: int,
    allow_burst: bool = False,
) -> tuple[dict[str, Any], list[str]]:
    """Measure multi-frame sprite coverage, centroids, adjacent diffs, and loop-seam continuity."""
    total_cells = cols * rows
    step = max(1, math.isqrt((fw * fh) // 2048)) if fw * fh > 4096 else 1
    xs = range(0, fw, step)
    ys = range(0, fh, step)
    cell_samples = len(xs) * len(ys)

    coverages: list[float] = []
    centroids: list[list[float] | None] = []
    blank_frames: list[int] = []
    active: list[tuple[int, bytes, float, float]] = []

    idx = 0
    for r_i in range(rows):
        for c_i in range(cols):
            fx, fy = ox + c_i * fw, oy + r_i * fh
            buf = bytearray(cell_samples * 4)
            out_p = opaque = sum_x = sum_y = 0
            for ly in ys:
                ro = ((fy + ly) * img_w + fx) * 4
                for lx in xs:
                    p = ro + lx * 4
                    buf[out_p : out_p + 4] = rgba[p : p + 4]
                    if rgba[p + 3] >= 128:
                        opaque += 1
                        sum_x += lx
                        sum_y += ly
                    out_p += 4
            if opaque == 0 and step > 1:
                for ly in range(fh):
                    ro = ((fy + ly) * img_w + fx) * 4
                    if max(rgba[ro + 3 : ro + fw * 4 : 4], default=0) >= 128:
                        for lx in range(fw):
                            if rgba[ro + lx * 4 + 3] >= 128:
                                opaque += 1
                                sum_x += lx
                                sum_y += ly
            cov = (100.0 * opaque / (fw * fh if (step > 1 and opaque > 0 and sum(buf[3::4]) == 0) else max(1, cell_samples))) if cell_samples else 0.0
            coverages.append(round(cov, 2))
            if opaque == 0:
                centroids.append(None)
                blank_frames.append(idx)
            else:
                cx, cy = sum_x / opaque, sum_y / opaque
                centroids.append([round(cx, 2), round(cy, 2)])
                active.append((idx, bytes(buf), cx, cy))
            idx += 1

    warns: list[str] = []
    if blank_frames and active:
        warns.append(
            f"SPRITE_BLANK_FRAME: empty frame cell(s) {blank_frames} in {total_cells}-cell sprite sheet"
        )

    adj_deltas: list[float] = []
    adj_pairs: list[tuple[int, int]] = []
    cshifts: list[float] = []
    scale_dim = float(max(1, fw, fh))
    for i in range(len(active) - 1):
        i0, b0, cx0, cy0 = active[i]
        i1, b1, cx1, cy1 = active[i + 1]
        adj_deltas.append(_frame_pair_diff(b0, b1))
        adj_pairs.append((i0, i1))
        cshifts.append(math.hypot(cx1 - cx0, cy1 - cy0))

    med_adj = _median(adj_deltas)
    max_adj = max(adj_deltas, default=0.0)
    sorted_adj = sorted(adj_deltas)
    # 33rd-percentile reference resists one bad interior frame inflating 2 adjacent transitions in 3-5 frame sheets.
    ref_adj = sorted_adj[(len(sorted_adj) - 1) // 3] if sorted_adj else 0.0
    jump_ratio = (max_adj / max(ref_adj, 0.08)) if max_adj > 0.0 else 0.0

    max_cshift_px = max(cshifts, default=0.0)
    sorted_cs = sorted(cshifts)
    ref_cs_norm = (sorted_cs[(len(sorted_cs) - 1) // 3] / scale_dim) if sorted_cs else 0.0
    max_cs_norm = max_cshift_px / scale_dim

    if len(active) >= 2:
        last_i, last_b, lcx, lcy = active[-1]
        first_i, first_b, fcx, fcy = active[0]
        seam_delta = _frame_pair_diff(last_b, first_b)
        seam_cshift_px = math.hypot(fcx - lcx, fcy - lcy)
    else:
        last_i = first_i = 0
        seam_delta = seam_cshift_px = 0.0

    seam_ratio = (seam_delta / max(med_adj, 0.08)) if seam_delta > 0.0 else 0.0
    med_cs_norm = (_median(cshifts) / scale_dim) if cshifts else 0.0
    seam_cs_norm = seam_cshift_px / scale_dim

    if not allow_burst:
        if len(active) >= 3:
            pop_by_diff = (max_adj >= 0.35 and jump_ratio >= 2.2) or max_adj >= 0.75
            pop_by_centroid = max_cs_norm >= 0.18 and max_cs_norm >= 2.5 * max(ref_cs_norm, 0.04)
            if pop_by_diff or pop_by_centroid:
                p_idx = (
                    max(range(len(adj_deltas)), key=lambda k: adj_deltas[k])
                    if pop_by_diff
                    else max(range(len(cshifts)), key=lambda k: cshifts[k])
                )
                a_i, b_i = adj_pairs[p_idx]
                warns.append(
                    f"SPRITE_CONTINUITY_POP: abrupt frame jump {a_i}->{b_i} "
                    f"(delta={adj_deltas[p_idx]:.3f}, ratio={jump_ratio:.2f}x, centroid_shift={cshifts[p_idx]:.1f}px)"
                )
            if (
                (seam_delta >= 0.35 and seam_ratio >= 2.0)
                or (seam_cs_norm >= 0.15 and seam_cs_norm >= 2.5 * max(med_cs_norm, 0.03))
            ):
                warns.append(
                    f"SPRITE_LOOP_SEAM_SNAP: jarring loop seam {last_i}->{first_i} "
                    f"(delta={seam_delta:.3f}, ratio={seam_ratio:.2f}x median={med_adj:.3f}, centroid_shift={seam_cshift_px:.1f}px)"
                )
        elif len(active) == 2 and max_adj >= 0.85 and max_cs_norm >= 0.25:
            warns.append(
                f"SPRITE_CONTINUITY_POP: abrupt frame jump {adj_pairs[0][0]}->{adj_pairs[0][1]} "
                f"(delta={max_adj:.3f}, centroid_shift={max_cshift_px:.1f}px)"
            )

    metrics = {
        "total_cells": total_cells,
        "active_frames": len(active),
        "blank_frames": blank_frames,
        "coverage_pct_per_frame": coverages,
        "centroids": centroids,
        "adjacent_deltas": [round(d, 4) for d in adj_deltas],
        "median_adjacent_delta": round(med_adj, 4),
        "max_adjacent_delta": round(max_adj, 4),
        "max_adjacent_jump_ratio": round(jump_ratio, 3),
        "max_centroid_shift_px": round(max_cshift_px, 2),
        "loop_seam_delta": round(seam_delta, 4),
        "loop_seam_ratio": round(seam_ratio, 3),
    }
    return metrics, warns


def extract_gltf_summary(tpath: Path) -> dict[str, Any]:
    """Parse .glb/.gltf 2.0 scene hierarchy, world AABB, attributes, skins, and embedded image dimensions."""
    raw = tpath.read_bytes()
    bin_chunk = b""
    if tpath.suffix.lower() == ".glb":
        if len(raw) < 20 or raw[:4] != b"glTF":
            raise ValueError("Invalid GLB magic header")
        ver = struct.unpack_from("<I", raw, 4)[0]
        if ver != 2:
            raise ValueError(f"Unsupported GLB version {ver}")
        pos, gltf = 12, {}
        while pos + 8 <= len(raw):
            clen, ctype = struct.unpack_from("<II", raw, pos)
            body = raw[pos + 8 : pos + 8 + clen]
            if ctype == 0x4E4F534A: gltf = json.loads(body.decode("utf-8"))
            elif ctype == 0x004E4942: bin_chunk = body
            pos += 8 + clen
    else:
        gltf = json.loads(raw.decode("utf-8-sig"))

    nodes, meshes, accessors, scenes = gltf.get("nodes") or [], gltf.get("meshes") or [], gltf.get("accessors") or [], gltf.get("scenes") or []
    ident = [1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0]
    scene_idx = gltf.get("scene")
    scene_idx = scene_idx if isinstance(scene_idx, int) and not isinstance(scene_idx, bool) else 0
    active_scene = scenes[scene_idx] if scenes and 0 <= scene_idx < len(scenes) else (scenes[0] if scenes else {})
    roots = [int(i) for i in ((active_scene if isinstance(active_scene, dict) else {}).get("nodes") or [])]
    if not roots and nodes:
        kids = {int(c) for n in nodes for c in (n.get("children") or [])}
        roots = [i for i in range(len(nodes)) if i not in kids]

    unapplied_scales: list[str] = []
    total_tris = 0
    mat_ids: set[int] = set()
    wmin, wmax = [float("inf")] * 3, [float("-inf")] * 3
    has_bounds = missing_norm = missing_uv = missing_skin_attrs = False

    def visit(nidx: int, parent_m: list[float], anc_scales: list[str]) -> None:
        nonlocal total_tris, has_bounds, missing_norm, missing_uv, missing_skin_attrs
        if not (0 <= nidx < len(nodes)):
            return
        node = nodes[nidx]
        wm = mat4_mul(parent_m, trs_to_mat4(node))
        sv = node.get("scale")
        node_scales = list(anc_scales)
        if isinstance(sv, list) and len(sv) == 3 and any(abs(float(v) - 1.0) > 0.01 for v in sv):
            node_scales.append(f"Node {nidx} has unapplied scale {sv}")
        if "mesh" in node and 0 <= int(node["mesh"]) < len(meshes):
            for s_msg in node_scales:
                if s_msg not in unapplied_scales:
                    unapplied_scales.append(s_msg)
            is_skinned = "skin" in node
            for prim in meshes[int(node["mesh"])].get("primitives") or []:
                attrs = prim.get("attributes") or {}
                if "NORMAL" not in attrs: missing_norm = True
                if "TEXCOORD_0" not in attrs: missing_uv = True
                if is_skinned and ("JOINTS_0" not in attrs or "WEIGHTS_0" not in attrs): missing_skin_attrs = True
                if "material" in prim: mat_ids.add(int(prim["material"]))
                pmode = int(prim.get("mode", 4))
                if "indices" in prim and 0 <= int(prim["indices"]) < len(accessors):
                    cnt = int(accessors[int(prim["indices"])].get("count") or 0)
                    total_tris += (cnt // 3) if pmode == 4 else (max(0, cnt - 2) if pmode in (5, 6) else 0)
                elif "POSITION" in attrs and 0 <= int(attrs["POSITION"]) < len(accessors):
                    cnt = int(accessors[int(attrs["POSITION"])].get("count") or 0)
                    total_tris += (cnt // 3) if pmode == 4 else (max(0, cnt - 2) if pmode in (5, 6) else 0)
                if "POSITION" in attrs and 0 <= int(attrs["POSITION"]) < len(accessors):
                    acc = accessors[int(attrs["POSITION"])]
                    amin, amax = acc.get("min"), acc.get("max")
                    if isinstance(amin, list) and isinstance(amax, list) and len(amin) == 3 and len(amax) == 3:
                        has_bounds = True
                        for cx in (amin[0], amax[0]):
                            for cy in (amin[1], amax[1]):
                                for cz in (amin[2], amax[2]):
                                    wx, wy, wz = transform_pt(wm, (float(cx), float(cy), float(cz)))
                                    wmin[0], wmin[1], wmin[2] = min(wmin[0], wx), min(wmin[1], wy), min(wmin[2], wz)
                                    wmax[0], wmax[1], wmax[2] = max(wmax[0], wx), max(wmax[1], wy), max(wmax[2], wz)
        for ch in node.get("children") or []:
            visit(int(ch), wm, node_scales)

    for r_i in roots:
        visit(r_i, ident, [])

    buffers = gltf.get("buffers") or []
    buf_cache: dict[int, bytes] = {}

    def _get_buffer_bytes(bidx: int) -> bytes:
        if bidx in buf_cache:
            return buf_cache[bidx]
        data_b = bin_chunk if (bidx == 0 and bin_chunk) else b""
        if not data_b and 0 <= bidx < len(buffers):
            buri = buffers[bidx].get("uri")
            if isinstance(buri, str):
                if buri.startswith("data:") and "," in buri:
                    data_b = base64.b64decode(buri.split(",", 1)[1])
                elif (tpath.parent / buri).is_file():
                    data_b = (tpath.parent / buri).read_bytes()
        buf_cache[bidx] = data_b
        return data_b

    bviews = gltf.get("bufferViews") or []
    tex_dims: list[tuple[int, int, int]] = []
    for ii, img in enumerate(gltf.get("images") or []):
        idata = b""
        if "bufferView" in img and 0 <= int(img["bufferView"]) < len(bviews):
            bv = bviews[int(img["bufferView"])]
            bblob = _get_buffer_bytes(int(bv.get("buffer", 0)))
            boff = int(bv.get("byteOffset", 0))
            idata = bblob[boff : boff + int(bv.get("byteLength", 0))]
        elif isinstance(img.get("uri"), str):
            uri = img["uri"]
            idata = base64.b64decode(uri.split(",", 1)[1]) if (uri.startswith("data:") and "," in uri) else ((tpath.parent / uri).read_bytes()[:65536] if (tpath.parent / uri).is_file() else b"")
        dims = probe_image_dims(idata) if idata else None
        if dims:
            tex_dims.append((ii, dims[0], dims[1]))

    return {
        "total_tris": total_tris, "materials": len(mat_ids), "has_bounds": has_bounds,
        "world_min_y": wmin[1] if has_bounds else 0.0, "height_m": (wmax[1] - wmin[1]) if has_bounds else 0.0,
        "missing_norm": missing_norm, "missing_uv": missing_uv, "missing_skin_attrs": missing_skin_attrs,
        "skin_joint_counts": [len(sk.get("joints") or []) for sk in (gltf.get("skins") or [])],
        "unapplied_scales": unapplied_scales, "tex_dims": tex_dims,
    }


_COMBAT_SFX_RE = re.compile(
    r"(?:^|[_\-\s])(hit|slash|impact|attack|parry|boss|explosion)(?:$|[_\-\s\d])",
    re.I,
)


def _tukey_window(n: int, alpha: float = 0.25) -> tuple[float, ...]:
    if n <= 1:
        return (1.0,) * max(0, n)
    edge = max(1, int(alpha * (n - 1) * 0.5))
    w = [1.0] * n
    for i in range(edge):
        v = 0.5 * (1.0 - math.cos(math.pi * i / edge))
        w[i] = v
        w[n - 1 - i] = v
    return tuple(w)


_TUKEY_1024: tuple[float, ...] = _tukey_window(1024, 0.25)


def _rfft_power_1024(samples: list[float]) -> list[float]:
    """Pure-stdlib iterative radix-2 FFT returning 513-bin power spectrum for real input."""
    n = 1024
    m = min(len(samples), n)
    if m == 0:
        return [0.0] * (n // 2 + 1)
    mean = sum(samples[:m]) / m
    win = _TUKEY_1024 if m == n else _tukey_window(m, 0.25)
    a = [complex((samples[i] - mean) * win[i]) if i < m else 0j for i in range(n)]
    j = 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j ^= bit
        if i < j:
            a[i], a[j] = a[j], a[i]
    length = 2
    while length <= n:
        half = length >> 1
        ang = -2.0 * math.pi / length
        wlen = complex(math.cos(ang), math.sin(ang))
        for i in range(0, n, length):
            w = 1.0 + 0j
            for k in range(half):
                u = a[i + k]
                v = a[i + k + half] * w
                a[i + k] = u + v
                a[i + k + half] = u - v
                w *= wlen
        length <<= 1
    return [z.real * z.real + z.imag * z.imag for z in a[: n // 2 + 1]]


def analyze_audio_spectral_craft(
    arr: array.array,
    channels: int,
    sample_rate: int,
    scale: float,
    bias: float,
    first_active: int,
    peak_dbfs: float,
    rms_dbfs: float,
) -> dict[str, float]:
    """Estimate 3-band spectral energy (sub/mid/high), crest factor, tonal dominance, and flatness."""
    n_frames = len(arr) // max(1, channels)
    crest_db = max(0.0, peak_dbfs - rms_dbfs) if rms_dbfs > -119.0 and peak_dbfs > -119.0 else 0.0
    zero = {
        "sub_pct": 0.0, "mid_pct": 0.0, "high_pct": 0.0,
        "crest_factor_db": round(crest_db, 2), "tonal_dominance": 0.0, "spectral_flatness": 0.0,
    }
    if n_frames == 0 or first_active >= len(arr) or rms_dbfs <= -119.0:
        return zero

    start_fr = first_active // channels
    # Pick loudest active channel so inverted-phase stereo cannot cancel to zero.
    best_ch = 0
    if channels > 1:
        probe_end = min(n_frames, start_fr + 512)
        ch_energy = [
            sum(abs(arr[fr * channels + c] + bias) for fr in range(start_fr, probe_end))
            for c in range(channels)
        ]
        best_ch = max(range(channels), key=lambda c: ch_energy[c])

    decim = max(1, sample_rate // 22050)
    eff_sr = sample_rate / decim
    win_frames = 1024 * decim

    scan_step = max(1, (n_frames - start_fr) // 2048)
    pk_fr = start_fr
    pk_val = -1.0
    for fr in range(start_fr, n_frames, scan_step):
        v = abs(arr[fr * channels + best_ch] + bias)
        if v > pk_val:
            pk_val, pk_fr = v, fr

    starts = [start_fr]
    pk_start = max(start_fr, pk_fr - win_frames // 4)
    if pk_start - start_fr > win_frames // 2 and pk_start < n_frames:
        starts.append(pk_start)

    pwr = [0.0] * 513
    for st in starts:
        end_fr = min(n_frames, st + win_frames)
        win: list[float] = []
        if decim == 2:
            for fr in range(st, end_fr, 2):
                v0 = (arr[fr * channels + best_ch] + bias) * scale
                if fr + 1 < n_frames:
                    v1 = (arr[(fr + 1) * channels + best_ch] + bias) * scale
                    win.append(0.5 * (v0 + v1))
                else:
                    win.append(v0)
        else:
            for fr in range(st, end_fr, decim):
                win.append((arr[fr * channels + best_ch] + bias) * scale)
        p = _rfft_power_1024(win[:1024])
        for k in range(513):
            pwr[k] += p[k]

    df = eff_sr / 1024.0
    sub = mid = high = 0.0
    band_bins: list[tuple[int, float]] = []
    for k, v in enumerate(pwr):
        f = k * df
        if 20.0 <= f <= 8000.0:
            band_bins.append((k, v))
            if f < 150.0:
                sub += v
            elif f < 2000.0:
                mid += v
            else:
                high += v
    tot = sub + mid + high
    if tot <= 0.0 or not band_bins:
        return zero
    k_max = max(band_bins, key=lambda kv: kv[1])[0]
    tonal = sum(v for k, v in band_bins if abs(k - k_max) <= 2) / tot
    eps = tot * 1e-12
    flat = math.exp(sum(math.log(v + eps) for _, v in band_bins) / len(band_bins)) / (tot / len(band_bins))
    return {
        "sub_pct": round(sub / tot, 4),
        "mid_pct": round(mid / tot, 4),
        "high_pct": round(high / tot, 4),
        "crest_factor_db": round(crest_db, 2),
        "tonal_dominance": round(min(1.0, tonal), 4),
        "spectral_flatness": round(max(0.0, min(1.0, flat)), 4),
    }


def check_audio_craft_warnings(stem: str, metrics: dict[str, Any], loop: bool = False) -> list[str]:
    """Emit advisory warning when a combat/impact SFX is an unlayered flat pure-sine tone."""
    stem_l = stem.lower()
    if loop or stem_l.startswith(("bgm_", "mus_", "amb_")) or not _COMBAT_SFX_RE.search(stem_l):
        return []
    if float(metrics.get("rms_dbfs", -120.0)) < -45.0:
        return []
    sc = metrics.get("spectral_craft")
    if not isinstance(sc, dict):
        return []
    if sc.get("tonal_dominance", 0.0) > 0.92 and sc.get("high_pct", 1.0) < 0.02 and sc.get("crest_factor_db", 99.0) < 4.5:
        return [
            f"AUDIO_THIN_PURE_TONE: combat SFX '{stem}' is a flat single-frequency tone "
            f"(tonal_dominance={sc['tonal_dominance']:.2f}, high_pct={sc['high_pct']:.3f}, "
            f"crest_factor_db={sc['crest_factor_db']:.1f}); layer 4-zone Transient / Body / Sub / Tail"
        ]
    return []


def analyze_wav_metrics(raw: bytes) -> dict[str, Any]:
    """Compute peak/RMS dBFS, DC offset, duration, leading silence, loop seam, and spectral craft."""
    fmt_tag, channels, sample_rate, bits, arr, scale, bias = parse_wav_samples(raw)
    n = len(arr)
    peak = max(abs((max(arr) + bias) * scale), abs((min(arr) + bias) * scale))
    dc = ((sum(arr) / n) + bias) * scale
    # Average energy across every frame and channel so a stride cannot skip a channel or lock onto a zero crossing.
    centered = (v + bias for v in arr) if bias else arr
    rms = math.sqrt(sum(v * v for v in centered) / n) * scale
    peak_dbfs = 20.0 * math.log10(peak) if peak > 1e-9 else -120.0
    rms_dbfs = 20.0 * math.log10(rms) if rms > 1e-9 else -120.0
    dur_ms = (n // channels) * 1000.0 / sample_rate
    thresh = 0.005 / scale
    first_active = next((i for i, v in enumerate(arr) if abs(v + bias) >= thresh), n)
    lead_ms = (first_active // channels) * 1000.0 / sample_rate
    seam_delta = max(abs((arr[c] - arr[n - channels + c]) * scale) for c in range(channels))
    spectral_craft = analyze_audio_spectral_craft(arr, channels, sample_rate, scale, bias, first_active, peak_dbfs, rms_dbfs)
    return {
        "format_tag": fmt_tag, "bits": bits, "channels": channels, "sample_rate_hz": sample_rate,
        "duration_ms": round(dur_ms, 2), "peak_dbfs": round(peak_dbfs, 2), "rms_dbfs": round(rms_dbfs, 2),
        "dc_offset": dc, "leading_silence_ms": round(lead_ms, 2), "loop_seam_delta": round(seam_delta, 4),
        "spectral_craft": spectral_craft,
    }


_REVERSE_BITS = bytes(int(f"{v:08b}"[::-1], 2) for v in range(256))


def _ogg_page_metrics(tpath: Path) -> dict[str, Any]:
    """Check complete pages even when a decoder silently accepts a playable prefix."""
    expected: dict[int, tuple[int, bool]] = {}
    audio_serial = None
    rate = pre_skip = samples = 0
    with tpath.open("rb") as source:
        while header := source.read(27):
            if len(header) != 27 or not header.startswith(b"OggS\x00"):
                raise ValueError("Invalid OGG page header")
            flags, granule, serial, sequence = struct.unpack_from("<BqII", header, 5)
            lacing = source.read(header[26])
            size = sum(lacing)
            body = source.read(size)
            if len(lacing) != header[26] or len(body) != size:
                raise ValueError("Truncated OGG page")
            # Ogg uses the unreflected CRC-32 polynomial with zero initial and final values.
            page = header[:22] + bytes(4) + header[26:] + lacing + body
            crc = zlib.crc32(page.translate(_REVERSE_BITS), 0xFFFFFFFF) ^ 0xFFFFFFFF
            if crc.to_bytes(4, "big").translate(_REVERSE_BITS) != header[22:26]:
                raise ValueError("OGG page CRC mismatch")
            if flags & 2 and serial not in expected:
                expected[serial] = (0, False)
                if audio_serial is None:
                    if body.startswith(b"OpusHead") and len(body) >= 19:
                        # Opus granules include pre-skip and always use a 48 kHz clock.
                        audio_serial, rate, pre_skip = serial, 48000, struct.unpack_from("<H", body, 10)[0]
                    elif body.startswith(b"\x01vorbis") and len(body) >= 30:
                        audio_serial, rate = serial, struct.unpack_from("<I", body, 12)[0]
            if flags & ~7 or expected.get(serial) != (sequence, bool(flags & 1)):
                raise ValueError("Invalid OGG page sequence or continuation")
            expected[serial] = (sequence + 1, lacing.endswith(b"\xff"))
            if flags & 4:
                if lacing.endswith(b"\xff"):
                    raise ValueError("Incomplete final OGG packet")
                del expected[serial]
                if serial == audio_serial:
                    samples = granule - pre_skip
    if expected or not rate or samples <= 0:
        raise ValueError("Missing OGG end of stream or invalid audio duration")
    return {"sample_rate_hz": rate, "duration_ms": round(samples * 1000.0 / rate, 2)}


def _ogg_probe_rate(output: str) -> int:
    data = json.loads(output)
    streams = data.get("streams") if isinstance(data, dict) else None
    if not isinstance(streams, list) or not streams or not isinstance(streams[0], dict):
        raise ValueError("no audio stream")
    stream = streams[0]
    rate = int(stream.get("sample_rate") or 0)
    if rate <= 0:
        raise ValueError("invalid audio sample rate")
    return rate


def check_ogg_audio(tpath: Path) -> dict[str, Any]:
    """Report OGG header recognition, stream metadata and audio decode separately."""
    with tpath.open("rb") as source:
        header = source.read(128)
    issues = []
    if len(header) < 64 or not header.startswith(b"OggS"):
        issues.append("Invalid OggS container header")
    elif b"\x01vorbis" not in header and b"OpusHead" not in header:
        issues.append("Missing Vorbis/Opus ID header in OGG stream")
    metrics = {
        "bytes": tpath.stat().st_size, "ogg_header_recognized": not issues, "ogg_container_verified": False,
        "probe_status": "NOT_ASSESSED", "decode_status": "NOT_ASSESSED",
    }
    result = {"kind": "audio", "target": tpath.as_posix(), "status": "FAIL", "metrics": metrics, "issues": issues}
    if issues:
        return result

    path = str(tpath.resolve())
    probe = ["-select_streams", "a:0", "-show_entries", "stream=sample_rate", "-of", "json", path]
    decode = ["-nostdin", "-xerror", "-abort_on", "empty_output", "-i", path, "-map", "0:a:0", "-f", "null", "-"]
    for tool, key, args, timeout in (("ffprobe", "probe_status", probe, 5), ("ffmpeg", "decode_status", decode, 30)):
        executable = shutil.which(tool)
        if not executable:
            if tool == "ffmpeg":
                issues.append("OGG decode not assessed (ffmpeg unavailable)")
            continue
        try:
            proc = subprocess.run([executable, "-v", "error", *args], capture_output=True, encoding="utf-8", errors="replace", timeout=timeout)
            if proc.returncode or proc.stderr.strip():
                raise ValueError(proc.stderr.strip() or f"exit {proc.returncode}")
            if tool == "ffprobe":
                metrics["sample_rate_hz"] = _ogg_probe_rate(proc.stdout)
        except (OSError, subprocess.TimeoutExpired) as exc:
            issues.append(f"OGG validation not assessed ({tool}: {exc})")
            result["status"] = "NOT_ASSESSED"
            return result
        except (ValueError, TypeError, OverflowError) as exc:
            metrics[key] = "FAIL"
            issues.append(f"OGG {tool} failed: {exc}")
            return result
        metrics[key] = "PASS"
    if "PASS" in (metrics["probe_status"], metrics["decode_status"]):
        try:
            metrics.update(_ogg_page_metrics(tpath))
        except ValueError as exc:
            issues.append(str(exc))
            if metrics["decode_status"] == "PASS":
                metrics["decode_status"] = "FAIL"
            return result
    metrics["ogg_container_verified"] = metrics["decode_status"] == "PASS"
    result["status"] = metrics["decode_status"]
    return result


def turntable_quadrant_occupancy(fpath: Path) -> list[float]:
    """Compute non-background silhouette occupancy percentage for each of 4 turntable quadrants."""
    w, h, rgba, _ = decode_png_rgba(fpath)
    bg = (rgba[0], rgba[1], rgba[2])
    bg_transparent = rgba[3] <= 20
    hw, hh = max(1, w // 2), max(1, h // 2)
    occ: list[float] = []
    for qy in (0, 1):
        for qx in (0, 1):
            non_bg = tot = 0
            for y in range(qy * hh, min(h, (qy + 1) * hh)):
                ro = y * w * 4
                for x in range(qx * hw, min(w, (qx + 1) * hw)):
                    p = ro + x * 4
                    tot += 1
                    if rgba[p + 3] > 20 and (
                        bg_transparent or (abs(rgba[p] - bg[0]) + abs(rgba[p + 1] - bg[1]) + abs(rgba[p + 2] - bg[2])) > 18
                    ):
                        non_bg += 1
            occ.append(100.0 * non_bg / max(1, tot))
    return occ


def count_bright_halo_pixels(fpath: Path, skip_emissive: bool = False) -> tuple[int, int, int, int, list[str]]:
    """Decode PNG and count `(width, height, halo_px, semi_px, decode_warns)`."""
    w, h, rgba, dw = decode_png_rgba(fpath)
    halo = semi = 0
    if not skip_emissive:
        for p in range(0, len(rgba), 4):
            if 0 < rgba[p + 3] < 180:
                semi += 1
                if rgba[p] > 220 and rgba[p + 1] > 220 and rgba[p + 2] > 220:
                    halo += 1
    return w, h, halo, semi, dw


def _extrude_region_1px(out: bytearray, img_w: int, rx: int, ry: int, rw: int, rh: int) -> None:
    """Apply 1px RGB edge extrusion (a=0) strictly confined within `(rx, ry, rw, rh)`."""
    extrusions: list[tuple[int, int, int, int]] = []
    x1, y1 = rx + rw, ry + rh
    for y in range(ry, y1):
        for x in range(rx, x1):
            p = (y * img_w + x) * 4
            if out[p + 3] == 0:
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if rx <= nx < x1 and ry <= ny < y1:
                        np = (ny * img_w + nx) * 4
                        if out[np + 3] >= 128:
                            extrusions.append((p, out[np], out[np + 1], out[np + 2]))
                            break
    for p, r, g, b in extrusions:
        out[p], out[p + 1], out[p + 2] = r, g, b


def clean_sprite_rgba(
    w: int, h: int, rgba: bytearray, gutter: int = 2, render_mode: str = "hd_hand_painted",
    pal_entries: list[tuple[tuple[int, int, int], tuple[float, float, float]]] | None = None,
    max_de: float = 28.0, cell_px: tuple[int, int] | None = None,
) -> tuple[int, int, bytearray]:
    """Opaque-corner flood-fill bg removal, fringe/pixel_art alpha cleanup, CIE Lab quantize, gutter + 1px extrusion."""
    buf = bytearray(rgba)
    # 1) Corner flood-fill ONLY from opaque corners (never traverse transparent bg into dark outlines)
    for cx0, cy0 in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        p0 = (cy0 * w + cx0) * 4
        if buf[p0 + 3] <= 128:
            continue
        bg = (buf[p0], buf[p0 + 1], buf[p0 + 2])
        stack = [(cx0, cy0)]
        visited = {(cx0, cy0)}
        while stack:
            cx, cy = stack.pop()
            p = (cy * w + cx) * 4
            if buf[p + 3] > 0 and (abs(buf[p] - bg[0]) + abs(buf[p + 1] - bg[1]) + abs(buf[p + 2] - bg[2])) <= 24:
                buf[p : p + 4] = b"\x00\x00\x00\x00"
                for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
                    if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in visited:
                        visited.add((nx, ny))
                        stack.append((nx, ny))
    # 2) pixel_art binary alpha OR hd dark-matte 1px white-fringe cleanup
    if render_mode == "pixel_art":
        for p in range(0, len(buf), 4):
            a = buf[p + 3]
            if 0 < a < 128:
                buf[p : p + 4] = b"\x00\x00\x00\x00"
            elif 128 <= a < 255:
                buf[p + 3] = 255
    else:
        for y in range(h):
            for x in range(w):
                p = (y * w + x) * 4
                r, g, b, a = buf[p], buf[p + 1], buf[p + 2], buf[p + 3]
                if 0 < a < 180 and r > 220 and g > 220 and b > 220:
                    rep: tuple[int, int, int] | None = None
                    for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                        if 0 <= nx < w and 0 <= ny < h:
                            np = (ny * w + nx) * 4
                            if buf[np + 3] >= 180 and not (buf[np] > 220 and buf[np + 1] > 220 and buf[np + 2] > 220):
                                rep = (buf[np], buf[np + 1], buf[np + 2])
                                break
                    buf[p], buf[p + 1], buf[p + 2] = rep if rep else ((r * a) // 255, (g * a) // 255, (b * a) // 255)
    # 3) CIE Lab palette quantization for opaque pixels exceeding max_delta_e
    if pal_entries:
        qcache: dict[tuple[int, int, int], tuple[int, int, int]] = {}
        for p in range(0, len(buf), 4):
            if buf[p + 3] >= 128:
                key = (buf[p], buf[p + 1], buf[p + 2])
                mapped = qcache.get(key)
                if mapped is None:
                    lab = rgb_to_lab(*key)
                    best_d, best_rgb = 1e9, key
                    for prgb, plab in pal_entries:
                        d = delta_e76(lab, plab)
                        if d < best_d:
                            best_d, best_rgb = d, prgb
                    mapped = best_rgb if best_d > max_de else key
                    qcache[key] = mapped
                buf[p], buf[p + 1], buf[p + 2] = mapped
    # 4) >=2px transparent gutter padding + 1px RGB edge extrusion (a=0 prevents UV bleed)
    pad = max(2, int(gutter))
    cw = ch = 0
    if cell_px is not None and len(cell_px) == 2:
        try:
            cw, ch = int(cell_px[0]), int(cell_px[1])
        except (TypeError, ValueError):
            cw = ch = 0
    if cw > 0 and ch > 0 and w % cw == 0 and h % ch == 0 and (w // cw > 1 or h // ch > 1):
        cols, rows = w // cw, h // ch
        tw, th = cw + pad * 2, ch + pad * 2
        ow, oh = cols * tw, rows * th
        out = bytearray(ow * oh * 4)
        for r_i in range(rows):
            for c_i in range(cols):
                tx, ty = c_i * tw, r_i * th
                sx0, sy0 = c_i * cw, r_i * ch
                for ly in range(ch):
                    src_o = ((sy0 + ly) * w + sx0) * 4
                    dst_o = ((ty + pad + ly) * ow + tx + pad) * 4
                    out[dst_o : dst_o + cw * 4] = buf[src_o : src_o + cw * 4]
                _extrude_region_1px(out, ow, tx, ty, tw, th)
        return ow, oh, out
    ow, oh = w + pad * 2, h + pad * 2
    out = bytearray(ow * oh * 4)
    for y in range(h):
        src_o, dst_o = y * w * 4, ((y + pad) * ow + pad) * 4
        out[dst_o : dst_o + w * 4] = buf[src_o : src_o + w * 4]
    _extrude_region_1px(out, ow, 0, 0, ow, oh)
    return ow, oh, out


def strip_font_comments(text: str, ext: str) -> list[str]:
    """Strip single- and multi-line comments while preserving 1:1 line numbers, CSS `#id` selectors, and `res://` URIs."""
    ext_l = ext.lower()
    hash_comment = ext_l not in (".css", ".uss", ".uxml")
    lua_comment = ext_l in (".lua", ".luau")
    out: list[str] = []
    in_block = False
    for line in text.splitlines():
        buf: list[str] = []
        i, n = 0, len(line)
        quote: str | None = None
        while i < n:
            ch = line[i]
            if in_block:
                if ch == "*" and i + 1 < n and line[i + 1] == "/":
                    in_block = False
                    i += 2
                else:
                    i += 1
                continue
            if quote is not None:
                buf.append(ch)
                if ch == "\\" and i + 1 < n:
                    buf.append(line[i + 1])
                    i += 2
                    continue
                if ch == quote:
                    quote = None
                i += 1
                continue
            if ch in ("'", '"'):
                quote = ch
                buf.append(ch)
                i += 1
                continue
            if ch == "/" and i + 1 < n and line[i + 1] == "*":
                in_block = True
                i += 2
                continue
            if ch == "/" and i + 1 < n and line[i + 1] == "/" and (i == 0 or line[i - 1] != ":"):
                break
            if hash_comment and ch == "#":
                break
            if lua_comment and ch == "-" and i + 1 < n and line[i + 1] == "-":
                break
            buf.append(ch)
            i += 1
        out.append("".join(buf))
    return out


def _has_transparent_border(w: int, h: int, rgba: bytes | bytearray, g: int) -> bool:
    """Return True if all pixels within the outer `g`-pixel border are fully transparent (a == 0)."""
    if g <= 0 or w <= 2 * g or h <= 2 * g:
        return False
    for y in range(g):
        row_t, row_b = y * w, (h - 1 - y) * w
        for x in range(w):
            if rgba[(row_t + x) * 4 + 3] != 0 or rgba[(row_b + x) * 4 + 3] != 0:
                return False
    for y in range(g, h - g):
        row = y * w
        for x in range(g):
            if rgba[(row + x) * 4 + 3] != 0 or rgba[(row + w - 1 - x) * 4 + 3] != 0:
                return False
    return True


_BURST_VFX_PATH_RE = re.compile(r"/(?:vfx|particles|fx)/", re.I)
_BURST_VFX_STEM_RE = re.compile(
    r"(?:^|_)(?:vfx|fx|burst|explosion|explode|particle|particles|hitspark|hit_spark|muzzle|shockwave|blast)(?:_|[0-9]|$)",
    re.I,
)
_EXPLICIT_SHEET_RE = re.compile(r"(?:^sheet_|_(?:sheet|strip|anim)(?:_|$))", re.I)
_UNITY_MULTI_SPRITE_META_RE = re.compile(r"^\s*spriteMode:\s*2\s*$", re.M)
_SPRITE_DISCOVERY_DIRS: tuple[str, ...] = ("/characters/", "/enemies/", "/animations/")


def _has_unity_multi_sprite_meta(fpath: Path) -> bool:
    meta = fpath.with_name(fpath.name + ".meta")
    if not meta.is_file():
        return False
    try:
        text = meta.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return False
    return "TextureImporter:" in text and bool(_UNITY_MULTI_SPRITE_META_RE.search(text))


def is_burst_vfx_sprite(rel_lower: str, stem_lower: str) -> bool:
    """Return True when a sprite path or stem indicates a VFX, burst, particle, or explosion effect."""
    return bool(_BURST_VFX_PATH_RE.search(f"/{rel_lower}") or _BURST_VFX_STEM_RE.search(stem_lower))


def classify_sprite_candidate(
    fpath: Path,
    rel_lower: str,
    stem_lower: str,
    sprite_name_re: re.Pattern[str],
    viewport_name_re: re.Pattern[str],
    sb: dict[str, Any],
) -> tuple[bool, bool]:
    """Return `(is_sprite, allow_burst)` for a PNG candidate during `check_media_all`."""
    if viewport_name_re.search(stem_lower):
        return False, False
    norm = f"/{rel_lower}"
    is_ui = stem_lower.startswith("spr_ui_") or "/ui/" in norm
    if is_ui and not (_EXPLICIT_SHEET_RE.search(stem_lower) or _has_unity_multi_sprite_meta(fpath)):
        return False, False
    s2d = sb.get("sprites_2d") if isinstance(sb.get("sprites_2d"), dict) else {}
    cc = s2d.get("cell_px")
    has_cell_px = isinstance(cc, list) and len(cc) == 2 and all(str(v).isdigit() and int(v) > 0 for v in cc)
    in_sprite_dir = "/sprites/" in norm or (has_cell_px and any(d in norm for d in _SPRITE_DISCOVERY_DIRS))
    if not (sprite_name_re.search(stem_lower) or in_sprite_dir):
        return False, False
    return True, is_burst_vfx_sprite(rel_lower, stem_lower)


def detect_sprite_grid(
    w: int, h: int, rgba: bytes | bytearray, cw: int, ch: int,
) -> tuple[int, int, int, int, int, int] | None:
    """Resolve `(cols, rows, ox, oy, fw, fh)` for exact `cw x ch` cells or `>=2px` transparent-guttered sheets."""
    if cw <= 0 or ch <= 0:
        return None
    if w % cw == 0 and h % ch == 0:
        return w // cw, h // ch, 0, 0, cw, ch
    for g in (2, 3, 4):
        if w % (cw + 2 * g) == 0 and h % (ch + 2 * g) == 0 and _has_transparent_border(w, h, rgba, g):
            return w // (cw + 2 * g), h // (ch + 2 * g), 0, 0, cw + 2 * g, ch + 2 * g
        if w > 2 * g and h > 2 * g and (w - 2 * g) % cw == 0 and (h - 2 * g) % ch == 0 and _has_transparent_border(w, h, rgba, g):
            return (w - 2 * g) // cw, (h - 2 * g) // ch, g, g, cw, ch
    return None


def fast_file_digest(fpath: Path) -> tuple[int, str]:
    """Compute full-file SHA-256 with bounded memory for media of any size."""
    size = fpath.stat().st_size
    h = hashlib.sha256()
    with fpath.open("rb") as fh:
        while chunk := fh.read(1024 * 1024):
            h.update(chunk)
    return size, h.hexdigest()


def check_pbr_data_map(fpath: Path, rel: str) -> dict[str, Any]:
    """Verify PBR data-map PNG header and Linear/Non-Color companion .import/.meta flags."""
    issues: list[str] = []
    dims = read_png_dimensions(fpath)
    if dims is None:
        issues.append(f"{rel}: invalid PNG header")
    for suffix, pat, label in (
        (".import", r"(?:^|\n)\s*[a-z0-9_/]*srgb\s*=\s*1\b", "Godot .import has srgb=1 on PBR data map"),
        (".meta", r"\bsRGBTexture\s*:\s*1\b", "Unity .meta has sRGBTexture: 1 on PBR data map"),
    ):
        side = Path(str(fpath) + suffix)
        if side.is_file() and re.search(pat, side.read_text(encoding="utf-8-sig", errors="replace"), re.I):
            issues.append(f"{rel}: {label} (must be Linear/Non-Color)")
    return {"kind": "pbr_map", "target": rel, "status": "FAIL" if issues else "PASS", "metrics": {"dims": list(dims) if dims else None}, "issues": issues}


def check_turntable_png(fpath: Path, rel: str) -> dict[str, Any]:
    """Verify 4-quadrant silhouette occupancy (>=5% per view) on `*_turntable.png`."""
    try:
        occ = turntable_quadrant_occupancy(fpath)
    except Exception as exc:
        return {"kind": "turntable", "target": rel, "status": "FAIL", "metrics": {}, "issues": [f"PNG decode failed: {exc}"]}
    issues = [f"{rel}: turntable quadrant {i} silhouette occupancy {pct:.1f}% < 5.0%" for i, pct in enumerate(occ) if pct < 5.0]
    return {"kind": "turntable", "target": rel, "status": "FAIL" if issues else "PASS", "metrics": {"quadrant_occupancy_pct": [round(v, 2) for v in occ]}, "issues": issues}


def check_contact_sheet_png(fpath: Path, rel: str) -> dict[str, Any]:
    """Decode `*_contact.png` pixels and fail on corrupt IDAT, empty transparent, or flat-uniform spoofs."""
    try:
        w, h, rgba, dw = decode_png_rgba(fpath)
    except Exception as exc:
        return {"kind": "contact_sheet", "target": rel, "status": "FAIL", "metrics": {}, "issues": [f"{rel}: PNG decode failed ({exc})"]}
    bg = (rgba[0], rgba[1], rgba[2])
    bg_trans = rgba[3] <= 20
    opaque = non_bg = trans = 0
    for p in range(0, len(rgba), 4):
        if rgba[p + 3] > 20:
            opaque += 1
            if bg_trans or (abs(rgba[p] - bg[0]) + abs(rgba[p + 1] - bg[1]) + abs(rgba[p + 2] - bg[2])) > 18:
                non_bg += 1
        else:
            trans += 1
    has_content = opaque > 0 and (non_bg > 0 or (not bg_trans and trans > 0))
    issues = [] if has_content else [f"{rel}: contact sheet is empty or flat-uniform (opaque_px={opaque}, non_bg_px={non_bg})"]
    status = "FAIL" if issues else ("WARN" if dw else "PASS")
    return {
        "kind": "contact_sheet", "target": rel, "status": status,
        "metrics": {"dims": [w, h], "opaque_px": opaque, "non_bg_px": non_bg},
        "issues": issues + dw,
    }


def iter_dir_files(tpath: Path, exts: frozenset[str], skip_dirs: frozenset[str]) -> list[Path]:
    """Walk `tpath` collecting files with suffix in `exts`, skipping `skip_dirs` and `design/assets/raw/`."""
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(tpath):
        dirnames[:] = sorted(d for d in dirnames if d not in skip_dirs)
        dp = Path(dirpath)
        if "/design/assets/raw/" in f"/{dp.resolve().as_posix().lower()}/":
            dirnames[:] = []
            continue
        for fn in sorted(filenames):
            fp = dp / fn
            if fp.suffix.lower() in exts:
                found.append(fp)
    return found


def media_verdict(checks: list[dict[str, Any]]) -> str:
    statuses = {c["status"] for c in checks}
    return next((s for s in ("FAIL", "NOT_ASSESSED", "WARN", "PASS") if s in statuses), "NOT_ASSESSED")


def aggregate_dir_checks(kind: str, tpath: Path, checks: list[dict[str, Any]], extra_metrics: dict[str, int] | None = None) -> dict[str, Any]:
    """Aggregate per-file check dicts for directory/project sweeps into a consistent result shape."""
    status = media_verdict(checks)
    issues = [msg if str(c["target"]) in msg else f"{c['target']}: {msg}" for c in checks for msg in c.get("issues", [])]
    return {"kind": kind, "target": str(tpath).replace("\\", "/"), "status": status, "metrics": {"checked": len(checks), **(extra_metrics or {})}, "issues": issues, "checks": checks}


def load_anchor_frame_stats(
    anchor: str | Path,
    root: Path | None,
    pal_labs: list[tuple[float, float, float]],
    max_de: float,
    force_stdlib: bool = False,
) -> tuple[dict[str, Any] | None, str | None]:
    """Resolve and decode an explicit sprite Master Anchor PNG, returning `(stats, error)`."""
    ap_raw = Path(anchor)
    ap = (Path(root) / ap_raw) if (root is not None and not ap_raw.is_absolute()) else ap_raw
    if not ap.is_file():
        return None, f"Anchor file not found: {anchor}"
    try:
        aw, ah, argba, _ = decode_png_rgba(ap, force_stdlib=force_stdlib)
    except Exception as exc:
        return None, f"Anchor PNG decode failed ({anchor}): {exc}"
    ast = compute_frame_stats(argba, aw, 0, 0, aw, ah, pal_labs, max_de)
    if ast["empty"]:
        return None, f"Anchor PNG is fully transparent: {anchor}"
    return ast, None


def detect_receipt_tools() -> dict[str, bool]:
    """Return available optional media tools (including ffprobe) for media-receipt metadata."""
    try:
        from ags.media_workshop import detect_workshop_tools

        tools = dict(detect_workshop_tools()["available"])
    except Exception:
        tools = {"pillow": False, "imagemagick": False, "ffmpeg": bool(shutil.which("ffmpeg")), "blender": bool(shutil.which("blender"))}
    tools["ffprobe"] = bool(shutil.which("ffprobe"))
    return tools


def write_media_receipt(proj_root: Path, receipt: dict[str, Any]) -> None:
    """Atomically write `.ags/state/media-receipt.json`."""
    from ags.init_cmd import _atomic_write_bytes

    _atomic_write_bytes(
        proj_root / ".ags" / "state" / "media-receipt.json",
        (json.dumps(receipt, indent=2) + "\n").encode("utf-8"),
    )


def finalize_media_receipt(
    proj_root: Path,
    before_hash: str,
    after_hash: str,
    checks: list[dict[str, Any]],
    evidence_pngs: list[str],
    viewport_pngs: list[str],
    write_receipt: bool = True,
) -> dict[str, Any]:
    """Assemble and optionally persist `.ags/state/media-receipt.json` with scan-time invalidation guard."""
    invalidated = after_hash != before_hash
    receipt: dict[str, Any] = {
        "schema_version": 1, "scope": "project",
        "generated_at": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "media_hash": before_hash, "media_hash_after": after_hash, "invalidated": invalidated,
        "verdict": "FAIL" if invalidated else media_verdict(checks),
        "evidence_pngs": [] if invalidated else sorted(set(evidence_pngs)),
        "viewport_pngs": [] if invalidated else sorted(set(viewport_pngs)),
        "checks": checks, "workshop_tools": detect_receipt_tools(),
    }
    if invalidated:
        receipt["errors"] = ["Media inputs changed during scan. Receipt invalidated. Run media check all again on stable inputs."]
    if write_receipt:
        write_media_receipt(proj_root, receipt)
    return receipt


def file_identity(fpath: Path) -> Any:
    """Return cross-platform physical file identity (handles case-insensitive macOS APFS & Windows NTFS)."""
    try:
        st = fpath.stat()
        if st.st_ino:
            return (st.st_dev, st.st_ino)
    except OSError:
        pass
    return os.path.normcase(str(fpath.resolve()))
