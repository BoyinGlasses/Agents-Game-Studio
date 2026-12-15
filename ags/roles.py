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


def _team(individual: str, small: str, studio: str, *, review: str = "", other: str = "", engine: bool = False):
    tiers = [group.split() for group in (individual, small, studio)]
    members = [*tiers[0], *tiers[1], *tiers[2], *other.split()]
    reviewers = tuple(review.split())
    return {
        "primary": tuple(n for n in members if n in CORE_ROLES and n not in reviewers),
        "review": reviewers,
        "lenses": tuple(n for n in members if n not in CORE_ROLES),
        "engine_specialist": engine,
        "tiers": tiers,
        "members": members,
    }


# All 9 ags-team domain playbooks matching core/skills/ags-team/references/team-*.md.
TEAM_DOMAIN_ROLES: dict[str, dict[str, Any]] = {
    "audio": _team("tech-artist sound-designer", "audio-director", "localization-lead",
                   other="accessibility-specialist gameplay-coder art-ux-director", engine=True),
    "combat": _team("gameplay-coder", "game-designer tech-artist test-engineer sound-designer vfx-specialist "
                    "lighting-artist asset-pipeline-artist technical-director", "code-reviewer visual-critic",
                    review="technical-director code-reviewer visual-critic", other="ai-programmer", engine=True),
    "level": _team("game-designer gameplay-coder level-designer", "systems-designer art-ux-director art-director lighting-artist",
                   "narrative-director world-builder accessibility-specialist asset-pipeline-artist visual-critic test-engineer",
                   review="visual-critic"),
    "live-ops": _team("producer game-designer live-ops-designer economy-designer", "analytics-engineer community-manager",
                      "writer narrative-director"),
    "narrative": _team("game-designer writer", "narrative-director localization-lead world-builder creative-director",
                       "art-ux-director art-director level-designer", review="creative-director"),
    "polish": _team("test-engineer tech-artist performance-analyst", "sound-designer visual-critic",
                    "gameplay-coder lighting-artist asset-pipeline-artist vfx-specialist code-reviewer",
                    review="visual-critic code-reviewer", other="engine-programmer tools-programmer", engine=True),
    "qa": _team("test-engineer", "qa-lead", "", review="qa-lead visual-critic"),
    "release": _team("producer release-manager", "devops-engineer qa-lead", "analytics-engineer localization-lead technical-director",
                     review="qa-lead technical-director", other="security-engineer network-programmer performance-analyst community-manager"),
    "ui": _team("gameplay-coder art-ux-director ui-programmer ux-designer", "accessibility-specialist art-director visual-critic",
                "asset-pipeline-artist code-reviewer", review="visual-critic code-reviewer", engine=True),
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
    return f"ags-{cleaned}" if f"ags-{cleaned}" in SKILL_ROLES else cleaned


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


def _load_role_metadata(root: Path, name: str) -> dict[str, Any] | None:
    roles_dir = root / ".ags" / "roles"
    md_path = roles_dir / f"{name}.md"
    # Repo dev-mode fallback ONLY when project has no mounted .ags/roles/ directory.
    if not roles_dir.is_dir() and not (root / "project.yaml").exists():
        agents = root / "core/agents"
        md_path = next(agents.glob(f"*/{name}.md"), None) or next(agents.glob(f"engines/*/{name}.md"), md_path)
    try:
        meta, body = parse_frontmatter(md_path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError):
        return None
    category = meta.get("role_kind")
    if meta.get("name") != name or not body.strip() or category not in ("core", "engine", "lens"):
        return None
    desc = " ".join(str(meta.get("description") or name).split())
    return {
        "name": name,
        "path": md_path.relative_to(root).as_posix(),
        "category": category,
        "sandbox_mode": "read-only" if category == "lens" else meta.get("sandbox_mode", "read-only"),
        "charter": desc if len(desc) <= 140 else desc[:137].rstrip() + "...",
    }


def _dedupe(items: list[str]) -> list[str]:
    return list(dict.fromkeys(items))


_PANEL = ["creative-director", "technical-director", "producer", "visual-critic"]


def _team_members(spec, domain, size, mode, target, multiplayer, online, player_data):
    width = {"studio": 3, "small": 2}.get(size, 1)
    members = [role for tier in spec["tiers"][:width] for role in tier]
    if domain == "combat" and re.search(r"\b(ai|npcs?|enem(?:y|ies))\b", target):
        members.append("ai-programmer")
    if domain == "narrative":
        if "pillar conflict" in target:
            members.append("narrative-director")
        if width == 2 and mode != "full":
            members = [n for n in members if n not in ("localization-lead", "world-builder")]
    if domain == "polish" and width == 3:
        if re.search(r"engine|allocator|low.level", target):
            members.append("engine-programmer")
        if re.search(r"tools?|pipeline", target):
            members.append("tools-programmer")
    if domain == "release" and width == 3:
        if multiplayer or online or player_data:
            members.append("security-engineer")
        if multiplayer:
            members.append("network-programmer")
    return members


def _engine_domains_for_skill(skill, domain, lenses, target):
    if domain in ("ui", "audio"):
        return [domain]
    signals = {
        "shader": "vfx-specialist" in lenses or "lighting-artist" in lenses or "shader" in target,
        "ui": "ui-programmer" in lenses or "ux-designer" in lenses or "menu" in target,
        "combat": domain == "combat" or "combat" in target,
        "network": "network-programmer" in lenses,
        "audio": "sound-designer" in lenses,
        "perf": "performance-analyst" in lenses,
        "dev": skill in ("ags-dev", "ags-verify", "ags-architect", "ags-bugs"),
    }
    return [key for key in signals if signals[key]]


def _engine_names(engine, domains, language, specialists, target):
    names = list(_ENGINE_GENERALISTS.get(engine, ()))
    lang = (language or "").strip().lower()
    for domain in domains:
        override = (specialists or {}).get("code" if domain == "dev" else domain)
        if domain == "dev" and engine == "godot" and target.endswith((".gd", ".cs")):
            override = None
            lang = "gdscript" if target.endswith(".gd") else "c#"
        if isinstance(override, str) and re.fullmatch(r"[a-z0-9-]+-specialist", override):
            names.append(override)
            continue
        choices = _ENGINE_DOMAIN_SPECIALISTS[domain].get(engine, ())
        if domain == "dev" and engine == "godot":
            if re.search(r"(?<![a-z0-9_])(?:gdscript|both)(?![a-z0-9_])", lang):
                names.append(choices[0])
            if re.search(r"(?<![a-z0-9_])(?:c#|csharp|both)(?![a-z0-9_])", lang):
                names.append(choices[1])
            if re.search(r"(?<![a-z0-9_])(?:gdextension|c\+\+|cpp)(?![a-z0-9_])", lang):
                names.append("godot-gdextension-specialist")
        elif domain != "dev" or engine != "unreal" or "blueprint" in lang + target:
            names.extend(choices)
    return _dedupe(names)


def _build_protocol(result, needs_engine, needs_target):
    roster = result["roster"]
    mode = result["review_mode"]
    active = ", ".join(roster["active"]) or "none"
    if needs_target:
        return f"Usage: ags-team <domain> <target>. Preview only ({active}). Do not spawn."
    lines = [f"Active set (planned, team.size: {result['team_size']}, review_mode: {mode}): {active}",
             "Read roles before Phase 1. Use lenses via core parents. Emit 'Active Persona(s):' for roles used."]
    if result["skill"] == "ags-gate":
        lines.append(f"Panel: {len(result['phase_panel'])} of 4 required.")
    if result["domain"] and mode != "solo":
        lines.append("PHASE-GATE at user decisions only: " + (", ".join(result["phase_panel"]) or "see playbook"))
    if roster["required_review"]:
        lines.append("Required votes: " + ", ".join(roster["required_review"]))
    reviewers = [r for r in result["active_review"] if r["category"] == "core"]
    if reviewers:
        label = "read-only " if all(r["sandbox_mode"] == "read-only" for r in reviewers) else ""
        lines.append(f"At gate, delegate {label}review ({', '.join(r['name'] for r in reviewers)}) without writes.")
    lines.append("Not spawned: " + (", ".join(roster["skipped"]) or "none"))
    if result["consult"]:
        lines.append("Consult via primary: " + ", ".join(r["name"] for r in result["consult"]))
    gaps = list(result["missing"])
    if gaps:
        gaps.append("run 'ags sync'")
    if needs_engine and not result["engine"]:
        gaps.append("engine")
    lines.append("Skipped checks: " + ("NOT ASSESSED — " + ", ".join(gaps) if gaps else "pending"))
    lines.append("Record calls and returns. Missing votes: NOT ASSESSED.")
    return "\n".join(lines)


def resolve_skill_roles(
    root: Path,
    skill: str,
    target: str | None = None,
    engine: str | None = None,
    review_mode: str | None = None,
    *,
    workflow: str = "standard",
    team_size: str = "individual",
    language: str | None = None,
    story_type: str | None = None,
    handoff_class: str | None = None,
    qa_level: str | None = None,
    strict_visual_gate: bool = True,
    specialists: dict[str, Any] | None = None,
    multiplayer: bool = False,
    online: bool = False,
    player_data: bool = False,
) -> dict[str, Any]:
    """Resolve planned roles before checking mounts."""
    skill = normalize_skill_name(skill)
    target = str(target or "").lower().strip()
    override = re.search(r"(?<!\S)--review(?:=|\s+)(solo|lean|full)(?!\S)", target)
    if override:
        review_mode = override[1]
        target = (target[:override.start()] + target[override.end():]).strip()
    mode = (review_mode or "full").strip().lower()
    sub, *args = re.split(r"[\s:/]+", target, maxsplit=1)
    sub = sub.replace("_", "-")
    domain = sub if skill == "ags-team" and sub in TEAM_DOMAIN_ROLES else None
    spec = TEAM_DOMAIN_ROLES.get(domain, {}) if skill == "ags-team" else SKILL_ROLES.get(skill, {})
    kind = (story_type or "").strip().lower()
    primary = list(spec.get("primary", ()))
    review = list(spec.get("review", ()))
    lenses = list(spec.get("lenses", ()))
    needs_engine = spec.get("engine_specialist", False)
    consult, required, panel = [], [], []
    if domain:
        members = _team_members(spec, domain, team_size, mode, target, multiplayer, online, player_data)
        if mode != "solo" and domain in ("audio", "qa"):
            panel = _PANEL[:3]
        primary = [n for n in primary if n in members]
        lenses = [n for n in lenses if n in members]
        consult = [n for n in spec["members"] if n not in members and n not in review
                   and n not in ("security-engineer", "network-programmer", "ai-programmer")]
        required = [n for n in review if n in members and (mode == "full" or n == "qa-lead" and mode != "solo")]
        if domain == "qa":
            if team_size != "individual":
                primary.append("qa-lead")
            elif mode != "solo":
                required.append("qa-lead")  # Decision points only.
        if domain == "narrative" and mode == "full" and "narrative-director" in lenses:
            required.append("game-designer")
        if domain == "release":
            required.extend(n for n in lenses if n in ("release-manager", "devops-engineer", "security-engineer", "network-programmer"))
    elif skill == "ags-gate":
        primary, review = ["producer"], _PANEL
        if mode != "solo":
            panel = {"minimal": ["producer"], "standard": _PANEL[1:3]}.get(workflow, _PANEL.copy())
        required = list(panel)
        if "visual-critic" not in panel:
            lenses = []
    elif skill == "ags-gtm":
        review = ["technical-director"] if sub == "compliance" else []
        lenses = {"compliance": ["platform-cert-engineer"], "playtest-demo": ["analytics-engineer", "release-manager"],
                  "press-trailer": ["community-manager", "cinematic-director"]}.get(sub, ["community-manager"])
        if sub == "compliance":
            primary = ["producer"]
    elif skill == "ags-simulate":
        primary, review = ["game-designer"], ["qa-lead"]
        lenses = ["balance-simulator", "systems-designer"]
        if sub in ("economy", "monetization", "odds", "idle-curve"):
            lenses.append("economy-designer")
            if sub != "idle-curve":
                review.append("game-designer")
        if sub == "graph-solver":
            lenses.append("pcg-world-specialist")
    elif skill == "ags-dev":
        if kind:
            primary = ["tech-artist" if kind in ("audio", "asset", "visual/feel") else "gameplay-coder"]
        if kind == "config/data":
            needs_engine = False
        else:
            consult = ["test-engineer", "scout"]
    elif skill == "ags-verify":
        review = []
        if sub == "evidence":
            primary, lenses, needs_engine = ["test-engineer"], [], False
        else:
            primary, consult = ["code-reviewer"], ["test-engineer", "scout"]
            if sub != "code-review":
                if qa_level != "minimal" and kind != "config/data":
                    review.append("qa-lead")
                review.append("code-reviewer")
    elif skill == "ags-qa":
        review = ["creative-director"] if sub == "playtest-report" else []
        if sub in ("test-setup", "test-helpers", "smoke-check", "soak-test", "playtest-report"):
            primary = ["test-engineer"]
        lenses = []
    elif skill == "ags-audio":
        primary, review, consult = ["tech-artist"], ["tech-artist"], ["creative-director"]
    elif skill == "ags-art-ux":
        review = [] if sub in ("ux-design", "asset-audit") else ["visual-critic"]
        if sub.startswith("ux-"):
            primary, lenses = ["art-ux-director"], ["ux-designer", "accessibility-specialist"]
        if sub == "art-bible":
            review = ["art-ux-director"]
        elif sub == "asset-spec":
            review = ["art-ux-director"] if mode == "lean" else ["visual-critic", "tech-artist"]
            if mode == "lean":
                required = review
        elif sub in ("asset-produce", "style-lock"):
            required = review
    elif skill == "ags-plan":
        review = ["qa-lead"] if sub == "stories" else ["producer"] if sub in ("epics", "sprint", "milestone") else []
    elif skill == "ags-architect":
        if sub in ("manifest", "adr"):
            review = ["technical-director"]
        else:
            review = ["technical-director", "code-reviewer"]
    elif skill == "ags-gdd":
        if sub in ("map", "map-systems", "next"):
            review.append("producer")
        else:
            review = [] if sub in ("quick", "quick-design") else ["creative-director", "qa-lead"]
    elif skill == "ags-design-review":
        review = ["technical-director"] if sub == "propagate" else []
    elif skill == "ags-ideate":
        if sub in ("prototype", "vertical-slice", "--spike"):
            primary, review = ["prototyper"], [] if "--spike" in target else ["creative-director"]
        else:
            review = [] if workflow == "minimal" else ["creative-director", "art-ux-director", "technical-director", "producer"]
    elif skill == "ags-world":
        review = ["visual-critic"] if sub in ("camera-system", "cutscene-director") else ["creative-director"]
    elif skill == "ags-localize":
        review = []
        if sub in ("cultural-review", "qa"):
            required = ["producer"]
    elif skill == "ags-release":
        review = []
        if sub in ("release-checklist", "launch-checklist"):
            required = ["qa-lead", "technical-director", "producer", "creative-director"]
            if sub == "launch-checklist":
                required.append("release-manager")
        elif sub in ("hotfix", "day-one-patch"):
            lenses = ["release-manager", "lead-programmer"]
            primary = ["gameplay-coder"]
            required = ["code-reviewer", "test-engineer" if sub == "hotfix" else "release-manager", "producer", "qa-lead"]
        else:
            primary, lenses, needs_engine = ["producer"], ["community-manager"], False
    elif skill == "ags-diagnose":
        if sub in ("perf", "security"):
            primary = ["test-engineer" if sub == "perf" else "code-reviewer"]
            review = ["technical-director" if sub == "perf" else "code-reviewer"]
            lenses = []
        else:
            review.append("code-reviewer")
    elif skill in ("ags-new-game", "ags-start", "ags-settings", "ags-skill-ops"):
        primary, review = [], []
        if skill == "ags-start" and sub == "contributor" and args and args[0] in CORE_ROLES:
            consult = args
        if skill == "ags-skill-ops":
            consult = ["scout", "qa-lead"]
        if skill == "ags-settings":
            needs_engine = sub == "engine"
            if "upgrade" in target:
                consult = ["technical-director"]
    elif skill == "ags-arch-review" and sub == "scope":
        primary, review, lenses, needs_engine = ["producer"], [], [], False
    elif skill in ("ags-adopt", "ags-bugs", "ags-arch-review"):
        consult, review = review, []

    if not domain and skill != "ags-gate" and mode == "full":
        required = list(review) + required
    if (skill in ("ags-qa", "ags-verify") or domain == "qa") and sub != "code-review":
        signoff = required if strict_visual_gate else consult
        if kind in ("visual/feel", "visual", "ui", "asset") or (handoff_class or "").lower() == "player-facing":
            signoff.append("visual-critic")
        if kind == "audio":
            signoff.append("tech-artist")
            lenses.append("audio-director")
    if kind != "config/data" and skill in (
        "ags-dev", "ags-verify", "ags-bugs", "ags-gdd", "ags-architect", "ags-qa", "ags-diagnose", "ags-design-review"
    ):
        for token in re.split(r"[\W_]+", target + " " + kind):
            lenses.extend(_TARGET_LENS_HINTS.get(token, ()))

    engines = []
    if needs_engine and (eng := _normalize_engine(engine)):
        domains = _engine_domains_for_skill(skill, domain, lenses, target)
        if domain and team_size != "studio":
            domains = []
        engines = _engine_names(eng, domains, language, specialists, target)
    # Previously: Domain sub-specialists are included when mounted without polluting missing[].
    review = _dedupe(review + required)
    requested = _dedupe(primary + required + lenses + engines)
    skipped = [n for n in _dedupe(spec.get("members", []) + review) if n not in requested]
    selected = _dedupe(requested + panel + ([] if domain else consult))
    mounted = {n: _load_role_metadata(Path(root), n) for n in _dedupe(selected + consult + review)}

    def entries(names):
        return [mounted[n] for n in _dedupe(names) if mounted[n]]

    result = {
        "skill": skill,
        "domain": domain,
        "team_size": team_size,
        "review_mode": mode,
        "primary": entries(primary),
        "review": entries(review),
        "active_review": entries(required),
        "skipped_review": entries([n for n in review if n not in required]),
        "consult": entries(consult),
        "required_review": entries(required),
        "phase_panel": panel,
        "engine": entries(engines),
        "lenses": entries(lenses),
        "missing": [n for n in selected if not mounted[n]],
        "roster": {
            "requested": requested,
            "active": [n for n in requested if mounted[n]],
            "skipped": skipped,
            "required_review": _dedupe(required),
        },
    }
    needs_target = skill == "ags-team" and (not domain or (domain not in ("qa", "release") and not any(args)))
    result["protocol"] = _build_protocol(result, needs_engine, needs_target)
    return result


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
