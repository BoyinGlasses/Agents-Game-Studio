"""Pure-Python YAML parser, config resolver, and preflight JSON builder."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

RIGOR_ALIASES: dict[str, str] = {
    "jam": "minimal",
    "indie": "standard",
    "studio": "full",
}

RIGOR_EXPANSION: dict[str, dict[str, str]] = {
    "minimal": {
        "modes.workflow": "minimal",
        "docs.density": "terse",
        "qa.level": "minimal",
        "modes.story_granularity": "coarse",
        "modes.review_mode": "solo",
        "team.size": "individual",
    },
    "standard": {
        "modes.workflow": "standard",
        "docs.density": "balanced",
        "qa.level": "standard",
        "modes.story_granularity": "balanced",
        "modes.review_mode": "lean",
        "team.size": "individual",
    },
    "full": {
        "modes.workflow": "full",
        "docs.density": "thorough",
        "qa.level": "full",
        "modes.story_granularity": "fine",
        "modes.review_mode": "full",
        "team.size": "studio",
    },
}

TERMINAL_DEFAULTS: dict[str, str] = {
    "modes.automation": "collaborative",
    "modes.rigor": "minimal",
    "performance.enforce": "warn",
}

ALWAYS_ASK_DEFAULT: list[str] = [
    "scope_changes",
    "file_deletions",
    "schema_changes",
]

LOCALLY_OVERRIDABLE: frozenset[str] = frozenset(
    {
        "modes.review_mode",
        "modes.automation",
        "modes.automation_always_ask",
        "team.size",
        "testing.strict.logic",
        "testing.strict.integration",
        "testing.strict.visual",
        "testing.strict.ui",
        "testing.strict.asset",
        "testing.strict.audio",
        "testing.strict.config",
        "creative.strict_visual_gate",
        "performance.enforce",
        "features.session_state",
        "features.token_budget_warn_at",
        "bridge.port",
        "bridge.host",
        "mcp.enabled",
    }
)

GENRE_CHOICES: tuple[str, ...] = (
    "fighting",
    "rts-4x-sim",
    "rhythm",
    "shooter",
    "open-world-survival",
    "roguelike-arpg",
    "racing-sports",
    "puzzle-imsim",
    "narrative-cozy",
    "mobile-idle-gacha",
    "coop-social-mmo",
    "vr-spatial",
)

GENRE_ALIASES: dict[str, str] = {
    "fighter": "fighting",
    "2d-fighter": "fighting",
    "arena-fighter": "fighting",
    "platform-fighter": "fighting",
    "brawler": "fighting",
    "rts": "rts-4x-sim",
    "4x": "rts-4x-sim",
    "grand-strategy": "rts-4x-sim",
    "colony-sim": "rts-4x-sim",
    "factory": "rts-4x-sim",
    "city-builder": "rts-4x-sim",
    "strategy": "rts-4x-sim",
    "management": "rts-4x-sim",
    "tower-defense": "rts-4x-sim",
    "music": "rhythm",
    "rhythm-action": "rhythm",
    "fps": "shooter",
    "tps": "shooter",
    "extraction": "shooter",
    "battle-royale": "shooter",
    "hero-shooter": "shooter",
    "twin-stick": "shooter",
    "open-world": "open-world-survival",
    "survival": "open-world-survival",
    "crafting": "open-world-survival",
    "sandbox": "open-world-survival",
    "voxel": "open-world-survival",
    "action-arpg": "roguelike-arpg",
    "action-rpg": "roguelike-arpg",
    "roguelike": "roguelike-arpg",
    "roguelite": "roguelike-arpg",
    "deckbuilder": "roguelike-arpg",
    "bullet-heaven": "roguelike-arpg",
    "arpg": "roguelike-arpg",
    "soulslike": "roguelike-arpg",
    "metroidvania": "roguelike-arpg",
    "hack-and-slash": "roguelike-arpg",
    "racing": "racing-sports",
    "vehicle": "racing-sports",
    "flight": "racing-sports",
    "sports": "racing-sports",
    "kart": "racing-sports",
    "puzzle": "puzzle-imsim",
    "zachtronics": "puzzle-imsim",
    "immersive-sim": "puzzle-imsim",
    "imsim": "puzzle-imsim",
    "sokoban": "puzzle-imsim",
    "automation-puzzle": "puzzle-imsim",
    "vn": "narrative-cozy",
    "visual-novel": "narrative-cozy",
    "interactive-fiction": "narrative-cozy",
    "crpg": "narrative-cozy",
    "cozy": "narrative-cozy",
    "farming": "narrative-cozy",
    "life-sim": "narrative-cozy",
    "adventure": "narrative-cozy",
    "point-and-click": "narrative-cozy",
    "mobile": "mobile-idle-gacha",
    "idle": "mobile-idle-gacha",
    "incremental": "mobile-idle-gacha",
    "gacha": "mobile-idle-gacha",
    "f2p": "mobile-idle-gacha",
    "clicker": "mobile-idle-gacha",
    "coop": "coop-social-mmo",
    "party": "coop-social-mmo",
    "social-deduction": "coop-social-mmo",
    "mmo": "coop-social-mmo",
    "mmorpg": "coop-social-mmo",
    "friendslop": "coop-social-mmo",
    "vr": "vr-spatial",
    "mr": "vr-spatial",
    "ar": "vr-spatial",
    "openxr": "vr-spatial",
    "xr": "vr-spatial",
    "spatial": "vr-spatial",
}

CERT_TARGET_CHOICES: tuple[str, ...] = (
    "steam",
    "steam_deck",
    "itch",
    "ps5_trc",
    "xbox_xr",
    "switch_lotcheck",
    "ios_appstore",
    "google_play",
    "meta_quest_vrc",
    "web_instant",
)

CERT_TARGET_ALIASES: dict[str, str] = {
    "ps5": "ps5_trc",
    "xbox": "xbox_xr",
    "switch": "switch_lotcheck",
    "ios": "ios_appstore",
    "android": "google_play",
    "quest": "meta_quest_vrc",
    "web": "web_instant",
}

LEGACY_FILES: dict[str, str] = {
    "modes.review_mode": "production/review-mode.txt",
    "project.stage": "production/stage.txt",
}

ENUMS: dict[str, tuple[str, ...]] = {
    "modes.review_mode": ("full", "lean", "solo"),
    "modes.rigor": ("minimal", "standard", "full", "jam", "indie", "studio"),
    "modes.workflow": ("minimal", "standard", "full"),
    "modes.automation": ("collaborative", "guided", "autonomous"),
    "modes.story_granularity": ("coarse", "balanced", "fine"),
    "docs.density": ("terse", "balanced", "thorough"),
    "qa.level": ("minimal", "standard", "full"),
    "team.size": ("individual", "small", "studio"),
    "performance.enforce": ("warn", "block", "off"),
    "platform.cert_tier": ("none", "itch", "steam", "console"),
    "network.topology": (
        "offline",
        "dedicated-server",
        "listen-host-migration",
        "lockstep",
        "rollback",
        "mmo-sharded",
    ),
    "accessibility.target": ("none", "standard", "aaa"),
    "engine.name": (
        "Godot",
        "Unity",
        "Unreal",
        "Web",
        "Bevy",
        "Love2D",
        "Defold",
        "GameMaker",
        "Custom",
        "Roblox",
        "UEFN",
        "godot",
        "unity",
        "unreal",
        "web",
        "bevy",
        "love2d",
        "defold",
        "love2d-defold",
        "gamemaker",
        "custom",
        "roblox",
        "uefn",
        "ugc",
        "none",
        "None",
    ),
    "project.stage": (
        "Concept",
        "Systems Design",
        "Technical Setup",
        "Pre-Production",
        "Production",
        "Polish",
        "Release",
    ),
    "testing.strict.logic": ("true", "false"),
    "testing.strict.integration": ("true", "false"),
    "testing.strict.visual": ("true", "false"),
    "testing.strict.ui": ("true", "false"),
    "testing.strict.asset": ("true", "false"),
    "testing.strict.audio": ("true", "false"),
    "testing.strict.config": ("true", "false"),
    "creative.dimension": ("2d", "2.5d", "3d"),
    "creative.strict_visual_gate": ("true", "false"),
    "features.session_state": ("on", "off"),
    "platform.multiplayer": ("true", "false"),
    "platform.online": ("true", "false"),
    "platform.player_data": ("true", "false"),
    "workflow_overrides.edge_cases": ("true", "false"),
    "workflow_overrides.tuning_knobs": ("true", "false"),
    "workflow_overrides.art_bible_strict": ("true", "false"),
}

_LOCAL_SCOPE_EXEMPT_EXACT = frozenset({"schema_version"})
_LOCAL_SCOPE_EXEMPT_PREFIX = ("framework.",)
_BLOCK_SCALAR_RE = re.compile(r"^[|>](?:[+-]?[1-9]?|[1-9][+-])?$")

RESERVED_KEYS: tuple[str, ...] = (
    "accessibility.target",
    "features.token_budget_warn_at",
)

DEFAULT_ALLOW_PLACEHOLDER_STAGES: tuple[str, ...] = (
    "concept",
    "systems-design",
    "technical-setup",
    "pre-production",
)

DEFAULT_BANNED_DEFAULT_FONTS: tuple[str, ...] = (
    "Arial",
    "Roboto",
    "Inter",
    "Helvetica",
    "Segoe UI",
    "Times New Roman",
    "Comic Sans MS",
    "Comic Sans",
    "Liberation Sans",
    "Space Grotesk",
    "Plus Jakarta Sans",
    "DM Sans",
    "Poppins",
    "Montserrat",
    "FiraSans",
    "LegacyRuntime.ttf",
)


def _split_key_value(text: str) -> tuple[str, str] | None:
    """Split a YAML `key: value` line respecting quoted keys containing colons."""
    s = text.lstrip()
    if not s or s.startswith("#"):
        return None
    if s[0] in ("{", "["):
        return None
    if s[0] in ('"', "'"):
        q = s[0]
        i = 1
        escaped = False
        while i < len(s):
            ch = s[i]
            if escaped:
                escaped = False
            elif q == '"' and ch == "\\":
                escaped = True
            elif ch == q:
                if q == "'" and i + 1 < len(s) and s[i + 1] == "'":
                    i += 2
                    continue
                rest = s[i + 1 :].lstrip()
                if rest.startswith(":") and (len(rest) == 1 or rest[1].isspace()):
                    return s[: i + 1], rest[1:].strip()
                return None
            i += 1
        return None

    for idx, ch in enumerate(s):
        if ch == "#" and (idx == 0 or s[idx - 1].isspace()):
            return None
        if ch == ":" and (idx + 1 == len(s) or s[idx + 1].isspace()):
            key_part = s[:idx].strip()
            if not key_part:
                return None
            return key_part, s[idx + 1 :].strip()
    return None


def _check_scalar_syntax(lineno: int, raw: str) -> str | None:
    """Detect unclosed quotes or unbalanced inline brackets/braces in a single-line scalar."""
    cleaned = _strip_inline_comment(raw).strip()
    if not cleaned:
        return None
    quote: str | None = None
    escaped = False
    stack: list[str] = []
    pairs = {"[": "]", "{": "}"}
    closers = {"]": "[", "}": "{"}
    idx = 0
    while idx < len(cleaned):
        ch = cleaned[idx]
        if escaped:
            escaped = False
            idx += 1
            continue
        if quote == '"' and ch == "\\":
            escaped = True
            idx += 1
            continue
        if quote is not None:
            if ch == quote:
                if quote == "'" and idx + 1 < len(cleaned) and cleaned[idx + 1] == "'":
                    idx += 2
                    continue
                quote = None
            idx += 1
            continue
        if ch in ('"', "'"):
            if idx == 0 or (
                cleaned[0] in ("[", "{") and cleaned[idx - 1] in (" ", "\t", "[", "{", ",", ":")
            ):
                quote = ch
        elif cleaned[0] in ("[", "{"):
            if ch in pairs:
                stack.append(ch)
            elif ch in closers:
                if not stack or stack[-1] != closers[ch]:
                    return f"line {lineno}: mismatched '{ch}' in inline YAML collection"
                stack.pop()
        idx += 1
    if quote is not None:
        return f"line {lineno}: unclosed quote ({quote}) in YAML scalar"
    if stack:
        return f"line {lineno}: unclosed '{stack[-1]}' in inline YAML collection"
    return None


def is_unset(value: Any) -> bool:
    """Return True if a YAML value represents unset (None or empty string)."""
    return value is None or value == ""


def scalar_to_str(value: Any) -> str:
    """Convert a parsed scalar value to canonical lowercase-bool string."""
    if is_unset(value) or isinstance(value, (dict, list)):
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def _strip_inline_comment(text: str) -> str:
    in_quote: str | None = None
    escaped = False
    for idx, ch in enumerate(text):
        if escaped:
            escaped = False
            continue
        if in_quote == '"' and ch == "\\":
            escaped = True
            continue
        if in_quote is not None:
            if ch == in_quote:
                in_quote = None
            continue
        if ch in ('"', "'"):
            in_quote = ch
        elif ch == "#" and (idx == 0 or text[idx - 1].isspace()):
            return text[:idx].rstrip()
    return text.rstrip()


def _unquote(token: str) -> tuple[str, bool]:
    """Return (text, was_quoted)."""
    s = token.strip()
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        inner = s[1:-1]
        out: list[str] = []
        i = 0
        while i < len(inner):
            if inner[i] == "\\" and i + 1 < len(inner):
                nxt = inner[i + 1]
                escapes = {"n": "\n", "r": "\r", "t": "\t", "\\": "\\", '"': '"', "/": "/"}
                out.append(escapes.get(nxt, nxt))
                i += 2
            else:
                out.append(inner[i])
                i += 1
        return "".join(out), True
    if len(s) >= 2 and s[0] == "'" and s[-1] == "'":
        return s[1:-1].replace("''", "'"), True
    return s, False


_VERSION_LIKE_KEYS = frozenset(
    {
        "version",
        "minor",
        "major",
        "patch",
        "release",
        "min_version",
        "max_version",
        "sdk_version",
        "engine_version",
    }
)


def _is_version_key(key: str | None) -> bool:
    if not key:
        return False
    low = key.strip().lower()
    return low in _VERSION_LIKE_KEYS or low.endswith("_version")


def normalize_genre(raw: str | None) -> str | None:
    """Normalize a genre slug or alias to one of the 12 canonical GENRE_CHOICES."""
    if not raw:
        return None
    slug = raw.strip().lower().replace("_", "-").replace(" ", "-")
    if slug in GENRE_CHOICES:
        return slug
    return GENRE_ALIASES.get(slug)


def resolve_genres(data: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Extract (canonical_genres, invalid_genres) from top-level `genres` or `project.genres`."""
    raw_list = get_yaml_array(data, "genres")
    if raw_list is None:
        raw_list = get_yaml_array(data, "project.genres")
    if not raw_list:
        scalar = get_yaml_key(data, "genres") or get_yaml_key(data, "project.genres")
        raw_list = [scalar] if scalar else []
    canonical: list[str] = []
    invalid: list[str] = []
    for item in raw_list:
        norm = normalize_genre(item)
        if norm:
            if norm not in canonical:
                canonical.append(norm)
        else:
            invalid.append(item)
    return canonical, invalid


