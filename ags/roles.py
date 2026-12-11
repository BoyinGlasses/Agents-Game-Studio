"""Deterministic Persona Routing Registry and path-to-lens matcher for AGS v4."""

from __future__ import annotations

import fnmatch
import re
from pathlib import Path
from typing import Any

from ags.config import parse_frontmatter

CORE_ROLES: frozenset[str] = frozenset(
    {
        "art-ux-director",
        "code-reviewer",
        "creative-director",
        "game-designer",
        "gameplay-coder",
        "producer",
        "prototyper",
        "qa-lead",
        "scout",
        "tech-artist",
        "technical-director",
        "test-engineer",
        "visual-critic",
    }
)

# Authoritative routing table matching core/rules/AGENTS.md across all 26 ags-* skills.
SKILL_ROLES: dict[str, dict[str, Any]] = {
    "ags-new-game": {
        "primary": ("producer",),
        "review": ("technical-director",),
        "lenses": (),
        "engine_specialist": False,
    },
    "ags-start": {
        "primary": ("producer",),
        "review": ("scout",),
        "lenses": (),
        "engine_specialist": False,
    },
    "ags-settings": {
        "primary": ("technical-director",),
        "review": ("producer",),
        "lenses": (),
        "engine_specialist": True,
    },
    "ags-adopt": {
        "primary": ("scout", "technical-director"),
        "review": ("game-designer",),
        "lenses": ("lead-programmer",),
        "engine_specialist": True,
    },
    "ags-ideate": {
        "primary": ("creative-director", "prototyper"),
        "review": ("art-ux-director",),
        "lenses": ("combat-feel-designer", "art-director"),
        "engine_specialist": True,
    },
    "ags-gdd": {
        "primary": ("game-designer",),
        "review": ("creative-director", "technical-director"),
        "lenses": ("systems-designer", "economy-designer", "narrative-director", "level-designer"),
        "engine_specialist": False,
    },
    "ags-art-ux": {
        "primary": ("art-ux-director", "tech-artist"),
        "review": ("visual-critic", "creative-director"),
        "lenses": (
            "art-director",
            "ux-designer",
            "accessibility-specialist",
            "asset-pipeline-artist",
            "lighting-artist",
        ),
        "engine_specialist": True,
    },
    "ags-audio": {
        "primary": ("tech-artist", "creative-director"),
        "review": ("qa-lead",),
        "lenses": ("audio-director", "sound-designer", "audio-tech-designer"),
        "engine_specialist": True,
    },
    "ags-vfx": {
        "primary": ("tech-artist", "gameplay-coder"),
        "review": ("visual-critic",),
        "lenses": ("vfx-specialist", "lighting-artist", "tech-animator", "combat-feel-designer"),
        "engine_specialist": True,
    },
    "ags-world": {
        "primary": ("game-designer", "art-ux-director"),
        "review": ("creative-director", "visual-critic"),
        "lenses": (
            "level-designer",
            "camera-designer",
            "cinematic-director",
            "narrative-director",
            "world-builder",
            "writer",
        ),
        "engine_specialist": False,
    },
    "ags-simulate": {
        "primary": ("game-designer", "test-engineer"),
        "review": ("technical-director",),
        "lenses": ("balance-simulator", "economy-designer", "systems-designer", "pcg-world-specialist"),
        "engine_specialist": False,
    },
    "ags-design-review": {
        "primary": ("game-designer", "creative-director"),
        "review": ("technical-director",),
        "lenses": ("systems-designer", "economy-designer", "narrative-director", "level-designer"),
        "engine_specialist": True,
    },
    "ags-architect": {
        "primary": ("technical-director",),
        "review": ("code-reviewer",),
        "lenses": ("lead-programmer", "engine-programmer", "network-programmer", "modding-ugc-architect"),
        "engine_specialist": True,
    },
    "ags-arch-review": {
        "primary": ("technical-director", "code-reviewer"),
        "review": ("producer",),
        "lenses": ("lead-programmer", "security-engineer", "performance-analyst"),
        "engine_specialist": True,
    },
    "ags-plan": {
        "primary": ("producer",),
        "review": ("qa-lead",),
        "lenses": (),
        "engine_specialist": False,
    },
    "ags-dev": {
        "primary": ("gameplay-coder", "tech-artist"),
        "review": ("qa-lead",),
        "lenses": (),
        "engine_specialist": True,
    },
    "ags-verify": {
        "primary": ("code-reviewer", "test-engineer"),
        "review": ("qa-lead", "visual-critic"),
        "lenses": ("lead-programmer", "security-engineer"),
        "engine_specialist": True,
    },
    "ags-qa": {
        "primary": ("qa-lead", "test-engineer"),
        "review": ("gameplay-coder",),
        "lenses": ("performance-analyst", "accessibility-specialist"),
        "engine_specialist": True,
    },
    "ags-bugs": {
        "primary": ("qa-lead", "test-engineer"),
        "review": ("gameplay-coder",),
        "lenses": (),
        "engine_specialist": True,
    },
    "ags-diagnose": {
        "primary": ("test-engineer", "code-reviewer"),
        "review": ("technical-director",),
        "lenses": ("performance-analyst", "security-engineer"),
        "engine_specialist": True,
    },
    "ags-team": {
        "primary": ("producer", "gameplay-coder"),
        "review": ("qa-lead",),
        "lenses": (),
        "engine_specialist": True,
    },
    "ags-gate": {
        "primary": ("producer", "creative-director"),
        "review": ("technical-director", "visual-critic"),
        "lenses": ("art-director",),
        "engine_specialist": False,
    },
    "ags-localize": {
        "primary": ("producer", "gameplay-coder"),
        "review": ("qa-lead",),
        "lenses": ("localization-lead", "ui-programmer"),
        "engine_specialist": True,
    },
    "ags-gtm": {
        "primary": ("producer", "creative-director"),
        "review": ("qa-lead",),
        "lenses": (
            "community-manager",
            "release-manager",
            "platform-cert-engineer",
            "analytics-engineer",
            "cinematic-director",
        ),
        "engine_specialist": False,
    },
    "ags-release": {
        "primary": ("producer", "qa-lead"),
        "review": ("code-reviewer",),
        "lenses": ("release-manager", "devops-engineer", "platform-cert-engineer"),
        "engine_specialist": True,
    },
    "ags-skill-ops": {
        "primary": ("technical-director",),
        "review": ("code-reviewer",),
        "lenses": (),
        "engine_specialist": False,
    },
}

