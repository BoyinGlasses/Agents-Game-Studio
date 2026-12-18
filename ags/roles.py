"""Deterministic Persona Routing Registry and path-to-lens matcher for AGS v4."""

from __future__ import annotations

import fnmatch
import re
import unicodedata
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

READ_ONLY_CORE_ROLES: frozenset[str] = frozenset(
    {
        "code-reviewer",
        "creative-director",
        "qa-lead",
        "scout",
        "technical-director",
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
            "**/shaders/**",
            "**/vfx/**",
            "**/particles/**",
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
            "**/audio/**",
            "**/music/**",
            "**/sfx/**",
            "design/audio/**",
        ),
        "lenses": ("sound-designer", "audio-tech-designer"),
        "engine_domain": "audio",
    },
    "UI/UX": {
        "patterns": (
            "**/ui/**",
            "**/hud/**",
            "**/fonts/**",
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
        "patterns": ("**/ai/**", "**/features/*/ai/**"),
        "lenses": ("ai-programmer",),
        "engine_domain": None,
    },
    "networking": {
        "patterns": ("**/networking/**", "**/netcode/**"),
        "lenses": ("network-programmer", "security-engineer"),
        "engine_domain": "network",
    },
    "cutscenes/cinematics": {
        "patterns": ("**/cutscenes/**", "**/cinematics/**"),
        "lenses": ("cinematic-director", "camera-designer"),
        "engine_domain": None,
    },
    "animation": {
        "patterns": ("**/animation/**", "**/animations/**", "**/anim/**"),
        "lenses": ("tech-animator",),
        "engine_domain": None,
    },
    "save/security": {
        "patterns": ("**/save/**", "**/security/**"),
        "lenses": ("security-engineer", "engine-programmer"),
        "engine_domain": None,
    },
    "localization": {
        "patterns": ("**/localization/**", "**/*.po", "**/*.pot"),
        "lenses": ("localization-lead",),
        "engine_domain": None,
    },
    "narrative": {
        "patterns": ("**/narrative/**", "**/dialogue/**"),
        "lenses": ("narrative-director", "writer"),
        "engine_domain": None,
    },
    "levels/scenes": {
        "patterns": (
            "design/levels/**",
            "**/levels/**",
            "**/scenes/**",
            "**/maps/**",
            "**/*.tscn",
            "**/*.unity",
            "**/*.umap",
            "**/*.prefab",
        ),
        "lenses": ("level-designer", "lighting-artist"),
        "engine_domain": None,
    },
    "engine core": {
        "patterns": ("src/core/**", "assets/scripts/core/**", "assets/_project/core/**", "source/*/core/**"),
        "lenses": ("engine-programmer", "performance-analyst"),
        "engine_domain": "perf",
    },
    "tests/perf": {
        "patterns": ("tests/**", "assets/tests/**", "source/*/tests/**", "benchmarks/**", "perf/**"),
        "lenses": ("performance-analyst",),
        "engine_domain": None,
    },
    "art/assets": {
        "patterns": (
            "design/art/**",
            "**/art/**",
            "**/sprites/**",
            "**/models/**",
            "**/textures/**",
            "**/parallax/**",
            "**/*.glb",
            "**/*.gltf",
        ),
        "lenses": ("art-director", "asset-pipeline-artist"),
        "engine_domain": None,
    },
    "economy/data": {
        "patterns": ("assets/data/**", "content/data/**", "assets/_project/data/**"),
        "lenses": ("economy-designer", "systems-designer"),
        "engine_domain": None,
    },
    "combat/gameplay": {
        "patterns": (
            "**/gameplay/**",
            "**/combat/**",
            "**/input/**",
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


_URI_SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*://")


def _normalize_rel_path(raw: str, root: Path | None = None) -> str | None:
    """Normalize an in-repo path; decode file:// & res:// URIs, map in-repo absolutes, reject external/hidden paths."""
    p = str(raw or "").strip()
    if not p:
        return None
    low = p.lower()
    is_file_uri = low.startswith("file://")
    if is_file_uri:
        from urllib.parse import unquote, urlparse

        parsed = urlparse(p)
        netloc = unquote(parsed.netloc or "")
        path_part = unquote(parsed.path or "")
        if netloc and netloc.lower() != "localhost":
            if len(netloc) == 2 and netloc[1] == ":" and netloc[0].isalpha():
                path_part = f"{netloc}{path_part}"
            else:
                return None
        if len(path_part) >= 3 and path_part[0] == "/" and path_part[2] == ":" and path_part[1].isalpha():
            path_part = path_part[1:]
        p = path_part.replace("\\", "/")
        if not p:
            return None
    elif low.startswith("res://"):
        p = p[6:].replace("\\", "/")
    elif _URI_SCHEME_RE.match(p):
        return None
    else:
        p = p.replace("\\", "/")

    while p.startswith("./"):
        p = p[2:]
    if not p:
        return None
    is_abs = p.startswith("/") or (len(p) >= 2 and p[1] == ":")
    if is_abs or is_file_uri:
        if root is None:
            return None
        cand_path = Path(p)
        if not cand_path.is_absolute():
            return None
        try:
            root_res = Path(root).resolve()
            cand_res = cand_path.resolve()
            if not cand_res.is_relative_to(root_res):
                return None
            p = cand_res.relative_to(root_res).as_posix()
        except (OSError, ValueError):
            return None
        if not p or p == ".":
            return None
    parts = p.split("/")
    if any(seg == ".." or seg.startswith(".") for seg in parts):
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
        rel = _normalize_rel_path(raw, root=root_path)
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


# ---------------------------------------------------------------------------
# Compact Role + Creative DNA Brief Compiler (AGS v4.5.0)
# ---------------------------------------------------------------------------

_SENSORY_FIRST_PRIORITY = (
    "Visual #1 (silhouette, composition, depth, motion, light/shadow) "
    "-> Audio #2 (5-layer OST, 3-layer soundscape, 4-zone SFX, Ma) "
    "-> Backend #3 (solid, stutter-free systems)"
)

_ENGINE_DOC_PACK: dict[str, str] = {
    "love2d": "love2d-defold",
    "defold": "love2d-defold",
    "roblox": "ugc",
    "uefn": "ugc",
}

_ALL_ENGINE_ROLES: frozenset[str] = frozenset(
    {r for rs in _ENGINE_GENERALISTS.values() for r in rs}
    | {r for em in _ENGINE_DOMAIN_SPECIALISTS.values() for rs in em.values() for r in rs}
)

_CRAFT_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "art_asset": (
        "2D Multi-Pass (*Dead Cells* Indexed Palette LUT + `_n.png` Normal + `_g.png` Glow) or *Hades* 3D-to-2D painted; NEVER raw geometric programmer art for heroes/bosses.",
        "Lock silhouette readability, bottom-to-top value gradient (*TF2*), 60-30-10 focal palette + detail rest areas, gamut masking (*Gurney*), and grayscale staging first (*Framed Ink*).",
        "Animation continuity: asymmetric anticipation (1-3f player vs telegraphed enemy), favoring keys, arc smears, seamless loop seam, and 1-2f overlapping follow-through.",
        "Edge control (*Craig Mullins*): sharp edges & high contrast at focal points, soft/lost edges in periphery; verify with `ags media check sprite`.",
    ),
    "ui_ux": (
        "Kinetic thematic UI (*Persona 5* motion choreography) or Diegetic/Spatial UI (*Dead Space*); ban flat SaaS-slop cards and default system fonts.",
        "Apply *Don Norman* affordances, clear signifiers, and immediate visual/audio touch feedback; apply *Fumito Ueda* HUD subtraction (cut redundant chrome).",
        "Enforce 3.5-5% safe areas, readable typography hierarchy (`>=16px` body + fallback fonts), and mandatory initial gamepad/keyboard focus.",
        "Verify UI contrast, value separation, and font compliance via `ags media check font` and `ags media check value`.",
    ),
    "lighting_shader": (
        "Lighting as 'Invisible Hand' (*Naughty Dog*): motivated Key-Fill-Rim, *Roger Deakins* Negative Fill subtraction, Bounce GI, and locked exposure.",
        "Notan light/dark grouping first; Colored Shadows via Ramp LUT (never muddy grey/black); **AO-as-Shadow-Nudge** (modulate `N.L` BEFORE ramp lookup, never multiply AO on final RGB).",
        "Crisp contact shadows + distance-matched penumbra; *Firewatch* atmospheric fog color banding; Selective HDR Bloom (`threshold >= 1.0`).",
        "Keep shaders `NaN`-safe across platforms, pre-warm PSOs, and verify with `ags media check shader`.",
    ),
    "vfx_juice": (
        "Shape Before Color & Read Priority (*Riot VFX*): readable in grayscale and NEVER obscure enemy telegraphs; 3-phase Fast-In Slow-Out (`0-30% / 10-20% / 50-80%`).",
        "Use **Alpha Erosion** (`step`/`smoothstep` grayscale noise) + color temperature ramp (HDR white-yellow -> orange/red -> dark ash); ban linear alpha fade.",
        "**5-Layer Impact Anatomy**: (1) Telegraph -> (2) Arc Smear Ribbon -> (3) 1-2f Impact Core + Dark Alpha Backing -> (4) Velocity Sparks/Debris -> (5) Shockwave/Point-Light/Eroding Smoke/Decal.",
        "Hitstop Symphony (*Sakurai* / *Swink*): local hitstop + directional trauma^2 shake + hit-flash + recoil + 4-zone SFX; pass *Vlambeer* Empty Room Test & 3-frame VFX critique (`Telegraph/Peak/Dissolve`).",
    ),
    "parallax_level": (
        "**7-Plane Parallax Depth Stack**: Sky (`0.05x`) -> Far Vista (`0.2x`) -> Mid-Far (`0.5x`) -> Action (`1.0x`) -> Mid-Atmo -> Near-Foreground Framing (`1.25x`) -> Post Grade + pixel-perfect snap.",
        "*Kurosawa* living weather/wind/dust in every frame; *Valve/Disney* sightlines, macro Weenies, and environmental storytelling vignettes.",
        "*Kishotenketsu* 4-beat evolution (`Ki->Sho->Ten->Ketsu`), *Mario 1-1* invisible FTUE (safe sandbox -> low-cost fail -> forced positive teach), and *Miyazaki Ma* quiet breathing vistas.",
        "Hybrid Procedural (*Spelunky*): guaranteed critical path + handcrafted room templates + rule-based spawning (never raw noise maps).",
    ),
    "camera_cutscene": (
        "Camera comfort (*Itay Keren*): dead-zone window, turnaround hysteresis (`0.18-0.30s`), ground-latch Y, exponential damp (`1 - exp(-lambda*dt)`), and boss/player dual-framing.",
        "*Walter Murch* Rule of Six (`Emotion 51%` -> Story -> Rhythm -> Eye-Trace -> 2D -> 3D), *Fury Road* center-frame action editing, and J-cut/L-cut (`0.2-0.5s` audio lead).",
        "*Spielberg* 3-plane depth staging + *Satoshi Kon* graphic/motion match cuts + *Kojima* musical needle-drop on vista reveal.",
        "Cutscene Sandbox Contract: zero softlocks, seamless `0.4-0.8s` gameplay blend, and NO frozen idle actors (breathing, weight shift, gaze, cloth micro-acting).",
    ),
    "audio_music": (
        "**5-Layer Music Orchestration**: Lead Melody + Counter-Melody + Open Harmonic Bed + Clean Bass Foundation + Ostinato/Rhythmic Engine with register separation & timbral contrast.",
        "Transform 1-3 leitmotifs across 4 emotional states (Explore -> Tension -> Combat/Boss -> *Ma* `0.3-0.6s` silence + Reward) via vertical layering + bar-quantized horizontal transitions.",
        "**3-Layer Living Ambient Soundscape**: seamless Base Bed (`-22 LUFS`) + Spatial Localized Emitters + Probabilistic Living Details (`4-18s`, EQ-pocketed) + `1.5-3s` zone reverb crossfade.",
        "**4-Zone Phase-Aligned Combat SFX (`Weapon x Material`)**: Transient (`0-10ms`, `2-8kHz`) + Body (`100Hz-2kHz`) + Sub (`20-150Hz`) + Tail; **DICE HDR Audio** (`-14/-16 LUFS`, `-1.0 dBTP`, polyphony `<=4`, `>=40ms` cooldown).",
    ),
    "narrative": (
        "*Hades* Contextual Dialogue Priority Queue: tag lines/barks with state metadata (weapon, last death, boss, bond) so failures advance story and kill repetitive lines.",
        "*Yoko Taro* backwards emotional architecture: lock the climactic emotional payoff first, then shape pacing, UI, and audio toward that moment.",
        "Distinct character voice rhythms (identifiable without speaker names), subtext-first economy, barks `<=2` lines, zero generic AI-cliche prose.",
        "Keep every narrative/UI string localization-ready and free of hardcoded unextracted text.",
    ),
    "combat_design": (
        "Boss & Combat Choreography ('The Dance'): clear conversational tempo (telegraph -> evade/parry -> punish window) with deceptive catch-frames.",
        "Synchronize sharp audio telegraphs with readable visual wind-ups so cues cut through combat clutter; evolve boss phases via spatial rule shifts.",
        "Risk/reward punish windows (light poke vs heavy stagger recovery) + player-driven baiting and *Hitchcock* suspense over cheap surprise.",
        "Validate combat numbers with deterministic `ags simulate combat-ttk` and verify feel in an isolated Empty Room Test.",
    ),
    "engineering": (
        "Uphold Sensory-First hierarchy (`Visual #1 -> Audio #2 -> Backend #3`): zero frame-time spikes, softlocks, or state drift under real gameplay.",
        "Pin engine APIs against `docs/engine-reference/<engine>/VERSION.md` before coding; ban placeholder art/audio/fonts in Production+ stages.",
        "Keep gameplay tuning data-driven (zero hardcoded magic numbers) and verify changes deterministically via `ags verify` / `ags media check all`.",
        "Report every unrun check honestly as `NOT ASSESSED`; never fabricate receipts or bypass story/visual gates.",
    ),
}


def _extract_style_dna(root: Path, cfg: dict[str, Any]) -> dict[str, Any]:
    from ags.config import get_nested, load_yaml

    rel = str((cfg.get("creative") or {}).get("style_bible") or "design/art/style-bible.yaml")
    path = root / rel
    if not path.is_file():
        return {"exists": False, "path": rel, "summary": f"missing ({rel})"}
    data = load_yaml(path).data
    dim = get_nested(data, "dimension") or (cfg.get("creative") or {}).get("dimension") or "unset"
    art_style = get_nested(data, "art_style") or ""
    render_mode = get_nested(data, "sprites_2d.render_mode") or ""
    tonemapper = get_nested(data, "lighting.tonemapper") or ""
    key_k = get_nested(data, "lighting.key_temp_k")
    fill_k = get_nested(data, "lighting.fill_temp_k")
    bloom = get_nested(data, "lighting.bloom_threshold")
    pal = get_nested(data, "palette")
    pal_bits: list[str] = []
    if isinstance(pal, dict):
        for k in ("background", "foreground", "accent", "danger"):
            v = pal.get(k)
            if isinstance(v, list) and v:
                pal_bits.append(f"{k}={','.join(str(x) for x in v[:2])}")
    parts = [f"dim={dim}"]
    if art_style and not str(art_style).startswith("["):
        parts.append(f"style={str(art_style)[:48]}")
    if render_mode:
        parts.append(f"render={render_mode}")
    if pal_bits:
        parts.append("palette(" + "; ".join(pal_bits[:3]) + ")")
    light_bits = []
    if tonemapper:
        light_bits.append(str(tonemapper))
    if key_k and fill_k:
        light_bits.append(f"{key_k}K/{fill_k}K")
    if bloom is not None:
        light_bits.append(f"bloom>={bloom}")
    if light_bits:
        parts.append("light(" + ", ".join(light_bits) + ")")
    return {
        "exists": True,
        "path": rel,
        "dimension": str(dim),
        "art_style": str(art_style),
        "render_mode": str(render_mode),
        "palette": pal_bits,
        "lighting": light_bits,
        "summary": " | ".join(parts),
    }


def _extract_sound_dna(root: Path) -> dict[str, Any]:
    rel = "design/audio/sound-bible.md"
    path = root / rel
    if not path.is_file():
        return {"exists": False, "path": rel, "summary": f"missing ({rel})"}
    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return {"exists": False, "path": rel, "summary": f"unreadable ({rel})"}
    pillars: list[str] = []
    in_pillars = False
    for raw in text.splitlines()[:140]:
        line = raw.strip()
        if re.match(r"^#{2,4}\s+.*(?:pillar|sonic identity|audio vision)", line, re.I):
            in_pillars = True
            continue
        if line.startswith("#"):
            in_pillars = False
            continue
        if in_pillars and line and not line.startswith(("|", "---", "[")):
            cleaned = re.sub(r"^(?:[-*]|\d+\.)\s*", "", line).replace("**", "").strip()
            if cleaned and not cleaned.startswith("[") and len(cleaned) >= 4:
                pillars.append(cleaned[:72])
                if len(pillars) >= 2:
                    break
    lufs = re.findall(r"-\d+(?:\.\d+)?\s*(?:LUFS|dBTP)", text, re.I)
    loudness = ", ".join(dict.fromkeys(x.strip() for x in lufs[:3]))
    parts = []
    if pillars:
        parts.append("pillars: " + "; ".join(pillars))
    if loudness:
        parts.append(f"loudness: {loudness}")
    summary = " | ".join(parts) if parts else f"present ({rel})"
    return {"exists": True, "path": rel, "pillars": pillars, "loudness": loudness, "summary": summary}


def _extract_engine_pin(root: Path, engine_name: str | None) -> dict[str, Any]:
    norm_eng = _normalize_engine(engine_name)
    if not norm_eng:
        return {"exists": False, "path": None, "summary": "engine unset"}
    pack = _ENGINE_DOC_PACK.get(norm_eng, norm_eng)
    rel = f"docs/engine-reference/{pack}/VERSION.md"
    path = root / rel
    if not path.is_file():
        return {"exists": False, "path": rel, "summary": f"not mounted ({rel})"}
    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return {"exists": False, "path": rel, "summary": f"unreadable ({rel})"}
    fields: dict[str, str] = {}
    for line in text.splitlines()[:30]:
        m = re.match(r"^\|\s*\*\*([^*]+)\*\*\s*\|\s*([^|]+)\|", line)
        if m:
            fields[m.group(1).strip().lower()] = m.group(2).strip()
    pack_label = fields.get("engine pack") or pack
    risk = fields.get("risk level") or (
        f"cutoff {fields['llm knowledge cutoff']} (verify post-cutoff APIs)"
        if "llm knowledge cutoff" in fields
        else "check VERSION.md"
    )
    ver_val = next((v for k, v in fields.items() if k.startswith("engine version")), "")
    bits = [pack_label[:54]]
    if ver_val:
        bits.append(f"v={ver_val}")
    bits.append(f"risk={risk[:56]}")
    return {"exists": True, "path": rel, "pack": pack, "version": ver_val, "risk": risk, "summary": " | ".join(bits)}


def _select_craft_key(skill: str, mode: str | None, lenses: list[str], target: str | None, domain: str | None) -> str:
    m = (mode or "").lower()
    t = (target or "").lower()
    lset = set(lenses)
    if m in ("sound-bible", "produce-sfx", "middleware", "adaptive-dsp"):
        return "audio_music"
    if m in ("ux-design", "ux-review"):
        return "ui_ux"
    if m in ("art-bible", "style-lock", "asset-spec", "asset-produce", "asset-audit"):
        return "art_asset"
    if m in ("lookdev-lighting", "shader-recipe"):
        return "lighting_shader"
    if m in ("vfx-particles", "juice-matrix"):
        return "vfx_juice"
    if m in ("camera-system", "cutscene-director"):
        return "camera_cutscene"
    if m == "narrative-voice":
        return "narrative"
    if m in ("level-blockout", "ftue-pacing"):
        return "parallax_level"
    if skill == "ags-audio" or domain == "audio":
        return "audio_music"
    if domain == "ui":
        return "ui_ux"
    if skill == "ags-vfx":
        return "lighting_shader" if any(k in t for k in ("shader", "light", "lookdev", "shadow")) else "vfx_juice"
    if skill == "ags-art-ux":
        return "ui_ux" if any(k in t for k in ("ui", "ux", "hud", "menu")) else "art_asset"
    if domain == "narrative":
        return "narrative"
    if skill == "ags-world" or domain == "level":
        return "parallax_level"
    if domain == "combat" or (skill in ("ags-gdd", "ags-dev", "ags-ideate") and any(k in t for k in ("boss", "combat", "parry", "melee", "fight"))):
        return "combat_design"
    if lset & {"audio-director", "sound-designer", "audio-tech-designer"}:
        return "audio_music"
    if lset & {"ui-programmer", "ux-designer"}:
        return "ui_ux"
    if lset & {"vfx-specialist", "combat-feel-designer"}:
        return "vfx_juice"
    if "lighting-artist" in lset:
        return "lighting_shader"
    if lset & {"camera-designer", "cinematic-director"}:
        return "camera_cutscene"
    if lset & {"narrative-director", "writer"}:
        return "narrative"
    if "level-designer" in lset or "parallax" in t:
        return "parallax_level"
    if lset & {"art-director", "asset-pipeline-artist", "tech-animator"}:
        return "art_asset"
    return "engineering"


def _select_independent_critics(
    norm_skill: str,
    active_role: str,
    roles_info: dict[str, Any],
    spec: dict[str, Any],
) -> list[str]:
    for tier in (
        [r["name"] for r in roles_info.get("active_review") or ()],
        [r["name"] for r in roles_info.get("review") or ()],
        list(spec.get("review", ())),
    ):
        critics = _dedupe([c for c in tier if c != active_role])
        if critics:
            return critics
    fallbacks = (
        ("visual-critic", "creative-director", "art-ux-director")
        if norm_skill in ("ags-art-ux", "ags-vfx", "ags-world")
        else ("code-reviewer", "technical-director", "qa-lead")
    )
    return [next(c for c in fallbacks if c != active_role)]


def compile_role_brief(
    root: Path,
    skill: str,
    role: str | None = None,
    lenses: list[str] | None = None,
    target: str | None = None,
    mode: str | None = None,
    *,
    _cfg: dict[str, Any] | None = None,
    _roles_info: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compile a compact (~15-24 line) ready-to-paste role brief with Creative DNA and Craft Checklist."""
    from ags.config import find_project_root, resolve_config

    root_path = find_project_root(root)
    norm_skill = normalize_skill_name(skill)
    eff_target = target if target else mode
    cfg = _cfg if _cfg is not None else resolve_config(root_path)
    vals = cfg["values"]
    eng_name = cfg["engine"].get("name")
    creative_cfg = cfg.get("creative") or {}

    roles_info = _roles_info if _roles_info is not None else resolve_skill_roles(
        root_path,
        norm_skill,
        target=eff_target,
        engine=eng_name,
        review_mode=vals.get("review_mode"),
        workflow=cfg.get("effective_workflow") or "standard",
        team_size=vals.get("team.size") or "individual",
        language=cfg["engine"].get("language"),
        qa_level=vals.get("qa.level"),
        strict_visual_gate=bool(creative_cfg.get("strict_visual_gate_effective", True)),
        specialists=cfg.get("specialists"),
    )

    spec = TEAM_DOMAIN_ROLES.get(roles_info["domain"], {}) if roles_info.get("domain") else SKILL_ROLES.get(norm_skill, {})
    mounted_primary = [r["name"] for r in roles_info["primary"]]
    requested_core = [n for n in roles_info["roster"]["requested"] if n in CORE_ROLES]
    active_role = (
        role.strip().lower()
        if role and role.strip()
        else (mounted_primary[0] if mounted_primary else (requested_core[0] if requested_core else (spec.get("primary") or ("gameplay-coder",))[0]))
    )
    role_meta = next(
        (r for k in ("primary", "review", "active_review", "engine", "consult") for r in roles_info.get(k) or () if r.get("name") == active_role),
        None,
    ) or _load_role_metadata(root_path, active_role)
    sandbox_mode = role_meta["sandbox_mode"] if role_meta else ("read-only" if active_role in READ_ONLY_CORE_ROLES else "workspace-write")
    role_path = role_meta["path"] if role_meta else f".ags/roles/{active_role}.md"
    role_charter = role_meta["charter"] if role_meta else f"Specialist role `{active_role}` for {norm_skill}."

    planned_lenses = [r["name"] for r in roles_info["lenses"]] or [
        n for n in roles_info["roster"]["requested"] if n not in CORE_ROLES and n not in _ALL_ENGINE_ROLES
    ]
    resolved_lenses = _dedupe([*(x.strip().lower() for x in (lenses or []) if x and x.strip()), *planned_lenses])
    resolved_engine = [r["name"] for r in roles_info["engine"]] or [
        n for n in roles_info["roster"]["requested"] if n in _ALL_ENGINE_ROLES
    ]

    style_dna = _extract_style_dna(root_path, cfg)
    sound_dna = _extract_sound_dna(root_path)
    engine_pin = _extract_engine_pin(root_path, eng_name)
    creative_dna = {
        "engine": eng_name or "none",
        "stage": vals.get("project.stage") or "unset",
        "dimension": style_dna.get("dimension") or creative_cfg.get("dimension") or "unset",
        "genres": list(cfg.get("genres") or []),
        "review_mode": roles_info["review_mode"],
        "style_bible": style_dna,
        "sound_bible": sound_dna,
        "engine_pin": engine_pin,
    }

    craft_key = _select_craft_key(norm_skill, mode, resolved_lenses, eff_target, roles_info.get("domain"))
    craft_checklist = list(_CRAFT_CHECKLISTS[craft_key])

    critics = _select_independent_critics(norm_skill, active_role, roles_info, spec)
    critic_protocol = {
        "generator": active_role,
        "critics": critics,
        "independent": True,
        "read_only_critic": True,
        "max_passes": 2,
        "rule": (
            f"Generator (`{active_role}`) != Independent Critic ({', '.join(f'`{c}`' for c in critics)}, read-only). "
            "Score against Mastercraft Checklist; cap targeted refinement at 1-2 passes to preserve artistic identity."
        ),
    }

    header_suffix = f"/{mode}" if mode else (f"/{roles_info['domain']}" if roles_info.get("domain") else "")
    lines = [
        f"# AGS Brief: {norm_skill}{header_suffix} -- `{active_role}` ({sandbox_mode})",
        f"- **Role**: `{role_path}` -- {role_charter}",
        f"- **Lenses**: {', '.join(f'`{x}`' for x in resolved_lenses) or 'none'} | **Engine**: {', '.join(f'`{x}`' for x in resolved_engine) or 'none'}",
        f"- **Sensory-First Priority**: {_SENSORY_FIRST_PRIORITY}",
        (
            f"- **Project**: engine={creative_dna['engine']} | stage={creative_dna['stage']} "
            f"| dim={creative_dna['dimension']} | genres={','.join(creative_dna['genres']) or 'none'} "
            f"| review={creative_dna['review_mode']}"
        ),
        f"- **Creative DNA (Art)**: {style_dna['summary']}",
        f"- **Creative DNA (Audio)**: {sound_dna['summary']}",
        f"- **Engine Risk Pin**: {engine_pin['summary']}",
    ]
    if target:
        lines.append(f"- **Target**: {target}")
    lines.append("## Mastercraft Checklist")
    for item in craft_checklist:
        lines.append(f"- {item}")
    lines.append("## Bounded Critique Protocol (1-2 Passes Max)")
    lines.append(f"- {critic_protocol['rule']}")

    return {
        "skill": norm_skill,
        "mode": mode,
        "domain": roles_info.get("domain"),
        "target": target,
        "role": active_role,
        "role_path": role_path,
        "sandbox_mode": sandbox_mode,
        "lenses": resolved_lenses,
        "engine_role": resolved_engine,
        "priority": _SENSORY_FIRST_PRIORITY,
        "craft_domain": craft_key,
        "craft_checklist": craft_checklist,
        "creative_dna": creative_dna,
        "critic_protocol": critic_protocol,
        "brief": "\n".join(lines),
    }


def _compile_subagent_briefs(
    root: Path,
    skill: str,
    roles_info: dict[str, Any],
    parent: dict[str, Any],
    *,
    target: str | None = None,
    mode: str | None = None,
) -> list[dict[str, Any]]:
    """Compile concise per-role delta briefs sharing the parent brief's Creative DNA and checklist."""
    norm_skill = normalize_skill_name(skill)
    planned: list[tuple[str, str]] = []
    meta_by_name: dict[str, dict[str, Any]] = {}
    seen: set[str] = set()
    for kind, key in (("primary", "primary"), ("review", "active_review"), ("engine", "engine")):
        for entry in roles_info.get(key) or []:
            name = entry["name"]
            meta_by_name.setdefault(name, entry)
            if name not in seen:
                seen.add(name)
                planned.append((kind, name))
    if not planned:
        for name in (roles_info.get("roster") or {}).get("requested") or []:
            if name in CORE_ROLES or name in _ALL_ENGINE_ROLES:
                if name not in seen:
                    seen.add(name)
                    planned.append(("engine" if name in _ALL_ENGINE_ROLES else "primary", name))
    spec = TEAM_DOMAIN_ROLES.get(roles_info["domain"], {}) if roles_info.get("domain") else SKILL_ROLES.get(norm_skill, {})
    suffix = f"/{mode}" if mode else (f"/{roles_info['domain']}" if roles_info.get("domain") else "")
    lenses_s = ", ".join(f"`{x}`" for x in parent.get("lenses") or ()) or "none"
    craft_key = parent.get("craft_domain") or "engineering"
    out: list[dict[str, Any]] = []
    for kind, rname in planned[:5]:
        meta = meta_by_name.get(rname) or _load_role_metadata(root, rname)
        sandbox_mode = meta["sandbox_mode"] if meta else ("read-only" if rname in READ_ONLY_CORE_ROLES else "workspace-write")
        role_path = meta["path"] if meta else f".ags/roles/{rname}.md"
        charter = meta["charter"] if meta else f"Specialist role `{rname}` for {norm_skill}."
        critics = _select_independent_critics(norm_skill, rname, roles_info, spec)
        scope = [f"craft={craft_key}"]
        if kind == "primary":
            scope.append(f"lenses={lenses_s}")
        if target:
            scope.append(f"target={target}")
        mandate = (
            f"- **Critique**: Independent read-only critic (`{rname}` != generator); "
            "score against parent brief's Creative DNA & Mastercraft Checklist (max 2 passes)."
            if kind == "review"
            else f"- **Protocol**: Apply parent brief's Creative DNA & Mastercraft Checklist; "
            f"independent critic: {', '.join(f'`{c}`' for c in critics)} (read-only, max 2 passes)."
        )
        out.append(
            {
                "role": rname,
                "kind": kind,
                "sandbox_mode": sandbox_mode,
                "role_path": role_path,
                "brief": "\n".join(
                    [
                        f"# Subagent Brief: {norm_skill}{suffix} -- `{rname}` ({kind}, {sandbox_mode})",
                        f"- **Role**: `{role_path}` -- {charter}",
                        f"- **Scope**: {' | '.join(scope)}",
                        mandate,
                    ]
                ),
            }
        )
    return out


_EXTRA_SKILL_MODES: dict[str, tuple[str, ...]] = {
    "ags-dev": ("implement", "readiness"),
    "ags-verify": ("evidence", "code-review"),
    "ags-qa": ("test-setup", "test-helpers", "smoke-check", "soak-test", "playtest-report"),
    "ags-bugs": ("report", "triage", "fix"),
    "ags-plan": ("stories", "epics", "sprint", "milestone"),
    "ags-architect": ("manifest", "adr"),
    "ags-gdd": ("map", "next", "quick"),
    "ags-design-review": ("propagate", "consistency"),
    "ags-simulate": ("monetization",),
    "ags-gtm": ("compliance", "playtest-demo", "press-trailer"),
    "ags-localize": ("cultural-review", "qa"),
    "ags-release": ("release-checklist", "launch-checklist", "hotfix", "day-one-patch"),
    "ags-arch-review": ("scope",),
    "ags-settings": ("engine",),
    "ags-start": ("contributor",),
}


def _valid_modes_for_skill(norm_skill: str) -> frozenset[str]:
    modes = {m for m, _, _ in _SKILL_ROUTE_RULES.get(norm_skill, ()) if m}
    modes.update(_EXTRA_SKILL_MODES.get(norm_skill, ()))
    return frozenset(modes)


def attach_preflight_briefs(payload: dict[str, Any], root: Path | None = None) -> dict[str, Any]:
    """Attach compiled `brief` and `subagent_briefs` onto a preflight payload dict."""
    from ags.config import resolve_config

    resolved_root = Path(root) if root is not None else Path(payload.get("project_root") or ".")
    skill = str(payload.get("skill") or "ags-start")
    norm_skill = normalize_skill_name(skill)
    target = payload.get("system") or payload.get("target")
    roles_info = payload.get("roles") or {}
    sub = re.split(r"[\s:]+", str(target or "").strip().lower(), maxsplit=1)[0].replace("_", "-") if target else None
    mode = sub if sub and sub in _valid_modes_for_skill(norm_skill) else None
    shared_cfg = payload if ("values" in payload and "engine" in payload) else resolve_config(resolved_root)
    shared_roles = roles_info if ("roster" in roles_info and "primary" in roles_info) else None
    tgt_str = str(target) if target else None
    compiled = compile_role_brief(
        resolved_root, norm_skill, target=tgt_str, mode=mode, _cfg=shared_cfg, _roles_info=shared_roles,
    )
    return {
        **payload,
        "brief": compiled["brief"],
        "subagent_briefs": _compile_subagent_briefs(
            resolved_root, norm_skill, roles_info, compiled, target=tgt_str, mode=mode,
        ),
    }


# ---------------------------------------------------------------------------
# Deterministic Bilingual Request Router (EN + VI, AGS v4.5.0)
# ---------------------------------------------------------------------------

_GREETINGS: frozenset[str] = frozenset(
    "hi|hello|hey|yo|hola|ok|okay|k|thanks|thank you|thx|ty|yes|no|yep|nope|sure|cool|nice|good|great|ping|test|h|hm|hmm|uh|um|bye|goodbye|good morning|good afternoon|good evening|chao|xin chao|alo|cam on|okela|oke|duoc|roi|vang|da|tam biet|chao ban|chao em|chao anh|chao buoi sang|chao buoi toi|haha|hehe|lol".split("|")
)

# Each skill maps to (mode_or_None, weight, "pipe|separated|folded|phrases") matching EN + VI w/ or w/o diacritics.
_SKILL_ROUTE_RULES: dict[str, tuple[tuple[str | None, int, str], ...]] = {
    "ags-art-ux": (
        ("art-bible", 5, "art bible|visual identity|visual direction|art direction|gamut mask|gamut masking|dinh huong my thuat|phong cach hinh anh|phong cach my thuat"),
        ("art-bible", 3, "art style|palette|bang mau|my thuat|silhouette"),
        ("style-lock", 6, "style bible|style lock|master anchor|master anchors|palette lock|khoa style|khoa phong cach"),
        ("asset-spec", 5, "asset spec|asset inventory|asset nnn|danh sach asset|dac ta asset"),
        ("asset-produce", 5, "sprite sheet|spritesheet|pixel art|3d model|character art|character design|normal map|multi pass|dead cells|hades painted|smear frame|ve nhan vat|tao sprite|tao model|asset 2d|asset 3d|hoat anh nhan vat"),
        ("asset-produce", 3, "sprite|sprites|glb|gltf|portrait|texture|animation|animations|rigging|hoat anh|nhan vat"),
        ("asset-audit", 5, "asset audit|audit asset|orphan asset|kiem tra asset|kiem duyet asset"),
        ("ux-design", 5, "ux design|ui design|diegetic ui|spatial ui|inventory ui|menu ui|thiet ke ui|thiet ke ux|thiet ke giao dien|man hinh menu|giao dien hud"),
        ("ux-design", 3, "hud|ui|ux|menu|menus|typography|font|fonts|wireframe|giao dien|nut bam|thanh mau"),
        ("ux-review", 6, "ux review|ui review|ui audit|ux audit|review giao dien|danh gia ui|danh gia ux"),
    ),
    "ags-vfx": (
        ("lookdev-lighting", 5, "lookdev|look dev|color script|colored shadow|colored shadows|rim light|bounce light|global illumination|negative fill|fog banding|atmospheric fog|anh sang|do bong|bong do|chieu sang|suong mu"),
        ("lookdev-lighting", 3, "lighting|notan|tonemap|tonemapping|bloom|shadow|shadows"),
        ("shader-recipe", 6, "shader recipe|ramp lut|ao nudge|cel shading|cel shader|toon shader|outline shader|material shader|viet shader|shader do bong"),
        ("shader-recipe", 4, "shader|shaders|hlsl|gdshader|wgsl|glsl"),
        ("vfx-particles", 6, "vfx particles|alpha erosion|hieu ung don danh|hieu ung ky nang|hat particle|hieu ung no|hieu ung chem"),
        ("vfx-particles", 4, "vfx|particle|particles|slash|shockwave|explosion|sparks|hieu ung|tia lua"),
        ("juice-matrix", 6, "juice matrix|game feel|hitstop|hit stop|hit flash|screenshake|screen shake|coyote time|input buffer|empty room test|cam giac danh|rung man hinh|phan hoi don danh|cam giac dieu khien"),
        ("juice-matrix", 3, "juice|recoil|3cs|don danh|luc danh"),
        ("audit", 6, "vfx audit|shader audit|kiem tra vfx|kiem tra shader"),
    ),
    "ags-audio": (
        ("sound-bible", 6, "sound bible|sonic identity|audio pillar|hdr audio|living soundscape|am thanh moi truong|ban do am thanh|thiet ke am thanh"),
        ("sound-bible", 3, "soundscape|ambience|ambient|loudness|lufs|audio|sound design|am thanh"),
        ("produce-sfx", 6, "produce sfx|sound effect|sound effects|synth sfx|master audio|combat sfx|am thanh don danh|am thanh va cham|am thanh ui|hieu ung am thanh|tieng kiem"),
        ("produce-sfx", 4, "sfx|foley|mastering|footstep|footsteps|tieng dong"),
        ("middleware", 6, "fmod|wwise|metasounds|audio bus|rtpc|soundbank|voice stealing|polyphony|audio middleware"),
        ("adaptive-dsp", 6, "adaptive music|adaptive dsp|dsp clock|rhythm sync|vertical layering|horizontal resequencing|nhac nen|hoa sac|phoi khi|nhac boss|nhac game|ban nhac"),
        ("adaptive-dsp", 4, "ost|music|soundtrack|bgm|leitmotif|orchestration|am nhac|giai dieu"),
        ("audit", 6, "audio audit|silent action|kiem tra am thanh|audit am thanh"),
    ),
    "ags-world": (
        ("camera-system", 6, "camera system|look ahead|ground latch|dead zone|deadzone|dual framing|camera follow|camera game|goc nhin|may quay"),
        ("camera-system", 4, "camera"),
        ("cutscene-director", 6, "cutscene director|boss intro|j cut|l cut|eye trace|match cut|cat canh|dao dien canh|phan canh|canh quay"),
        ("cutscene-director", 4, "cutscene|cutscenes|cinematic|cinematics|shotlist|letterbox|dien anh"),
        ("level-blockout", 6, "level blockout|level design|depth stack|depth layer|procedural room|spelunky|map layout|thiet ke man|thiet ke man choi|parallax nhieu lop"),
        ("level-blockout", 3, "level|levels|blockout|greybox|graybox|parallax|sightline|sightlines|landmark|weenie|man choi|ban do|chieu sau|lop nen"),
        ("ftue-pacing", 6, "ftue|kishotenketsu|mario 1 1|huong dan tan thu|nhip do man choi|onboarding"),
        ("ftue-pacing", 3, "tutorial|pacing"),
        ("narrative-voice", 6, "narrative voice|character voice|reactive barks|dialogue priority|cot truyen|hoi thoai|loi thoai|thoai nhan vat"),
        ("narrative-voice", 4, "narrative|dialogue|dialog|bark|barks|lore|scriptwriting|kich ban|truyen thuyet"),
    ),
    "ags-ideate": (
        ("brainstorm", 5, "brainstorm|game concept|game idea|game pillars|design by subtraction|y tuong game|len y tuong|concept game|y tuong"),
        ("brainstorm", 3, "pitch|pillars"),
        ("prototype", 5, "prototype|throwaway|spike|nguyen mau|thu nghiem co che"),
        ("vertical-slice", 6, "vertical slice|slice gate|ban cat doc|ban choi thu"),
    ),
    "ags-gdd": (
        ("map-systems", 6, "systems index|map systems|danh sach he thong"),
        ("design-system", 5, "game design doc|game design document|boss design|combat design|progression system|skill tree|crafting system|thiet ke boss|thiet ke he thong|he thong chien dau|tai lieu thiet ke"),
        ("design-system", 4, "gdd|co che game"),
        ("quick-design", 6, "quick design|tweak mechanic|chinh sua co che"),
    ),
    "ags-simulate": (
        ("economy", 5, "economy|inflation|faucet|sink|kinh te game|lam phat|can bang kinh te"),
        ("combat-ttk", 6, "combat ttk|time to kill|can bang sat thuong|can bang combat|combat balance"),
        ("combat-ttk", 4, "ttk|dps|ehp"),
        ("odds", 5, "gacha|drop rate|pity|loot table|hypergeometric|ty le roi|quay tuong|xac suat roi"),
        ("idle-curve", 6, "idle curve|exponential growth|incremental curve"),
        ("graph-solver", 6, "graph solver|softlock graph|progression lock"),
        ("throughput", 5, "throughput|factory ratio|production chain"),
        (None, 4, "simulate|simulation|monte carlo|mo phong|can bang so lieu"),
    ),
    "ags-design-review": ((None, 6, "design review|review gdd|cross gdd|gdd consistency|propagate gdd|danh gia thiet ke|review tai lieu thiet ke"),),
    "ags-architect": (
        (None, 5, "architecture|system architecture|data schema|state machine|netcode architecture|save schema|ecs architecture|thiet ke kien truc|cau truc code"),
        (None, 4, "adr|kien truc"),
    ),
    "ags-arch-review": ((None, 6, "arch review|architecture review|review adr|adr graph|cycle check|danh gia kien truc|review kien truc"),),
    "ags-plan": (
        (None, 5, "sprint plan|story breakdown|chia task|chia story|lap ke hoach"),
        (None, 3, "epic|epics|backlog|milestone|estimate|ke hoach|sprint"),
    ),
    "ags-dev": (
        (None, 5, "implement story|build feature|code feature|write script|implement mechanic|code gameplay|viet code|code tinh nang|trien khai story"),
        (None, 4, "patrol|pathfinding|enemy ai|behavior tree|tuan tra|gamepad|controller|tay cam|save data|save system|save load|du lieu luu|luu game"),
        (None, 3, "implement|lap trinh"),
    ),
    "ags-verify": ((None, 6, "verify story|code review|checkpoint 2|evidence audit|close story|review code|nghiem thu|xac minh"),),
    "ags-qa": (
        (None, 6, "unit test|unit tests|integration test|automated test|test suite|viet unit test|viet test"),
        (None, 5, "smoke check|smoke test|soak test|test harness|test setup|playtest report|kiem thu|test game|chay test|bao cao playtest"),
        (None, 4, "qa|playtest"),
    ),
    "ags-bugs": (
        (None, 6, "fix crash|sua crash|sua bug|null reference|unhandled exception|bi crash|bi treo|bi vang"),
        (None, 5, "bug report|fix bug|loi game|sua loi|bao loi|bi loi"),
        (None, 4, "bug|bugs|crash|crashes|crashing|defect|glitch|regression"),
    ),
    "ags-diagnose": (
        ("perf", 6, "fps drop|frame drop|gc spike|memory leak|draw call|draw calls|tut fps|giat lag|toi uu hieu nang"),
        ("perf", 4, "profile|profiling|stutter|optimize|optimization|performance|toi uu|hieu nang|bo nho"),
        ("security", 6, "anti cheat|save tamper|security audit|chong hack|chong gian lan|bao mat"),
        ("security", 4, "exploit"),
    ),
    "ags-team": ((None, 7, "ags team|multi discipline|cross discipline|team sprint|full squad|orchestrate team|phoi hop team|doi ngu|nhom da nganh|live ops|liveops|battle pass|season event|polish pass|full polish"),),
    "ags-gate": ((None, 6, "stage gate|milestone gate|phase gate|advance stage|chuyen giai doan|duyet moc|cong giai doan"),),
    "ags-localize": (
        (None, 6, "localize|localization|l10n|i18n|string table|viet hoa|ban dia hoa|da ngon ngu|dich thuat"),
        (None, 4, "translate|translation"),
    ),
    "ags-gtm": (
        (None, 6, "gtm|go to market|steam page|store page|press kit|age rating|pegi|esrb|quang ba|trang steam|marketing game"),
        (None, 4, "marketing|wishlist|compliance"),
    ),
    "ags-release": (
        (None, 6, "release checklist|launch checklist|day one patch|patch notes|store submission|phat hanh|ra mat game|ban va loi"),
        (None, 4, "release|launch|hotfix|changelog"),
    ),
    "ags-settings": (
        (None, 6, "configure project|project yaml|review mode|switch engine|cai dat du an|cau hinh du an"),
        (None, 4, "settings|rigor|cau hinh"),
    ),
    "ags-adopt": (
        (None, 6, "adopt|brownfield|existing project|audit repo|tich hop ags|chuyen doi du an cu"),
        (None, 4, "migrate"),
    ),
    "ags-new-game": ((None, 6, "new game|init game|bootstrap project|create project|tao game moi|khoi tao du an moi"),),
    "ags-start": (
        (None, 6, "what next|where am i|project status|resume session|tiep theo lam gi|tinh trang du an"),
        (None, 4, "onboard|bat dau"),
    ),
    "ags-skill-ops": ((None, 6, "skill ops|audit skill|lint skill|create skill|rubric skill|kiem tra skill"),),
}

_TEAM_DOMAIN_KEYWORDS: dict[str, str] = {
    "audio": "audio|sound|sfx|music|ost|bgm|soundscape|ambience|am thanh|nhac nen|hoa sac",
    "combat": "combat|parry|melee|boss|boss fight|boss fights|hitstop|attack|combo|chien dau|don danh|danh boss",
    "level": "level|levels|map|blockout|parallax|dungeon|biome|man choi|ban do",
    "live-ops": "live ops|liveops|season|battle pass|retention|event cadence|van hanh",
    "narrative": "narrative|dialogue|dialog|lore|bark|barks|cot truyen|hoi thoai|loi thoai",
    "polish": "polish|polish pass|juice|frame pacing|trau chuot|danh bong",
    "qa": "qa|playtest|smoke|soak|regression|kiem thu|test game",
    "release": "release|launch|hotfix|changelog|cert|phat hanh|ra mat game",
    "ui": "ui|ux|hud|menu|menus|giao dien|thanh mau",
}

_PATH_DOMAIN_ROUTE_BOOSTS: dict[str, tuple[tuple[str, str | None, int], ...]] = {
    "shader/VFX": (("ags-vfx", "vfx-particles", 4),),
    "lighting/postprocess": (("ags-vfx", "lookdev-lighting", 4),),
    "audio": (("ags-audio", "sound-bible", 4),),
    "UI/UX": (("ags-art-ux", "ux-design", 4),),
    "cutscenes/cinematics": (("ags-world", "cutscene-director", 4),),
    "animation": (("ags-art-ux", "asset-produce", 4), ("ags-vfx", "juice-matrix", 2)),
    "art/assets": (("ags-art-ux", "asset-produce", 4),),
    "levels/scenes": (("ags-world", "level-blockout", 3),),
    "narrative": (("ags-world", "narrative-voice", 4),),
    "localization": (("ags-localize", None, 5),),
    "tests/perf": (("ags-qa", None, 3), ("ags-diagnose", "perf", 2)),
    "networking": (("ags-architect", None, 3), ("ags-diagnose", "security", 2)),
    "save/security": (("ags-diagnose", "security", 3), ("ags-architect", None, 2)),
    "economy/data": (("ags-simulate", "economy", 3), ("ags-gdd", "design-system", 2)),
    "combat/gameplay": (("ags-dev", None, 2), ("ags-team", None, 2), ("ags-vfx", "juice-matrix", 1)),
    "AI": (("ags-dev", None, 3), ("ags-gdd", "design-system", 2)),
    "engine core": (("ags-architect", None, 3), ("ags-diagnose", "perf", 2)),
}

_STAGE_AFFINITY: dict[str, tuple[str, ...]] = {
    "concept": ("ags-ideate",),
    "systems design": ("ags-gdd", "ags-simulate"),
    "technical setup": ("ags-architect",),
    "pre-production": ("ags-art-ux", "ags-world", "ags-audio"),
    "production": ("ags-dev",),
    "polish": ("ags-vfx", "ags-audio", "ags-team"),
    "release": ("ags-release", "ags-gtm"),
}

_SKILL_DEFAULT_DOMAIN: dict[str, str] = {
    "ags-audio": "audio",
    "ags-qa": "qa",
    "ags-release": "release",
}

_BUG_INTENT_RE = re.compile(
    r"\b(?:fix(?:ing)?|debug(?:ging)?|resolve|repro(?:duce)?|sua|khac phuc)\s+(?:a\s+|the\s+|this\s+)?"
    r"(?:bug|bugs|crash|crashes|crashing|glitch|defect|error|exception|freeze|softlock|regression|loi)\b"
    r"|\b(?:crash(?:es|ing|ed)?|bi crash|bi vang|bi treo|null reference|nullpointer|segfault|unhandled exception)\b"
)
_FIX_BUG_RE = re.compile(r"\b(?:fix(?:ing)?|debug(?:ging)?|sua)\b.*\b(?:crash(?:es|ing)?|bug|bugs|loi)\b")
_QA_INTENT_RE = re.compile(
    r"\b(?:unit tests?|integration tests?|automated tests?|smoke tests?|soak tests?|test suite|test cases?|test coverage|playtest(?:ing)?|kiem thu)\b"
    r"|\b(?:write|add|run|create|viet|chay)\s+(?:\w+\s+){0,2}tests?\b"
    r"|\btest\s+(?:the\s+|this\s+)?(?:menu|ui|hud|gamepad|controller|gameplay|combat|audio|save|level|boss|build|game|flow|input|navigation)\b"
)
_NEW_GAME_RE = re.compile(
    r"\b(?:tao|khoi tao|lam)\s+(?:mot\s+)?(?:du an\s+)?game\b(?:\s+\w+){0,5}\s+moi\b"
    r"|\b(?:create|start|init|bootstrap|make)\s+(?:a\s+)?new\b(?:\s+\w+){0,4}\s+game\b"
)
_DESIGN_VERB_RE = re.compile(r"\b(?:design|spec|draft|document|thiet ke|len thiet ke)\b")
_BUILD_VERB_RE = re.compile(r"\b(?:build|implement|code|create|make|add|write|script|wire|program|xay dung|lap trinh|viet|tao|lam|them)\b")


def _fold_text(text: str) -> str:
    """Fold Unicode (including Vietnamese diacritics and đ/Đ) into lowercase ASCII words."""
    replaced = str(text or "").replace("đ", "d").replace("Đ", "d").lower()
    decomposed = unicodedata.normalize("NFD", replaced)
    ascii_only = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", ascii_only).strip()


def _path_domains_for_paths(paths: list[str], root: Path | None = None) -> list[tuple[str, str, tuple[str, ...]]]:
    """Return [(rel_low, domain_label, lenses)] for all matching paths without requiring mounted roles."""
    matched: list[tuple[str, str, tuple[str, ...]]] = []
    for raw in paths:
        rel = _normalize_rel_path(raw, root=root)
        if not rel:
            continue
        for dom, spec in DOMAIN_PATH_LENSES.items():
            if any(_match_path_pattern(rel, pat) for pat in spec["patterns"]):
                matched.append((rel, dom, tuple(spec["lenses"])))
                break
    return matched


def _read_active_hints(root: Path) -> str:
    active = root / "production" / "session-state" / "active.md"
    if not active.is_file():
        return ""
    try:
        lines = active.read_text(encoding="utf-8-sig", errors="replace").splitlines()[:60]
    except OSError:
        return ""
    return _fold_text(" ".join(lines))


def route_request(
    request: str,
    paths: list[str] | None = None,
    root: Path | None = None,
    include_brief: bool = False,
) -> dict[str, Any]:
    """Deterministically route an English or Vietnamese game-dev prompt to skill, mode, domain, roles, and briefs."""
    from ags.config import find_project_root, resolve_config

    raw_req = str(request or "").strip()
    folded = _fold_text(raw_req)
    padded = f" {folded} " if folded else " "
    path_list = [p for p in (paths or []) if isinstance(p, str) and p.strip()]
    words = folded.split()

    def _empty_result() -> dict[str, Any]:
        out: dict[str, Any] = {
            "matched": False,
            "request": raw_req,
            "skill": None,
            "mode": None,
            "domain": None,
            "confidence": "low",
            "score": 0.0,
            "alternatives": [],
            "matched_signals": [],
            "roles": None,
            "lenses": [],
            "engine_role": [],
            "subagent_plan": [],
            "next_command": None,
        }
        if include_brief:
            out["brief"] = None
            out["subagent_briefs"] = []
        return out

    if not path_list and (not folded or folded in _GREETINGS):
        return _empty_result()

    scores: dict[str, float] = {sk: 0.0 for sk in SKILL_ROLES}
    mode_scores: dict[str, dict[str, float]] = {sk: {} for sk in SKILL_ROLES}
    signals_by_skill: dict[str, list[str]] = {sk: [] for sk in SKILL_ROLES}
    explicit_skill: str | None = None

    # 1) Explicit skill mentions (e.g., `/ags-vfx`, `ags-audio`, `ags-team combat`)
    for sk in SKILL_ROLES:
        sk_folded = sk.replace("-", " ")
        if f" {sk_folded} " in padded:
            scores[sk] += 12.0
            signals_by_skill[sk].append(f"explicit:{sk}")
            explicit_skill = sk

    # 2) Bilingual keyword & phrase scoring across all 26 skills + sub-modes
    for sk, rules in _SKILL_ROUTE_RULES.items():
        for mode_name, weight, phrases_s in rules:
            for phrase in phrases_s.split("|"):
                if f" {phrase} " in padded:
                    scores[sk] += float(weight)
                    signals_by_skill[sk].append(f"kw:{phrase}")
                    if mode_name:
                        mode_scores[sk][mode_name] = mode_scores[sk].get(mode_name, 0.0) + float(weight)

    # 3) Score all 9 ags-team domains
    domain_scores: dict[str, float] = {dom: 0.0 for dom in TEAM_DOMAIN_ROLES}
    domain_signals: dict[str, list[str]] = {dom: [] for dom in TEAM_DOMAIN_ROLES}
    for dom, phrases_s in _TEAM_DOMAIN_KEYWORDS.items():
        for phrase in phrases_s.split("|"):
            if f" {phrase} " in padded:
                domain_scores[dom] += 2.0
                domain_signals[dom].append(f"domain:{dom}:{phrase}")
        if f" team {dom.replace('-', ' ')} " in padded or f" ags team {dom.replace('-', ' ')} " in padded:
            domain_scores[dom] += 8.0
            scores["ags-team"] += 8.0
            signals_by_skill["ags-team"].append(f"team:{dom}")

    # 4) Path-based contextual signals
    resolved_root = find_project_root(root) if root is not None else find_project_root(None)
    path_root = resolved_root if (resolved_root / "project.yaml").is_file() else (Path(root) if root is not None else None)
    path_matches = _path_domains_for_paths(path_list, root=path_root)
    path_lenses: list[str] = []
    for rel_low, dom_label, dom_lenses in path_matches:
        path_lenses.extend(dom_lenses)
        for sk, pmode, boost in _PATH_DOMAIN_ROUTE_BOOSTS.get(dom_label, ()):
            eff_mode = pmode
            if dom_label == "shader/VFX" and rel_low.endswith((".hlsl", ".gdshader", ".shader", ".wgsl", ".glsl", ".usf", ".ush")):
                eff_mode = "shader-recipe"
            elif dom_label == "audio" and rel_low.endswith((".wav", ".ogg", ".mp3")):
                eff_mode = "produce-sfx"
            elif dom_label == "art/assets" and rel_low.startswith("design/art/"):
                eff_mode = "style-lock" if rel_low.endswith(".yaml") else "art-bible"
            scores[sk] += float(boost)
            signals_by_skill[sk].append(f"path:{dom_label}")
            if eff_mode:
                mode_scores[sk][eff_mode] = mode_scores[sk].get(eff_mode, 0.0) + float(boost)

    # 4b) Bilingual compound patterns, strong bug/QA intent priority, and domain-score fallback
    if explicit_skill is None:
        if _NEW_GAME_RE.search(folded) and scores["ags-new-game"] < 6.0:
            scores["ags-new-game"] = 6.0
            signals_by_skill["ags-new-game"].append("kw:new-game")
        has_qa = bool(_QA_INTENT_RE.search(folded)) and "empty room test" not in folded
        has_bug = bool(_BUG_INTENT_RE.search(folded))
        if has_qa and not _FIX_BUG_RE.search(folded):
            scores["ags-qa"] = max(scores["ags-qa"] + 4.0, max(scores.values(), default=0.0) + 2.0, 6.0)
            signals_by_skill["ags-qa"].append("intent:qa")
        elif has_bug:
            scores["ags-bugs"] = max(scores["ags-bugs"] + 4.0, max(scores.values(), default=0.0) + 2.0, 6.0)
            signals_by_skill["ags-bugs"].append("intent:bug")

    if not any(v > 0 for v in scores.values()):
        ranked_dom_fb = sorted(((d, s) for d, s in domain_scores.items() if s > 0), key=lambda item: (-item[1], item[0]))
        if ranked_dom_fb:
            top_dom, top_dom_sc = ranked_dom_fb[0]
            if _DESIGN_VERB_RE.search(folded):
                scores["ags-gdd"] = max(4.0, top_dom_sc + 2.0)
                mode_scores["ags-gdd"]["design-system"] = scores["ags-gdd"]
                signals_by_skill["ags-gdd"].append(f"domain:{top_dom}")
            elif _BUILD_VERB_RE.search(folded):
                scores["ags-dev"] = max(4.0, top_dom_sc + 2.0)
                signals_by_skill["ags-dev"].append(f"domain:{top_dom}")
            else:
                fb_sk = {"qa": "ags-qa", "release": "ags-release", "audio": "ags-audio"}.get(top_dom, "ags-team")
                scores[fb_sk] = max(3.0, top_dom_sc) if len(words) >= 3 else top_dom_sc
                signals_by_skill[fb_sk].append(f"domain:{top_dom}")

    # 5) Project & active.md contextual signals (tie-breakers only; never force a match alone)
    has_direct_signal = any(v > 0 for v in scores.values())
    if not has_direct_signal:
        return _empty_result()

    context_signals: list[str] = []
    cfg = resolve_config(resolved_root) if (resolved_root / "project.yaml").is_file() else None
    eng_name = cfg["engine"].get("name") if cfg else None
    genres = list(cfg.get("genres") or []) if cfg else []
    stage = (cfg["values"].get("project.stage") or "") if cfg else ""
    dim = ((cfg.get("creative") or {}).get("dimension") or "") if cfg else ""

    if cfg:
        if eng_name:
            context_signals.append(f"engine:{eng_name.lower()}")
        if dim:
            context_signals.append(f"dimension:{dim}")
        if stage:
            st_low = stage.strip().lower()
            for sk in _STAGE_AFFINITY.get(st_low, ()):
                if scores[sk] > 0:
                    scores[sk] += 0.5
                    context_signals.append(f"stage:{stage}")
        if "rhythm" in genres and scores["ags-audio"] > 0:
            mode_scores["ags-audio"]["adaptive-dsp"] = mode_scores["ags-audio"].get("adaptive-dsp", 0.0) + 1.5
            context_signals.append("genre:rhythm")
        if "mobile-idle-gacha" in genres and scores["ags-simulate"] > 0:
            scores["ags-simulate"] += 0.5
            context_signals.append("genre:mobile-idle-gacha")

    active_folded = _read_active_hints(resolved_root)
    if active_folded:
        act_pad = f" {active_folded} "
        for sk in SKILL_ROLES:
            if scores[sk] > 0 and f" {sk.replace('-', ' ')} " in act_pad:
                scores[sk] += 0.5
                context_signals.append(f"active.md:{sk}")
        for dom in TEAM_DOMAIN_ROLES:
            if domain_scores[dom] > 0 and f" {dom.replace('-', ' ')} " in act_pad:
                domain_scores[dom] += 0.5
                context_signals.append(f"active.md:{dom}")

    # Rank skills deterministically
    ranked = sorted(
        ((sk, sc) for sk, sc in scores.items() if sc > 0),
        key=lambda item: (-item[1], item[0]),
    )
    if not ranked:
        return _empty_result()

    best_skill, best_score = ranked[0]
    second_score = ranked[1][1] if len(ranked) > 1 else 0.0

    # Short non-task noise (<=2 words with weak single hit < 3 and no paths) stays low/unmatched
    if not path_list and len(words) <= 2 and best_score < 3.0 and explicit_skill is None:
        return _empty_result()

    best_mode: str | None = None
    if mode_scores[best_skill]:
        best_mode = sorted(mode_scores[best_skill].items(), key=lambda item: (-item[1], item[0]))[0][0]

    best_domain: str | None = None
    ranked_domains = sorted(((d, s) for d, s in domain_scores.items() if s > 0), key=lambda item: (-item[1], item[0]))
    if best_skill == "ags-team":
        if ranked_domains:
            best_domain = ranked_domains[0][0]
        elif "polish" in padded:
            best_domain = "polish"
        elif "live ops" in padded or "liveops" in padded:
            best_domain = "live-ops"
    else:
        if best_mode in ("ux-design", "ux-review"):
            best_domain = "ui"
        elif best_mode in ("level-blockout", "ftue-pacing"):
            best_domain = "level"
        elif best_mode == "narrative-voice":
            best_domain = "narrative"
        elif best_skill in _SKILL_DEFAULT_DOMAIN:
            best_domain = _SKILL_DEFAULT_DOMAIN[best_skill]
        elif ranked_domains:
            best_domain = ranked_domains[0][0]

    if explicit_skill or best_score >= 6.0 or (best_score >= 4.0 and best_score - second_score >= 2.0):
        confidence = "high"
    elif best_score >= 3.0:
        confidence = "medium"
    else:
        confidence = "low"

    resolve_target = best_domain if best_skill == "ags-team" else (best_mode or (best_domain if best_skill in ("ags-dev", "ags-gdd") else None))
    vals = cfg["values"] if cfg else {}
    creative_cfg = (cfg.get("creative") or {}) if cfg else {}
    roles_info = resolve_skill_roles(
        resolved_root,
        best_skill,
        target=resolve_target,
        engine=eng_name,
        review_mode=vals.get("review_mode"),
        workflow=(cfg.get("effective_workflow") if cfg else None) or "standard",
        team_size=vals.get("team.size") or "individual",
        language=(cfg["engine"].get("language") if cfg else None),
        qa_level=vals.get("qa.level"),
        strict_visual_gate=bool(creative_cfg.get("strict_visual_gate_effective", True)),
        specialists=(cfg.get("specialists") if cfg else None),
    )

    mounted_lenses = [r["name"] for r in roles_info["lenses"]]
    planned_lenses = mounted_lenses or [
        n for n in roles_info["roster"]["requested"] if n not in CORE_ROLES and n not in _ALL_ENGINE_ROLES
    ]
    all_lenses = _dedupe([*planned_lenses, *path_lenses])
    engine_roles = [r["name"] for r in roles_info["engine"]] or [
        n for n in roles_info["roster"]["requested"] if n in _ALL_ENGINE_ROLES
    ]

    subagent_plan: list[dict[str, Any]] = []
    seen_plan: set[str] = set()
    for kind, key in (("primary", "primary"), ("review", "active_review"), ("engine", "engine")):
        for entry in roles_info.get(key) or []:
            if entry["name"] not in seen_plan:
                seen_plan.add(entry["name"])
                subagent_plan.append(
                    {
                        "role": entry["name"],
                        "kind": kind,
                        "sandbox_mode": entry["sandbox_mode"],
                        "path": entry["path"],
                        "lenses": all_lenses if kind == "primary" else [],
                    }
                )
    if not subagent_plan:
        for name in roles_info["roster"]["requested"]:
            if name in CORE_ROLES or name in _ALL_ENGINE_ROLES:
                if name not in seen_plan:
                    seen_plan.add(name)
                    kind = "engine" if name in _ALL_ENGINE_ROLES else "primary"
                    subagent_plan.append(
                        {
                            "role": name,
                            "kind": kind,
                            "sandbox_mode": "read-only" if name in READ_ONLY_CORE_ROLES else "workspace-write",
                            "path": f".ags/roles/{name}.md",
                            "lenses": all_lenses if kind == "primary" else [],
                        }
                    )

    alternatives: list[dict[str, Any]] = []
    for alt_sk, alt_sc in ranked[1:4]:
        alt_mode = sorted(mode_scores[alt_sk].items(), key=lambda item: (-item[1], item[0]))[0][0] if mode_scores[alt_sk] else None
        alternatives.append({"skill": alt_sk, "mode": alt_mode, "score": round(alt_sc, 2)})

    matched_signals = _dedupe([*signals_by_skill[best_skill], *(domain_signals.get(best_domain or "", [])[:2]), *context_signals])
    cmd_arg = f" {resolve_target}" if resolve_target else ""
    next_command = f"python .ags/cli.py preflight {best_skill}{cmd_arg}"

    result: dict[str, Any] = {
        "matched": True,
        "request": raw_req,
        "skill": best_skill,
        "mode": best_mode,
        "domain": best_domain,
        "confidence": confidence,
        "score": round(best_score, 2),
        "alternatives": alternatives,
        "matched_signals": matched_signals,
        "roles": roles_info,
        "lenses": all_lenses,
        "engine_role": engine_roles,
        "subagent_plan": subagent_plan,
        "next_command": next_command,
    }
    if include_brief:
        shared_cfg = cfg if cfg is not None else resolve_config(resolved_root)
        compiled = compile_role_brief(
            resolved_root,
            best_skill,
            lenses=all_lenses,
            target=resolve_target,
            mode=best_mode,
            _cfg=shared_cfg,
            _roles_info=roles_info,
        )
        result["brief"] = compiled["brief"]
        result["subagent_briefs"] = _compile_subagent_briefs(
            resolved_root,
            best_skill,
            roles_info,
            compiled,
            target=resolve_target,
            mode=best_mode,
        )
    return result