def _parse_scalar(raw: str, key: str | None = None, errors: list[str] | None = None) -> Any:
    cleaned = _strip_inline_comment(raw).strip()
    if not cleaned:
        return None
    if cleaned[0] == "[" and cleaned.endswith("]"):
        return _parse_inline_list(cleaned, errors)
    if cleaned[0] == "{" and cleaned.endswith("}"):
        return _parse_inline_map(cleaned, errors)

    text, quoted = _unquote(cleaned)
    if quoted:
        return None if text == "" else text
    low = text.lower()
    if low in ("null", "~"):
        return None
    if low == "true":
        return True
    if low == "false":
        return False
    if re.fullmatch(r"-?[0-9]+", text):
        try:
            return int(text)
        except ValueError:
            return text
    if re.fullmatch(r"-?[0-9]+\.[0-9]+", text):
        if text.endswith("0") and _is_version_key(key):
            return text
        try:
            return float(text)
        except ValueError:
            return text
    return text


def _split_top_level(inner: str, sep: str = ",") -> list[str]:
    parts: list[str] = []
    buf: list[str] = []
    quote: str | None = None
    escaped = False
    depth = 0
    for ch in inner:
        if escaped:
            buf.append(ch)
            escaped = False
            continue
        if quote == '"' and ch == "\\":
            buf.append(ch)
            escaped = True
            continue
        if quote is not None:
            buf.append(ch)
            if ch == quote:
                quote = None
            continue
        if ch in ('"', "'"):
            quote = ch
            buf.append(ch)
        elif ch in ("[", "{"):
            depth += 1
            buf.append(ch)
        elif ch in ("]", "}"):
            if depth > 0:
                depth -= 1
            buf.append(ch)
        elif ch == sep and depth == 0:
            parts.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def _parse_inline_list(raw: str, errors: list[str] | None = None) -> list[Any]:
    inner = raw.strip()[1:-1].strip()
    if not inner:
        return []
    return [_parse_scalar(part, errors=errors) for part in _split_top_level(inner) if part != ""]