# All 9 ags-team domain playbooks matching core/skills/ags-team/references/team-*.md.
TEAM_DOMAIN_ROLES: dict[str, dict[str, Any]] = {
    "audio": {
        "primary": ("tech-artist", "gameplay-coder"),
        "review": ("creative-director", "qa-lead"),
        "lenses": ("audio-director", "sound-designer", "audio-tech-designer", "accessibility-specialist"),
        "engine_specialist": True,
    },
    "combat": {
        "primary": ("gameplay-coder", "game-designer", "tech-artist"),
        "review": ("code-reviewer", "visual-critic", "test-engineer"),
        "lenses": ("combat-feel-designer", "ai-programmer", "vfx-specialist", "sound-designer"),
        "engine_specialist": True,
    },
    "level": {
        "primary": ("game-designer", "gameplay-coder", "art-ux-director"),
        "review": ("visual-critic", "test-engineer"),
        "lenses": (
            "level-designer",
            "systems-designer",
            "art-director",
            "lighting-artist",
            "narrative-director",
            "world-builder",
            "accessibility-specialist",
        ),
        "engine_specialist": True,
    },
    "live-ops": {
        "primary": ("producer", "game-designer"),
        "review": ("creative-director", "technical-director"),
        "lenses": (
            "live-ops-designer",
            "economy-designer",
            "analytics-engineer",
            "community-manager",
            "narrative-director",
            "writer",
        ),
        "engine_specialist": False,
    },
    "narrative": {
        "primary": ("game-designer", "art-ux-director"),
        "review": ("creative-director",),
        "lenses": (
            "narrative-director",
            "writer",
            "world-builder",
            "art-director",
            "level-designer",
            "localization-lead",
        ),
        "engine_specialist": False,
    },
    "polish": {
        "primary": ("test-engineer", "tech-artist", "gameplay-coder"),
        "review": ("visual-critic", "code-reviewer"),
        "lenses": (
            "performance-analyst",
            "engine-programmer",
            "lighting-artist",
            "vfx-specialist",
            "sound-designer",
            "asset-pipeline-artist",
        ),
        "engine_specialist": True,
    },
    "qa": {
        "primary": ("qa-lead", "test-engineer"),
        "review": ("gameplay-coder", "visual-critic"),
        "lenses": ("performance-analyst", "accessibility-specialist"),
        "engine_specialist": True,
    },
    "release": {
        "primary": ("producer", "qa-lead"),
        "review": ("code-reviewer", "technical-director"),
        "lenses": (
            "release-manager",
            "devops-engineer",
            "security-engineer",
            "localization-lead",
            "performance-analyst",
            "analytics-engineer",
            "community-manager",
        ),
        "engine_specialist": True,
    },
    "ui": {
        "primary": ("gameplay-coder", "art-ux-director"),
        "review": ("visual-critic", "code-reviewer"),
        "lenses": ("ui-programmer", "ux-designer", "accessibility-specialist", "art-director", "asset-pipeline-artist"),
        "engine_specialist": True,
    },
}