def _parse_inline_map(raw: str, errors: list[str] | None = None) -> dict[str, Any]:
    inner = raw.strip()[1:-1].strip()
    if not inner:
        return {}
    result: dict[str, Any] = {}
    for part in _split_top_level(inner):
        kv = _split_key_value(part)
        if kv is not None:
            k_raw, v = kv
        elif ":" in part:
            k_raw, _, v = part.partition(":")
        else:
            continue
        key, _ = _unquote(k_raw.strip())
        if key:
            if errors is not None and key in result:
                errors.append(f"duplicate YAML key {key!r} in inline mapping")
            result[key] = _parse_scalar(v, key=key, errors=errors)
    return result


@dataclass
class YamlDiagnostics:
    data: dict[str, Any] = field(default_factory=dict)
    tab_lines: list[int] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def _preprocess_lines(text: str) -> tuple[list[tuple[int, int, str]], list[int]]:
    clean_text = text.lstrip("\ufeff")
    lines: list[tuple[int, int, str]] = []
    tab_lines: list[int] = []
    for lineno, raw in enumerate(clean_text.splitlines(), 1):
        stripped_end = raw.rstrip("\r")
        no_ws = stripped_end.strip()
        if not no_ws or no_ws.startswith("#"):
            continue
        lead_len = len(stripped_end) - len(stripped_end.lstrip(" \t"))
        lead = stripped_end[:lead_len]
        if "\t" in lead:
            tab_lines.append(lineno)
            continue
        lines.append((lineno, lead_len, stripped_end[lead_len:]))
    return lines, tab_lines


def _parse_block(
    lines: list[tuple[int, int, str]],
    start: int,
    min_indent: int,
    raw_lines: list[str] | None = None,
    errors: list[str] | None = None,
) -> tuple[Any, int]:
    if start >= len(lines):
        return {}, start
    _, first_indent, first_text = lines[start]
    if first_text == "-" or first_text.startswith("- "):
        return _parse_sequence(lines, start, first_indent, raw_lines, errors)
    return _parse_mapping(lines, start, min_indent, raw_lines, errors)


def _parse_sequence(
    lines: list[tuple[int, int, str]],
    start: int,
    seq_indent: int,
    raw_lines: list[str] | None = None,
    errors: list[str] | None = None,
) -> tuple[list[Any], int]:
    items: list[Any] = []
    idx = start
    n = len(lines)
    while idx < n:
        lineno, ind, text = lines[idx]
        if ind < seq_indent:
            break
        if not (text == "-" or text.startswith("- ")):
            if ind == seq_indent:
                break
            if errors is not None:
                errors.append(f"line {lineno}: unexpected sequence continuation line")
            idx += 1
            continue
        if errors is not None and ind != seq_indent:
            errors.append(f"line {lineno}: unexpected indentation in YAML sequence")
        after_dash = text[1:].strip() if text == "-" else text[2:].strip()
        after_dash_nc = _strip_inline_comment(after_dash).strip()
        if not after_dash_nc:
            if idx + 1 < n and lines[idx + 1][1] > ind:
                child, idx = _parse_block(lines, idx + 1, lines[idx + 1][1], raw_lines, errors)
                items.append(child)
            else:
                items.append(None)
                idx += 1
            continue

        kv = _split_key_value(after_dash)
        if kv is not None:
            key_indent = ind + len(text) - len(text[1:].lstrip())
            key = _unquote(kv[0].strip())[0]
            val_raw = kv[1].strip()
            item_map: dict[str, Any] = {}
            val_nc = _strip_inline_comment(val_raw).strip()
            if _BLOCK_SCALAR_RE.match(val_nc):
                keep_trailing = "+" in val_nc
                if raw_lines is not None:
                    scalar_val, last_lineno = _consume_block_scalar(raw_lines, lineno, key_indent, val_nc)
                    if keep_trailing and scalar_val is not None:
                        scalar_val = scalar_val + "\n"
                    item_map[key] = scalar_val
                    idx += 1
                    while idx < n and lines[idx][0] <= last_lineno:
                        idx += 1
                else:
                    item_map[key] = None
                    idx += 1
            elif val_nc == "":
                if idx + 1 < n and lines[idx + 1][1] > ind + 1:
                    child, idx = _parse_block(lines, idx + 1, lines[idx + 1][1], raw_lines, errors)
                    item_map[key] = child
                else:
                    item_map[key] = None
                    idx += 1
            else:
                if errors is not None:
                    syn_err = _check_scalar_syntax(lineno, val_raw)
                    if syn_err:
                        errors.append(syn_err)
                item_map[key] = _parse_scalar(val_raw, key=key, errors=errors)
                idx += 1
            if idx < n and lines[idx][1] > ind and not (lines[idx][2] == "-" or lines[idx][2].startswith("- ")):
                if errors is not None and lines[idx][1] != key_indent:
                    errors.append(f"line {lines[idx][0]}: inconsistent indentation in YAML sequence mapping")
                extra, idx = _parse_mapping(lines, idx, lines[idx][1], raw_lines, errors)
                if errors is not None and key in extra:
                    errors.append(f"line {lineno}: duplicate YAML key {key!r} in sequence item")
                item_map.update(extra)
            items.append(item_map)
        else:
            if errors is not None:
                syn_err = _check_scalar_syntax(lineno, after_dash)
                if syn_err:
                    errors.append(syn_err)
            items.append(_parse_scalar(after_dash, errors=errors))
            idx += 1
    return items, idx


def _consume_block_scalar(
    raw_lines: list[str],
    header_lineno: int,
    parent_indent: int,
    style: str,
) -> tuple[str | None, int]:
    """Read a YAML literal (|) or folded (>) scalar preserving blank lines and '#' lines."""
    collected: list[tuple[int, str]] = []
    block_indent: int | None = None
    last_consumed = header_lineno
    for r_idx in range(header_lineno, len(raw_lines)):
        raw = raw_lines[r_idx].rstrip("\r")
        if not raw.strip():
            collected.append((-1, ""))
            last_consumed = r_idx + 1
            continue
        lead_len = len(raw) - len(raw.lstrip(" "))
        if lead_len <= parent_indent:
            break
        if block_indent is None:
            block_indent = lead_len
        collected.append((lead_len, raw))
        last_consumed = r_idx + 1

    while collected and collected[-1][0] == -1:
        collected.pop()
    if not collected or block_indent is None:
        return None, last_consumed

    norm_lines = ["" if ind == -1 else raw[min(block_indent, len(raw)) :] for ind, raw in collected]
    if style.startswith("|"):
        return "\n".join(norm_lines), last_consumed
    # Folded scalar (> / >-): join adjacent non-empty lines with a space, preserve blank lines as paragraphs.
    parts: list[str] = []
    para: list[str] = []
    for ln in norm_lines:
        if ln == "":
            if para:
                parts.append(" ".join(para))
                para = []
            parts.append("")
        else:
            para.append(ln)
    if para:
        parts.append(" ".join(para))
    return "\n".join(parts), last_consumed


def _parse_mapping(
    lines: list[tuple[int, int, str]],
    start: int,
    map_indent: int,
    raw_lines: list[str] | None = None,
    errors: list[str] | None = None,
) -> tuple[dict[str, Any], int]:
    mapping: dict[str, Any] = {}
    last_scalar_key: str | None = None
    idx = start
    n = len(lines)
    while idx < n:
        lineno, ind, text = lines[idx]
        if ind < map_indent:
            break
        if text == "-" or text.startswith("- "):
            break
        if errors is not None and ind != map_indent:
            errors.append(f"line {lineno}: unexpected indentation in YAML mapping")
        kv = _split_key_value(text)
        if kv is None:
            if errors is not None:
                errors.append(f"line {lineno}: invalid YAML syntax (expected 'key: value')")
            idx += 1
            continue
        key = _unquote(kv[0].strip())[0]
        if errors is not None and key in mapping:
            errors.append(f"line {lineno}: duplicate YAML key {key!r}")
        val_raw = kv[1].strip()
        val_nc = _strip_inline_comment(val_raw).strip()
        if _BLOCK_SCALAR_RE.match(val_nc):
            last_scalar_key = None
            keep_trailing = "+" in val_nc
            if raw_lines is not None:
                scalar_val, last_lineno = _consume_block_scalar(raw_lines, lineno, ind, val_nc)
                if keep_trailing and scalar_val is not None:
                    scalar_val = scalar_val + "\n"
                mapping[key] = scalar_val
                idx += 1
                while idx < n and lines[idx][0] <= last_lineno:
                    idx += 1
            else:
                block_lines: list[str] = []
                idx += 1
                block_indent = None
                while idx < n and lines[idx][1] > ind:
                    if block_indent is None:
                        block_indent = lines[idx][1]
                    pad = " " * max(0, lines[idx][1] - block_indent)
                    block_lines.append(pad + lines[idx][2])
                    idx += 1
                joiner = "\n" if val_nc.startswith("|") else " "
                mapping[key] = joiner.join(block_lines) if block_lines else None
            continue
        if val_nc == "":
            last_scalar_key = None
            if idx + 1 < n and lines[idx + 1][1] > ind:
                child, idx = _parse_block(lines, idx + 1, lines[idx + 1][1], raw_lines, errors)
                mapping[key] = child
            else:
                mapping[key] = None
                idx += 1
        else:
            if errors is not None:
                syn_err = _check_scalar_syntax(lineno, val_raw)
                if syn_err:
                    errors.append(syn_err)
            parsed_val = _parse_scalar(val_raw, key=key, errors=errors)
            mapping[key] = parsed_val
            last_scalar_key = key if isinstance(parsed_val, str) else None
            idx += 1
    return mapping, idx


def parse_yaml_with_diagnostics(text: str) -> YamlDiagnostics:
    """Parse a YAML string into a dictionary while capturing tab and syntax diagnostics."""
    diag = YamlDiagnostics()
    clean_text = text.lstrip("\ufeff")
    raw_lines = clean_text.splitlines()
    lines, tab_lines = _preprocess_lines(clean_text)
    diag.tab_lines = tab_lines
    if tab_lines:
        shown = ", ".join(str(n) for n in tab_lines[:5])
        if len(tab_lines) > 5:
            shown += f" (and {len(tab_lines) - 5} more)"
        diag.errors.append(
            f"line {shown}: indented with a TAB. YAML forbids tabs for indentation; "
            "replace leading tabs with spaces."
        )
    if not lines:
        return diag
    first_lineno, first_indent, first_text = lines[0]
    if first_text.startswith(("{", "[")):
        syn_err = _check_scalar_syntax(first_lineno, first_text)
        if syn_err:
            diag.errors.append(syn_err)
        elif first_text.startswith("{"):
            mapping = _strip_inline_comment(first_text)
            if mapping.endswith("}"):
                diag.data = _parse_inline_map(mapping, diag.errors)
        if len(lines) > 1:
            diag.errors.append(f"line {lines[1][0]}: unparsed YAML after inline collection")
        return diag
    parsed, end = _parse_block(lines, 0, first_indent, raw_lines, diag.errors)
    if end < len(lines):
        diag.errors.append(f"line {lines[end][0]}: unparsed YAML input; indent list items under their key")
    if isinstance(parsed, dict):
        diag.data = parsed
    return diag


def parse_yaml(text: str) -> dict[str, Any]:
    """Parse a YAML document into a nested Python dictionary."""
    return parse_yaml_with_diagnostics(text).data