# Ordered from most specific to broadest; patterns are matched case-insensitively on POSIX paths.
DOMAIN_PATH_LENSES: dict[str, dict[str, Any]] = {
    "shader/VFX": {
        "patterns": (
            "assets/shaders/**",
            "shaders/**",
            "src/shaders/**",
            "assets/vfx/**",
            "content/vfx/**",
            "src/vfx/**",
            "assets/scripts/vfx/**",
            "source/*/vfx/**",
            "**/*.gdshader",
            "**/*.shader",
            "**/*.hlsl",
            "**/*.usf",
            "**/*.ush",
            "**/*.wgsl",
            "**/*.glsl",
        ),
        "lenses": ("vfx-specialist", "lighting-artist"),
        "engine_domain": "shader",
    },
    "lighting/postprocess": {
        "patterns": ("**/lighting/**", "**/environments/**", "**/*postprocess*", "**/*.mat"),
        "lenses": ("lighting-artist", "vfx-specialist"),
        "engine_domain": "shader",
    },
    "audio": {
        "patterns": (
            "src/audio/**",
            "assets/scripts/audio/**",
            "source/*/audio/**",
            "assets/audio/**",
            "content/audio/**",
            "design/audio/**",
        ),
        "lenses": ("sound-designer", "audio-tech-designer"),
        "engine_domain": "audio",
    },
    "UI/UX": {
        "patterns": (
            "src/ui/**",
            "assets/scripts/ui/**",
            "source/*/ui/**",
            "assets/ui/**",
            "assets/fonts/**",
            "design/ux/**",
            "**/*.uss",
            "**/*.uxml",
            "**/*.css",
            "**/*.theme",
        ),
        "lenses": ("ui-programmer", "ux-designer"),
        "engine_domain": "ui",
    },
    "AI": {
        "patterns": ("src/ai/**", "assets/scripts/ai/**", "source/*/ai/**", "**/features/*/ai/**"),
        "lenses": ("ai-programmer",),
        "engine_domain": None,
    },
    "networking": {
        "patterns": (
            "src/networking/**",
            "assets/scripts/networking/**",
            "source/*/networking/**",
            "**/netcode/**",
        ),
        "lenses": ("network-programmer", "security-engineer"),
        "engine_domain": "network",
    },
    "animation": {
        "patterns": (
            "src/animation/**",
            "assets/scripts/animation/**",
            "source/*/animation/**",
            "assets/animations/**",
        ),
        "lenses": ("tech-animator",),
        "engine_domain": None,
    },
    "save/security": {
        "patterns": (
            "src/save/**",
            "assets/scripts/save/**",
            "source/*/save/**",
            "src/security/**",
            "assets/scripts/security/**",
            "source/*/security/**",
        ),
        "lenses": ("security-engineer", "engine-programmer"),
        "engine_domain": None,
    },
    "localization": {
        "patterns": (
            "localization/**",
            "assets/localization/**",
            "content/localization/**",
            "**/*.po",
            "**/*.pot",
        ),
        "lenses": ("localization-lead",),
        "engine_domain": None,
    },
    "narrative": {
        "patterns": ("design/narrative/**", "src/narrative/**", "assets/dialogue/**", "content/dialogue/**"),
        "lenses": ("narrative-director", "writer"),
        "engine_domain": None,
    },
    "levels/scenes": {
        "patterns": (
            "design/levels/**",
            "src/levels/**",
            "levels/**",
            "scenes/**",
            "assets/scenes/**",
            "content/maps/**",
            "**/*.tscn",
            "**/*.unity",
            "**/*.umap",
            "**/*.prefab",
        ),
        "lenses": ("level-designer", "lighting-artist"),
        "engine_domain": None,
    },
    "engine core": {
        "patterns": ("src/core/**", "assets/scripts/core/**", "source/*/core/**"),
        "lenses": ("engine-programmer", "performance-analyst"),
        "engine_domain": "perf",
    },
    "tests/perf": {
        "patterns": ("tests/**", "assets/tests/**", "source/*/tests/**", "benchmarks/**", "perf/**"),
        "lenses": ("performance-analyst",),
        "engine_domain": None,
    },
    "art/assets": {
        "patterns": ("design/art/**", "assets/models/**", "assets/textures/**", "assets/sprites/**"),
        "lenses": ("art-director", "asset-pipeline-artist"),
        "engine_domain": None,
    },
    "economy/data": {
        "patterns": ("assets/data/**", "content/data/**"),
        "lenses": ("economy-designer", "systems-designer"),
        "engine_domain": None,
    },
    "combat/gameplay": {
        "patterns": (
            "src/gameplay/**",
            "assets/scripts/gameplay/**",
            "source/*/gameplay/**",
            "src/combat/**",
            "assets/scripts/combat/**",
            "source/*/combat/**",
            "src/input/**",
            "assets/scripts/input/**",
            "source/*/input/**",
            "**/features/**",
        ),
        "lenses": ("combat-feel-designer", "systems-designer"),
        "engine_domain": "combat",
    },
}