def load_yaml(path: Path) -> YamlDiagnostics:
    """Read a UTF-8 YAML file and return parsed data with diagnostics."""
    try:
        content = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return YamlDiagnostics()
    return parse_yaml_with_diagnostics(content)


def parse_frontmatter(text: str, *, strict: bool = False) -> tuple[dict[str, Any], str]:
    """Extract YAML frontmatter from a markdown document, returning (meta, body)."""
    clean = text.lstrip("\ufeff")
    lines = clean.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, clean
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}, clean
    fm_text = "\n".join(lines[1:end_idx])
    body = "\n".join(lines[end_idx + 1 :]).lstrip("\r\n")
    parsed = parse_yaml_with_diagnostics(fm_text)
    if strict and parsed.errors:
        raise ValueError("; ".join(parsed.errors))
    return parsed.data, body


def get_nested(data: dict[str, Any], dotted_path: str) -> Any:
    """Walk dotted_path inside data, returning None if absent."""
    cur: Any = data
    for key in dotted_path.split("."):
        if isinstance(cur, dict) and key in cur:
            cur = cur[key]
        else:
            return None
    return cur


def get_yaml_key(data: dict[str, Any], dotted_path: str) -> str | None:
    """Return a non-unset scalar string at dotted_path, or None."""
    val = get_nested(data, dotted_path)
    if isinstance(val, (dict, list)) or is_unset(val):
        return None
    return scalar_to_str(val)


def get_yaml_array(data: dict[str, Any], dotted_path: str) -> list[str] | None:
    """Return a list of non-empty strings at dotted_path, or None."""
    val = get_nested(data, dotted_path)
    if not isinstance(val, list):
        return None
    items = [scalar_to_str(item) for item in val if not is_unset(item)]
    return items if items else None


def find_project_root(explicit_root: Path | str | None = None) -> Path:
    """Resolve the game project root, walking ancestors to locate `project.yaml` or `.ags/`."""
    if explicit_root is not None:
        start = Path(explicit_root).resolve()
        if (start / "project.yaml").is_file() or (start / "project.local.yaml").is_file() or (start / ".ags").is_dir():
            return start
        for anc in start.parents:
            if (anc / "project.yaml").is_file() or (anc / "project.local.yaml").is_file() or (anc / ".ags").is_dir():
                return anc
        return start
    cwd = Path.cwd().resolve()
    if (cwd / "project.yaml").is_file() or (cwd / "project.local.yaml").is_file():
        return cwd
    if (cwd / ".ags").is_dir() or (cwd / ".claude").is_dir():
        return cwd
    for anc in cwd.parents:
        if (anc / "project.yaml").is_file() or (anc / "project.local.yaml").is_file() or (anc / ".ags").is_dir():
            return anc
    for env_key in ("AGS_PROJECT_DIR", "CLAUDE_PROJECT_DIR"):
        env_val = os.environ.get(env_key, "").strip()
        if env_val:
            cand = Path(env_val).resolve()
            if (cand / "project.yaml").is_file() or (cand / ".ags").is_dir():
                return cand
    return cwd


def validate_enum_value(dotted_path: str, value: str | None) -> str | None:
    """Return an error message if dotted_path has an enum constraint and value violates it."""
    if dotted_path not in ENUMS or is_unset(value):
        return None
    allowed = ENUMS[dotted_path]
    if dotted_path == "engine.name" and value is not None:
        if value in allowed or value.lower() in {a.lower() for a in allowed}:
            return None
    if value not in allowed:
        return f"{dotted_path}: '{value}' is not a valid value (expected: {'|'.join(allowed)})"
    return None


def validate_yaml_enums(diag: YamlDiagnostics) -> list[str]:
    """Return all tab, enum, genre, and cert_targets validation errors for a parsed YAML document."""
    errors = list(diag.errors)
    sv = get_yaml_key(diag.data, "schema_version")
    if sv is not None and sv not in ("1", "2", "3"):
        errors.append(f"schema_version: '{sv}' is not supported (expected: 1|2|3)")
    for dotted_path in ENUMS:
        val = get_yaml_key(diag.data, dotted_path)
        if val is None:
            continue
        err = validate_enum_value(dotted_path, val)
        if err:
            errors.append(err)
    _, bad_genres = resolve_genres(diag.data)
    for bg in bad_genres:
        errors.append(
            f"genres: '{bg}' is not a valid genre slug or alias (expected: {'|'.join(GENRE_CHOICES)})"
        )
    raw_targets = (
        get_yaml_array(diag.data, "platform.cert_targets")
        or get_yaml_array(diag.data, "cert_targets")
        or []
    )
    for ct in raw_targets:
        norm_ct = CERT_TARGET_ALIASES.get(ct.strip().lower(), ct.strip().lower())
        if norm_ct not in CERT_TARGET_CHOICES:
            errors.append(
                f"platform.cert_targets: '{ct}' is not valid (expected: {'|'.join(CERT_TARGET_CHOICES)})"
            )
    return errors


def validate_local_scope(local_data: dict[str, Any]) -> list[str]:
    """Return dotted paths present in project.local.yaml that are not locally overridable."""
    disallowed: list[str] = []

    def walk(node: dict[str, Any], prefix: str) -> None:
        for key, val in node.items():
            dotted = f"{prefix}.{key}" if prefix else key
            if isinstance(val, dict) and val:
                walk(val, dotted)
            elif dotted in LOCALLY_OVERRIDABLE or dotted in _LOCAL_SCOPE_EXEMPT_EXACT:
                continue
            elif dotted.startswith(_LOCAL_SCOPE_EXEMPT_PREFIX):
                continue
            else:
                disallowed.append(dotted)

    walk(local_data, "")
    return disallowed


def _read_legacy_value(root: Path, dotted_path: str) -> tuple[str | None, str | None]:
    rel = LEGACY_FILES.get(dotted_path)
    if not rel:
        return None, None
    path = root / rel
    if not path.is_file():
        return None, None
    try:
        for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            trimmed = line.strip()
            if trimmed:
                return trimmed, rel
    except OSError:
        return None, None
    return None, None


def _normalize_rigor(raw: str | None) -> str | None:
    if is_unset(raw) or raw is None:
        return None
    if raw in RIGOR_EXPANSION:
        return raw
    return RIGOR_ALIASES.get(raw)


def _resolve_rigor_level(base_data: dict[str, Any]) -> str:
    raw = get_yaml_key(base_data, "modes.rigor")
    norm = _normalize_rigor(raw)
    if norm:
        return norm
    return TERMINAL_DEFAULTS["modes.rigor"]


def resolve_setting(
    dotted_path: str,
    root: Path,
    base_data: dict[str, Any],
    local_data: dict[str, Any],
) -> tuple[str | None, str]:
    """Resolve one scalar setting through local -> yaml -> legacy -> rigor -> default."""
    if dotted_path in LOCALLY_OVERRIDABLE and local_data:
        val = get_yaml_key(local_data, dotted_path)
        if val is not None and validate_enum_value(dotted_path, val) is None:
            if dotted_path == "modes.rigor":
                val = _normalize_rigor(val) or val
            return val, "project.local.yaml"

    if base_data:
        val = get_yaml_key(base_data, dotted_path)
        if val is not None and validate_enum_value(dotted_path, val) is None:
            if dotted_path == "modes.rigor":
                val = _normalize_rigor(val) or val
            return val, "project.yaml"

    legacy_val, legacy_rel = _read_legacy_value(root, dotted_path)
    if legacy_val is not None and validate_enum_value(dotted_path, legacy_val) is None:
        return legacy_val, legacy_rel or "legacy"

    if dotted_path != "modes.rigor":
        rigor_level = _resolve_rigor_level(base_data)
        derived = RIGOR_EXPANSION.get(rigor_level, {}).get(dotted_path)
        if derived is not None:
            return derived, f"rigor:{rigor_level}"

    if dotted_path in TERMINAL_DEFAULTS:
        return TERMINAL_DEFAULTS[dotted_path], "default"

    return None, "unset"


_ENGINE_DEFAULT_CODE_ROOTS: dict[str, str] = {
    "godot": "src",
    "unity": "Assets",
    "unreal": "Source",
    "web": "src",
    "bevy": "src",
    "love2d": "src",
    "defold": "main",
    "love2d-defold": "src",
    "gamemaker": "scripts",
    "custom": "src",
    "roblox": "src",
    "uefn": "Content",
    "ugc": "src",
}


def resolve_code_root(
    root: Path,
    base_data: dict[str, Any] | None = None,
    local_data: dict[str, Any] | None = None,
) -> tuple[str, str]:
    """Determine engine-specific source root without guessing."""
    if base_data is None and local_data is None:
        root = find_project_root(root)
    base = base_data if base_data is not None else load_yaml(root / "project.yaml").data
    local = local_data if local_data is not None else load_yaml(root / "project.local.yaml").data

    explicit_cr = get_yaml_key(base, "engine.code_root") if base else None
    if explicit_cr:
        return explicit_cr, "engine.code_root"

    ename = get_yaml_key(local, "engine.name") if local else None
    src = "project.local.yaml"
    if not ename:
        ename = get_yaml_key(base, "engine.name") if base else None
        src = "engine.name"
    if not ename:
        tp = root / ".claude" / "docs" / "technical-preferences.md"
        if tp.is_file():
            try:
                for line in tp.read_text(encoding="utf-8-sig", errors="replace").splitlines():
                    m = re.match(r"^\s*[-*]?\s*\*{0,2}Engine\*{0,2}\s*:\s*(.+)$", line, re.I)
                    if m:
                        candidate = m.group(1).strip().strip("*").split()[0]
                        if not candidate.startswith("["):
                            ename = candidate
                            src = ".claude/docs/technical-preferences.md"
                        break
            except OSError:
                pass

    if ename:
        low = ename.lower()
        if low.startswith("unreal"):
            return "Source", src
        if low in _ENGINE_DEFAULT_CODE_ROOTS:
            return _ENGINE_DEFAULT_CODE_ROOTS[low], src

    found = [d for d in ("src", "Assets", "Source") if (root / d).is_dir()]
    if len(found) == 1:
        return found[0], "detected"
    return "", "unset"


def session_state_enabled(root: Path) -> bool:
    """Return True unless features.session_state is explicitly set to 'off'."""
    for fname in ("project.local.yaml", "project.yaml"):
        path = root / fname
        if not path.is_file():
            continue
        diag = load_yaml(path)
        val = get_yaml_key(diag.data, "features.session_state")
        if val is not None:
            return val != "off"
    return True