_ENGINE_GENERALISTS: dict[str, tuple[str, ...]] = {
    "godot": ("godot-specialist",),
    "unity": ("unity-specialist",),
    "unreal": ("unreal-specialist",),
    "web": ("web-specialist",),
    "bevy": ("bevy-specialist",),
    "love2d": ("love2d-specialist",),
    "defold": ("defold-specialist",),
    "gamemaker": ("gamemaker-specialist",),
    "custom": ("custom-specialist",),
    "roblox": ("roblox-luau-specialist", "ugc-specialist"),
    "uefn": ("uefn-verse-specialist", "ugc-specialist"),
}

_ENGINE_DOMAIN_SPECIALISTS: dict[str, dict[str, tuple[str, ...]]] = {
    "shader": {
        "godot": ("godot-shader-specialist",),
        "unity": ("unity-shader-specialist",),
        "web": ("web-rendering-specialist",),
        "bevy": ("bevy-render-ui-specialist",),
        "custom": ("cmake-graphics-specialist",),
        "gamemaker": ("gamemaker-render-ui-specialist",),
    },
    "ui": {
        "unity": ("unity-ui-specialist",),
        "unreal": ("ue-umg-specialist",),
        "bevy": ("bevy-render-ui-specialist",),
        "gamemaker": ("gamemaker-render-ui-specialist",),
    },
    "combat": {
        "unreal": ("ue-gas-specialist",),
        "gamemaker": ("gml-systems-specialist",),
    },
    "network": {
        "unreal": ("ue-replication-specialist",),
        "web": ("web-net-audio-specialist",),
    },
    "audio": {
        "web": ("web-net-audio-specialist",),
        "custom": ("cpp-sdl3-specialist",),
    },
    "perf": {
        "unity": ("unity-dots-specialist", "unity-addressables-specialist"),
        "godot": ("godot-gdextension-specialist",),
        "bevy": ("bevy-ecs-specialist",),
        "love2d": ("lua-perf-specialist",),
        "defold": ("lua-perf-specialist",),
        "custom": ("cmake-graphics-specialist",),
    },
    "dev": {
        "godot": ("godot-gdscript-specialist", "godot-csharp-specialist"),
        "unreal": ("ue-blueprint-specialist",),
        "bevy": ("bevy-ecs-specialist",),
        "gamemaker": ("gml-systems-specialist",),
        "custom": ("cpp-sdl3-specialist",),
    },
}