def resolve_config(root: Path | None = None, system: str | None = None) -> dict[str, Any]:
    """Compute the full resolved configuration dictionary and diagnostic notes."""
    proj_root = find_project_root(root)
    base_path = proj_root / "project.yaml"
    local_path = proj_root / "project.local.yaml"

    notes: list[str] = []
    base_diag = YamlDiagnostics()
    local_diag = YamlDiagnostics()

    if not base_path.is_file():
        notes.append("project.yaml absent — defaults in use")
    else:
        try:
            raw_base = base_path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            raw_base = ""
        if not raw_base.strip():
            notes.append("project.yaml is EMPTY — defaults in use")
        else:
            base_diag = parse_yaml_with_diagnostics(raw_base)
            notes.extend(base_diag.errors)
            for err in validate_yaml_enums(base_diag):
                if err not in base_diag.errors:
                    notes.append(f"{err} — ignored, chain continued")

    if local_path.is_file():
        if not base_path.is_file():
            notes.append(
                "project.local.yaml exists but project.yaml is missing — local overrides require a base"
            )
        local_diag = load_yaml(local_path)
        notes.extend(f"local: {e}" for e in validate_yaml_enums(local_diag))
        disallowed = validate_local_scope(local_diag.data)
        if disallowed:
            notes.append(
                "local: not locally overridable, ignored — "
                + ", ".join(disallowed)
                + " (move to project.yaml or delete)"
            )

    scalar_keys = [
        ("modes.rigor", "rigor"),
        ("modes.review_mode", "review_mode"),
        ("modes.automation", "automation"),
        ("modes.workflow", "workflow"),
        ("docs.density", "docs.density"),
        ("modes.story_granularity", "story_granularity"),
        ("qa.level", "qa.level"),
        ("team.size", "team.size"),
        ("platform.multiplayer", "platform.multiplayer"),
        ("platform.online", "platform.online"),
        ("platform.player_data", "platform.player_data"),
        ("project.stage", "project.stage"),
        ("performance.enforce", "performance.enforce"),
    ]
    values: dict[str, Any] = {}
    sources: dict[str, str] = {}
    for dotted, label in scalar_keys:
        val, src = resolve_setting(dotted, proj_root, base_diag.data, local_diag.data)
        values[label] = val
        sources[label] = src

    # Stage mirror disagreement observation
    yaml_stage = get_yaml_key(base_diag.data, "project.stage") if base_diag.data else None
    txt_stage, _ = _read_legacy_value(proj_root, "project.stage")
    if yaml_stage and txt_stage and yaml_stage != txt_stage:
        notes.append(
            f"stage sources disagree: project.yaml='{yaml_stage}' vs production/stage.txt='{txt_stage}'"
        )

    # automation_always_ask
    aaa_local = get_yaml_array(local_diag.data, "modes.automation_always_ask") if local_diag.data else None
    aaa_base = get_yaml_array(base_diag.data, "modes.automation_always_ask") if base_diag.data else None
    if aaa_local is not None:
        values["automation_always_ask"] = aaa_local
        sources["automation_always_ask"] = "project.local.yaml"
    elif aaa_base is not None:
        values["automation_always_ask"] = aaa_base
        sources["automation_always_ask"] = "project.yaml"
    else:
        values["automation_always_ask"] = list(ALWAYS_ASK_DEFAULT)
        sources["automation_always_ask"] = "default"

    # cert_tier & cert_targets
    ct_val = get_yaml_key(base_diag.data, "platform.cert_tier") if base_diag.data else None
    if ct_val and validate_enum_value("platform.cert_tier", ct_val) is None:
        values["platform.cert_tier"] = ct_val
        sources["platform.cert_tier"] = "project.yaml"
    else:
        values["platform.cert_tier"] = None
        sources["platform.cert_tier"] = "unset"

    raw_cert_targets = (
        (get_yaml_array(base_diag.data, "platform.cert_targets") or get_yaml_array(base_diag.data, "cert_targets"))
        if base_diag.data
        else None
    )
    cert_targets: list[str] = []
    if raw_cert_targets:
        for ct in raw_cert_targets:
            low_ct = CERT_TARGET_ALIASES.get(ct.strip().lower(), ct.strip().lower())
            if low_ct in CERT_TARGET_CHOICES and low_ct not in cert_targets:
                cert_targets.append(low_ct)
        sources["platform.cert_targets"] = "project.yaml"
    elif values["platform.cert_tier"] in ("itch", "steam"):
        cert_targets = [str(values["platform.cert_tier"])]
        sources["platform.cert_targets"] = "platform.cert_tier"
    else:
        sources["platform.cert_targets"] = "unset"
    values["platform.cert_targets"] = cert_targets

    # network.topology
    net_top_raw = get_yaml_key(base_diag.data, "network.topology") if base_diag.data else None
    net_top = net_top_raw.strip().lower().replace("_", "-") if net_top_raw else None
    if net_top and validate_enum_value("network.topology", net_top) is None:
        values["network.topology"] = net_top
        sources["network.topology"] = "project.yaml"
    elif values["platform.online"] == "true":
        values["network.topology"] = "dedicated-server"
        sources["network.topology"] = "platform.online"
    else:
        values["network.topology"] = "offline"
        sources["network.topology"] = "default"

    # genres
    genres, _ = resolve_genres(base_diag.data) if base_diag.data else ([], [])
    values["genres"] = genres
    sources["genres"] = "project.yaml" if genres else "default"

    # schema_version (1, 2, or 3)
    sv_raw = get_yaml_key(base_diag.data, "schema_version") if base_diag.data else None
    schema_version = int(sv_raw) if sv_raw in ("1", "2", "3") else 1

    # testing.strict.* (intentionally no central default)
    testing_strict: dict[str, str | None] = {}
    bare_strict = get_yaml_key(base_diag.data, "testing.strict") if base_diag.data else None
    if bare_strict not in ("true", "false"):
        bare_strict = None
    for kind in ("logic", "integration", "visual", "ui", "asset", "audio", "config"):
        path = f"testing.strict.{kind}"
        lv = get_yaml_key(local_diag.data, path) if local_diag.data else None
        if lv is not None and validate_enum_value(path, lv) is None:
            testing_strict[kind] = lv
            continue
        bv = get_yaml_key(base_diag.data, path) if base_diag.data else None
        if bv is not None and validate_enum_value(path, bv) is None:
            testing_strict[kind] = bv
            continue
        testing_strict[kind] = bare_strict

    # creative.* settings & tri-state strict_visual_gate
    dim_raw = get_yaml_key(base_diag.data, "creative.dimension") if base_diag.data else None
    creative_dim = (
        dim_raw.strip().lower()
        if isinstance(dim_raw, str) and validate_enum_value("creative.dimension", dim_raw.strip().lower()) is None
        else None
    )
    style_bible_rel = (
        (get_yaml_key(base_diag.data, "creative.style_bible") if base_diag.data else None)
        or "design/art/style-bible.yaml"
    )
    raw_allow_stages = get_yaml_array(base_diag.data, "creative.allow_placeholders_in_stages") if base_diag.data else None
    allow_stages = (
        [s.strip().lower().replace("_", "-").replace(" ", "-") for s in raw_allow_stages if s.strip()]
        if raw_allow_stages is not None
        else list(DEFAULT_ALLOW_PLACEHOLDER_STAGES)
    )
    raw_banned_fonts = get_yaml_array(base_diag.data, "creative.banned_default_fonts") if base_diag.data else None
    banned_fonts = raw_banned_fonts if raw_banned_fonts is not None else list(DEFAULT_BANNED_DEFAULT_FONTS)

    svg_raw: str | None = None
    svg_src = "auto"
    svg_local = get_yaml_key(local_diag.data, "creative.strict_visual_gate") if local_diag.data else None
    if svg_local is not None and validate_enum_value("creative.strict_visual_gate", svg_local) is None:
        svg_raw = svg_local
        svg_src = "project.local.yaml"
    else:
        svg_base = get_yaml_key(base_diag.data, "creative.strict_visual_gate") if base_diag.data else None
        if svg_base is not None and validate_enum_value("creative.strict_visual_gate", svg_base) is None:
            svg_raw = svg_base
            svg_src = "project.yaml"

    if svg_raw == "false":
        strict_visual_gate_effective = False
    elif svg_raw == "true":
        strict_visual_gate_effective = True
    else:
        norm_stage = str(values.get("project.stage") or "").strip().lower().replace("_", "-").replace(" ", "-")
        creative_strict_any = any(testing_strict.get(k) == "true" for k in ("visual", "ui", "asset", "audio"))
        strict_visual_gate_effective = (
            values.get("rigor") in ("standard", "full")
            and norm_stage in ("production", "polish", "release")
        ) or creative_strict_any

    creative_info: dict[str, Any] = {
        "dimension": creative_dim,
        "style_bible": style_bible_rel,
        "strict_visual_gate": svg_raw,
        "strict_visual_gate_source": svg_src,
        "strict_visual_gate_effective": strict_visual_gate_effective,
        "allow_placeholders_in_stages": allow_stages,
        "banned_default_fonts": banned_fonts,
    }

    # system_overrides
    raw_so = get_nested(base_diag.data, "workflow_overrides.system_overrides")
    system_overrides: dict[str, str] = {}
    if isinstance(raw_so, dict):
        for sys_name, sys_tier in raw_so.items():
            tier_str = scalar_to_str(sys_tier)
            norm_tier = _normalize_rigor(tier_str) or tier_str
            if norm_tier in ("minimal", "standard", "full"):
                system_overrides[str(sys_name)] = norm_tier

    eff_workflow = values["workflow"]
    eff_workflow_src = sources["workflow"]
    if system and system in system_overrides:
        eff_workflow = system_overrides[system]
        eff_workflow_src = "system_overrides"

    code_root, code_root_src = resolve_code_root(proj_root, base_diag.data, local_diag.data)
    engine_info = {
        "name": get_yaml_key(base_diag.data, "engine.name"),
        "language": get_yaml_key(base_diag.data, "engine.language"),
        "version": get_yaml_key(base_diag.data, "engine.version"),
        "rendering": get_yaml_key(base_diag.data, "engine.rendering"),
        "physics": get_yaml_key(base_diag.data, "engine.physics"),
        "code_root": code_root or None,
        "code_root_source": code_root_src,
    }

    commands_info = {
        "test": get_yaml_key(base_diag.data, "commands.test"),
        "build": get_yaml_key(base_diag.data, "commands.build"),
        "lint": get_yaml_key(base_diag.data, "commands.lint"),
    }

    bridge_port_str = (
        (get_yaml_key(local_diag.data, "bridge.port") if local_diag.data else None)
        or (get_yaml_key(base_diag.data, "bridge.port") if base_diag.data else None)
    )
    bridge_host = (
        (get_yaml_key(local_diag.data, "bridge.host") if local_diag.data else None)
        or (get_yaml_key(base_diag.data, "bridge.host") if base_diag.data else None)
        or "127.0.0.1"
    )
    bridge_port: int | None = None
    if bridge_port_str and bridge_port_str.isdigit():
        bridge_port = int(bridge_port_str)

    return {
        "project_root": str(proj_root).replace("\\", "/"),
        "project_configured": base_path.is_file(),
        "schema_version": schema_version,
        "genres": genres,
        "cert_targets": cert_targets,
        "network": {"topology": values["network.topology"]},
        "commands": commands_info,
        "bridge": {"host": bridge_host, "port": bridge_port},
        "values": values,
        "sources": sources,
        "effective_workflow": eff_workflow,
        "effective_workflow_source": eff_workflow_src,
        "testing_strict": testing_strict,
        "creative": creative_info,
        "system_overrides": system_overrides,
        "engine": engine_info,
        "specialists": {key: get_yaml_key(base_diag.data, f"specialists.{key}") for key in ("code", "shader", "ui")},
        "notes": notes,
    }


def _preflight_story(root: Path, skill: str, target: str | None) -> tuple[str, str]:
    """Read only the named story, using the same paths and fields as the story gate."""
    if not target or ".md" not in target.lower() or skill not in ("ags-dev", "ags-verify", "ags-qa", "ags-team"):
        return "", ""
    from ags.hooks import _STORY_PATH_RE, _extract_story_meta, _visible_story_text

    raw = re.sub(r"^(?:implement|readiness|story|evidence|code-review|qa|qa-plan)[\s:]+", "", target, flags=re.I)
    if len(raw) >= 2 and raw[0] in ("'", '"') and raw[-1] == raw[0]:
        raw = raw[1:-1]
    resolved_root = root.resolve()
    raw_path = Path(raw.replace("\\", "/"))
    try:
        if ".." in raw_path.parts:
            return "", ""
        path = (raw_path.parent.resolve() / raw_path.name) if raw_path.is_absolute() else (resolved_root / raw_path)
        if not _STORY_PATH_RE.search(path.relative_to(resolved_root).as_posix()):
            return "", ""
        story = path.resolve(strict=True)
        if _STORY_PATH_RE.search(story.relative_to(resolved_root).as_posix()) and story.is_file():
            return _extract_story_meta(_visible_story_text(story.read_text(encoding="utf-8-sig", errors="replace")))
    except (OSError, RuntimeError, ValueError):
        pass
    return "", ""


def preflight(skill: str, target: str | None = None, root: Path | None = None) -> dict[str, Any]:
    """Build deterministic O(1) preflight JSON payload for a skill invocation."""
    resolved_root = find_project_root(root)
    role_target = target
    # Keep the legacy positional project directory, including paths with spaces.
    if root is None and target and (directory := Path(target)).is_dir():
        project = find_project_root(directory)
        if project != resolved_root or directory.resolve() == resolved_root:
            resolved_root, role_target = project, None
    system = re.sub(
        r"(?<!\S)--review(?:=|\s+)(solo|lean|full)(?!\S)", "", role_target or "", count=1, flags=re.I
    ).strip() or None
    cfg = resolve_config(resolved_root, system=system)

    active_path = resolved_root / "production" / "session-state" / "active.md"
    active_lines = 0
    if active_path.is_file():
        try:
            active_lines = len(active_path.read_text(encoding="utf-8-sig", errors="replace").splitlines())
        except OSError:
            active_lines = 0

    receipt_path = resolved_root / ".ags" / "state" / "receipt.json"
    receipt_info: dict[str, Any] = {"exists": False, "verdict": None, "tree_hash": None, "run_id": None}
    if receipt_path.is_file():
        try:
            rdata = json.loads(receipt_path.read_text(encoding="utf-8"))
            if not isinstance(rdata, dict):
                raise ValueError("receipt.json must be a JSON object")
            receipt_info = {
                "exists": True,
                "verdict": rdata.get("verdict"),
                "verification_tier": rdata.get("verification_tier"),
                "tree_hash": rdata.get("tree_hash"),
                "run_id": rdata.get("run_id"),
                "timestamp": rdata.get("timestamp"),
            }
        except (OSError, ValueError):
            receipt_info = {"exists": True, "verdict": "INVALID", "tree_hash": None, "run_id": None}

    from ags.sim import simulation_preflight

    sim_info, simulations = simulation_preflight(resolved_root, cfg["genres"])

    media_receipt_path = resolved_root / ".ags" / "state" / "media-receipt.json"
    media_receipt_status = "NONE"
    if media_receipt_path.is_file():
        try:
            mdata = json.loads(media_receipt_path.read_text(encoding="utf-8"))
            if not isinstance(mdata, dict):
                raise ValueError("media-receipt.json must be a JSON object")
            media_receipt_status = str(mdata.get("verdict") or "UNKNOWN")
        except (OSError, ValueError):
            media_receipt_status = "INVALID"

    try:
        from ags.media_workshop import detect_workshop_tools as _detect_wt

        workshop_tools = _detect_wt()["available"]
    except Exception:
        workshop_tools = {
            "pillow": importlib.util.find_spec("PIL") is not None,
            "imagemagick": bool(shutil.which("magick") or (os.name != "nt" and shutil.which("convert"))),
            "ffmpeg": bool(shutil.which("ffmpeg")),
            "blender": bool(shutil.which("blender")),
        }

    creative_cfg = dict(cfg.get("creative") or {})
    style_bible_path = resolved_root / str(creative_cfg.get("style_bible") or "design/art/style-bible.yaml")
    creative_summary = {
        **creative_cfg,
        "style_bible_exists": style_bible_path.is_file(),
        "media_receipt_status": media_receipt_status,
        "workshop_tools": workshop_tools,
    }

    from ags.roles import normalize_skill_name, resolve_skill_roles

    values = cfg["values"]
    story_type, handoff_class = _preflight_story(resolved_root, normalize_skill_name(skill), system)
    networked = values["network.topology"] != "offline"
    multiplayer = values["platform.multiplayer"] == "true"
    if values["platform.multiplayer"] is None:
        # A topology synthesized from platform.online alone does not establish multiplayer.
        multiplayer = networked and cfg["sources"]["network.topology"] == "project.yaml"
    roles_info = resolve_skill_roles(
        resolved_root,
        skill,
        target=role_target,
        engine=cfg["engine"].get("name"),
        review_mode=values["review_mode"],
        workflow=cfg["effective_workflow"],
        team_size=values["team.size"],
        language=cfg["engine"]["language"],
        story_type=story_type,
        handoff_class=handoff_class,
        qa_level=values["qa.level"],
        strict_visual_gate=creative_cfg["strict_visual_gate_effective"],
        specialists=cfg["specialists"],
        multiplayer=multiplayer,
        online=values["platform.online"] == "true" or networked,
        player_data=values["platform.player_data"] == "true",
    )

    return {
        "skill": skill,
        "target": target,
        "system": system,
        **cfg,
        "creative": creative_summary,
        "roles": roles_info,
        "genre_choices": list(GENRE_CHOICES),
        "cert_target_choices": list(CERT_TARGET_CHOICES),
        "reserved_keys": list(RESERVED_KEYS),
        "locally_overridable": sorted(LOCALLY_OVERRIDABLE),
        "enums": {k: list(v) for k, v in ENUMS.items()},
        "session_state": {
            "enabled": session_state_enabled(resolved_root),
            "path": "production/session-state/active.md",
            "exists": active_path.is_file(),
            "lines": active_lines,
        },
        "receipt": receipt_info,
        "sim_receipt": sim_info,
        "simulations": simulations,
    }