_TARGET_LENS_HINTS: dict[str, tuple[str, ...]] = {
    "ai": ("ai-programmer",),
    "audio": ("audio-director", "sound-designer", "audio-tech-designer"),
    "sound": ("sound-designer", "audio-tech-designer"),
    "ui": ("ui-programmer", "ux-designer"),
    "ux": ("ux-designer", "accessibility-specialist"),
    "hud": ("ui-programmer", "ux-designer"),
    "vfx": ("vfx-specialist", "lighting-artist"),
    "shader": ("vfx-specialist", "lighting-artist"),
    "lighting": ("lighting-artist",),
    "combat": ("combat-feel-designer", "systems-designer"),
    "network": ("network-programmer", "security-engineer"),
    "netcode": ("network-programmer", "security-engineer"),
    "multiplayer": ("network-programmer", "security-engineer"),
    "economy": ("economy-designer", "balance-simulator"),
    "security": ("security-engineer",),
    "perf": ("performance-analyst",),
    "performance": ("performance-analyst",),
    "level": ("level-designer",),
    "narrative": ("narrative-director", "writer"),
    "save": ("security-engineer", "engine-programmer"),
    "animation": ("tech-animator",),
    "camera": ("camera-designer",),
    "xr": ("xr-specialist",),
    "vr": ("xr-specialist",),
    "pcg": ("pcg-world-specialist",),
    "modding": ("modding-ugc-architect",),
    "accessibility": ("accessibility-specialist",),
    "a11y": ("accessibility-specialist",),
    "localization": ("localization-lead",),
    "l10n": ("localization-lead",),
    "i18n": ("localization-lead",),
}


def normalize_skill_name(skill: str) -> str:
    """Normalize a skill name such as 'gdd', '/ags-gdd', or 'AGS-GDD' -> 'ags-gdd'."""
    cleaned = str(skill or "").strip().lstrip("/").lower().replace("_", "-")
    if not cleaned:
        return ""
    if cleaned in SKILL_ROLES:
        return cleaned
    if not cleaned.startswith("ags-") and f"ags-{cleaned}" in SKILL_ROLES:
        return f"ags-{cleaned}"
    return cleaned


def _normalize_engine(engine: str | None) -> str | None:
    if not engine:
        return None
    norm = str(engine).strip().lower().replace(" ", "")
    if norm in ("", "none", "null", "unset"):
        return None
    aliases = {
        "godot4": "godot",
        "unity6": "unity",
        "ue": "unreal",
        "ue5": "unreal",
        "unrealengine": "unreal",
        "love": "love2d",
        "gamemakerstudio": "gamemaker",
        "gms": "gamemaker",
    }
    return aliases.get(norm, norm)


def _truncate_charter(text: str, limit: int = 140) -> str:
    clean = " ".join(str(text or "").split())
    if len(clean) <= limit:
        return clean
    return clean[: limit - 3].rstrip() + "..."


def _locate_role_file(root: Path, name: str) -> Path | None:
    roles_dir = root / ".ags" / "roles"
    mounted = roles_dir / f"{name}.md"
    if mounted.is_file():
        return mounted
    # Repo dev-mode fallback ONLY when project has no mounted .ags/roles/ directory.
    if not roles_dir.is_dir():
        agents_dir = root / "core" / "agents"
        if agents_dir.is_dir():
            for sub in ("core", "lenses"):
                cand = agents_dir / sub / f"{name}.md"
                if cand.is_file():
                    return cand
            eng_dir = agents_dir / "engines"
            if eng_dir.is_dir():
                for cand in sorted(eng_dir.glob(f"*/{name}.md")):
                    if cand.is_file():
                        return cand
    return None


def _load_role_metadata(root: Path, name: str) -> dict[str, Any] | None:
    md_path = _locate_role_file(root, name)
    if md_path is None:
        return None
    try:
        text = md_path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return None
    meta, _ = parse_frontmatter(text)
    rel_path = md_path.relative_to(root).as_posix()
    category = str(meta.get("role_kind") or "")
    if category not in ("core", "engine", "lens"):
        if name in CORE_ROLES:
            category = "core"
        elif meta.get("engine") or name.endswith("-specialist"):
            category = "engine"
        else:
            category = "lens"
    sandbox = "read-only" if category == "lens" else str(meta.get("sandbox_mode") or "workspace-write")
    desc = str(meta.get("description") or f"{name} specialist role")
    return {
        "name": str(meta.get("name") or name),
        "path": rel_path,
        "category": category,
        "sandbox_mode": sandbox,
        "charter": _truncate_charter(desc, 140),
    }


def _dedupe(items: list[str]) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for item in items:
        if item and item not in seen:
            seen.add(item)
            out.append(item)
    return out


def _parse_team_domain(target: str | None) -> str | None:
    if not target:
        return None
    token = re.split(r"[\s:/]+", str(target).strip().lower())[0].replace("_", "-")
    return token if token in TEAM_DOMAIN_ROLES else None


def _extract_target_lenses(target: str | None) -> list[str]:
    if not target:
        return []
    tokens = [t.replace("_", "-") for t in re.split(r"[\s:/,-]+", str(target).strip().lower()) if t]
    found: list[str] = []
    for tok in tokens:
        found.extend(_TARGET_LENS_HINTS.get(tok, ()))
    return _dedupe(found)


def _engine_domains_for_skill(
    skill: str,
    domain: str | None,
    lenses: list[str],
    target: str | None,
) -> list[str]:
    domains: list[str] = []
    t_low = str(target or "").lower()
    lens_set = set(lenses)
    if skill == "ags-vfx" or "vfx-specialist" in lens_set or "lighting-artist" in lens_set or "shader" in t_low or "vfx" in t_low:
        domains.append("shader")
    if skill in ("ags-art-ux", "ags-localize") or domain == "ui" or "ui-programmer" in lens_set or re.search(r"\b(?:ui|hud|menu)\b", t_low):
        domains.append("ui")
    if domain == "combat" or "combat-feel-designer" in lens_set or "combat" in t_low:
        domains.append("combat")
    if "network-programmer" in lens_set or re.search(r"\b(?:net|netcode|network|multiplayer)\b", t_low):
        domains.append("network")
    if skill == "ags-audio" or domain == "audio" or "sound-designer" in lens_set or "audio-tech-designer" in lens_set:
        domains.append("audio")
    if skill in ("ags-diagnose", "ags-arch-review") or domain == "polish" or "performance-analyst" in lens_set:
        domains.append("perf")
    if skill in ("ags-dev", "ags-verify", "ags-architect", "ags-bugs"):
        domains.append("dev")
    return _dedupe(domains)


def _build_protocol(
    primary: list[dict[str, Any]],
    active_review: list[dict[str, Any]],
    skipped_review: list[dict[str, Any]],
    missing: list[str],
    review_mode: str | None,
) -> str:
    p_names = ", ".join(r["name"] for r in primary)
    if not primary and missing:
        return (
            "Run 'ags sync' to mount .ags/roles/*.md, then read primary and relevant lenses/engine "
            ".ags/roles/*.md before Phase 1, emit 'Active Persona(s): ...', and delegate read-only review via native subagents."
        )
    p_clause = f"primary ({p_names})" if p_names else "primary"
    emit_clause = f"Active Persona(s): {p_names} [+ lens/engine]" if p_names else "Active Persona(s): <primary> [+ lens/engine]"
    ro_review = [r["name"] for r in active_review if r.get("sandbox_mode") == "read-only"]
    rw_review = [r["name"] for r in active_review if r.get("sandbox_mode") != "read-only"]
    if review_mode == "solo" and skipped_review:
        tail = "review roles optional/skipped (review_mode=solo)."
    elif ro_review and rw_review:
        tail = (
            f"delegate read-only review ({', '.join(ro_review)}) "
            f"and review ({', '.join(rw_review)}) via native subagents."
        )
    elif ro_review:
        tail = f"delegate read-only review ({', '.join(ro_review)}) via native subagents."
    elif rw_review:
        tail = f"delegate review ({', '.join(rw_review)}) via native subagents."
    else:
        tail = "delegate read-only review roles via native subagents when configured."
    return f"Read {p_clause} and relevant lenses/engine .ags/roles/*.md before Phase 1; emit '{emit_clause}'; {tail}"


def resolve_skill_roles(
    root: Path,
    skill: str,
    target: str | None = None,
    engine: str | None = None,
    review_mode: str | None = None,
) -> dict[str, Any]:
    """Resolve primary, review, engine, and lens role metadata for a skill invocation."""
    root_path = Path(root)
    norm_skill = normalize_skill_name(skill)
    domain = _parse_team_domain(target) if norm_skill == "ags-team" else None

    if domain is not None:
        spec = TEAM_DOMAIN_ROLES[domain]
    else:
        spec = SKILL_ROLES.get(norm_skill) or {
            "primary": (),
            "review": (),
            "lenses": (),
            "engine_specialist": False,
        }

    primary_names = list(spec.get("primary") or ())
    review_names = list(spec.get("review") or ())
    lens_names = _dedupe(list(spec.get("lenses") or ()) + _extract_target_lenses(target))

    missing: list[str] = []

    def _resolve_list(names: list[str], record_missing: bool = True) -> list[dict[str, Any]]:
        resolved: list[dict[str, Any]] = []
        for nm in _dedupe(names):
            meta = _load_role_metadata(root_path, nm)
            if meta is not None:
                resolved.append(meta)
            elif record_missing and nm not in missing:
                missing.append(nm)
        return resolved

    primary = _resolve_list(primary_names)
    review = _resolve_list(review_names)
    lenses = _resolve_list(lens_names)

    engine_entries: list[dict[str, Any]] = []
    norm_eng = _normalize_engine(engine)
    if spec.get("engine_specialist") and norm_eng:
        gen_names = list(_ENGINE_GENERALISTS.get(norm_eng, ()))
        engine_entries.extend(_resolve_list(gen_names, record_missing=True))
        sub_names: list[str] = []
        for dom in _engine_domains_for_skill(norm_skill, domain, lens_names, target):
            sub_names.extend(_ENGINE_DOMAIN_SPECIALISTS.get(dom, {}).get(norm_eng, ()))
        # Domain sub-specialists are included when mounted without polluting missing[].
        existing_eng = {e["name"] for e in engine_entries}
        for entry in _resolve_list([n for n in sub_names if n not in existing_eng], record_missing=False):
            engine_entries.append(entry)

    eff_review_mode = str(review_mode).strip().lower() if review_mode else None
    is_solo = eff_review_mode == "solo"
    active_review = [] if is_solo else list(review)
    skipped_review = list(review) if is_solo else []

    return {
        "skill": norm_skill,
        "domain": domain,
        "review_mode": eff_review_mode,
        "primary": primary,
        "review": review,
        "active_review": active_review,
        "skipped_review": skipped_review,
        "engine": engine_entries,
        "lenses": lenses,
        "missing": missing,
        "protocol": _build_protocol(primary, active_review, skipped_review, missing, eff_review_mode),
    }


def _normalize_rel_path(raw: str) -> str | None:
    """Normalize an in-repo relative path; reject parent-escape or external absolute paths."""
    p = str(raw or "").strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    if not p or p.startswith("/") or (len(p) >= 2 and p[1] == ":"):
        return None
    if ".." in p.split("/"):
        return None
    return p.lower()


def _match_path_pattern(rel_low: str, pattern: str) -> bool:
    pat = pattern.lower()
    if fnmatch.fnmatchcase(rel_low, pat):
        return True
    if "**/" in pat and fnmatch.fnmatchcase(rel_low, pat.replace("**/", "")):
        return True
    return False


def suggest_lenses_for_paths(
    root: Path,
    rel_paths: list[str],
    engine: str | None = None,
) -> list[dict[str, Any]]:
    """O(1) deterministic path-to-lens matcher returning mounted `.ags/roles/<lens>.md` entries."""
    root_path = Path(root)
    if not rel_paths or not (root_path / ".ags" / "roles").is_dir():
        return []

    norm_eng = _normalize_engine(engine)
    results: list[dict[str, Any]] = []
    seen_roles: set[str] = set()

    for raw in rel_paths:
        rel = _normalize_rel_path(raw)
        if not rel:
            continue
        for domain_label, spec in DOMAIN_PATH_LENSES.items():
            patterns = spec["patterns"]
            if not any(_match_path_pattern(rel, pat) for pat in patterns):
                continue
            candidates = list(spec["lenses"])
            eng_dom = spec.get("engine_domain")
            if norm_eng and eng_dom:
                candidates.extend(_ENGINE_DOMAIN_SPECIALISTS.get(eng_dom, {}).get(norm_eng, ()))
            for role_name in candidates:
                if role_name in seen_roles:
                    continue
                meta = _load_role_metadata(root_path, role_name)
                if meta is not None:
                    seen_roles.add(role_name)
                    results.append({**meta, "domain": domain_label})
            break  # First (most-specific) domain wins per edited path.

    return results
