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


def _normalize_rel_path(raw: str) -> str | None:
    """Normalize an in-repo relative path; accept Godot res://, reject hidden/parent-escape/external paths."""
    p = str(raw or "").strip().replace("\\", "/")
    if p.lower().startswith("res://"):
        p = p[6:]
    while p.startswith("./"):
        p = p[2:]
    if not p or p.startswith("/") or (len(p) >= 2 and p[1] == ":"):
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
    risk = fields.get("risk level") or "check VERSION.md"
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
    if skill == "ags-audio" or domain == "audio" or m in ("sound-bible", "produce-sfx", "middleware", "adaptive-dsp") or lset & {"audio-director", "sound-designer", "audio-tech-designer"}:
        return "audio_music"
    if m in ("ux-design", "ux-review") or domain == "ui" or lset & {"ui-programmer", "ux-designer"}:
        return "ui_ux"
    if m in ("lookdev-lighting", "shader-recipe") or (skill == "ags-vfx" and "shader" in t) or ("lighting-artist" in lset and "vfx-specialist" not in lset and skill != "ags-world"):
        return "lighting_shader"
    if skill == "ags-vfx" or m in ("vfx-particles", "juice-matrix") or lset & {"vfx-specialist", "combat-feel-designer"}:
        return "vfx_juice"
    if m in ("camera-system", "cutscene-director") or lset & {"camera-designer", "cinematic-director"}:
        return "camera_cutscene"
    if m in ("narrative-voice",) or domain == "narrative" or lset & {"narrative-director", "writer"}:
        return "narrative"
    if skill == "ags-world" or m in ("level-blockout", "ftue-pacing") or domain == "level" or "level-designer" in lset or "parallax" in t:
        return "parallax_level"
    if skill == "ags-art-ux" or m in ("art-bible", "style-lock", "asset-spec", "asset-produce", "asset-audit") or lset & {"art-director", "asset-pipeline-artist", "tech-animator"}:
        return "art_asset"
    if domain == "combat" or (skill in ("ags-gdd", "ags-dev", "ags-ideate") and any(k in t for k in ("boss", "combat", "parry", "melee", "fight"))):
        return "combat_design"
    return "engineering"


def compile_role_brief(
    root: Path,
    skill: str,
    role: str | None = None,
    lenses: list[str] | None = None,
    target: str | None = None,
    mode: str | None = None,
) -> dict[str, Any]:
    """Compile a compact (~15-24 line) ready-to-paste role brief with Creative DNA and Craft Checklist."""
    from ags.config import find_project_root, resolve_config

    root_path = find_project_root(root)
    norm_skill = normalize_skill_name(skill)
    eff_target = target if target else mode
    cfg = resolve_config(root_path)
    vals = cfg["values"]
    eng_name = cfg["engine"].get("name")
    creative_cfg = cfg.get("creative") or {}

    roles_info = resolve_skill_roles(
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
    role_meta = _load_role_metadata(root_path, active_role)
    sandbox_mode = role_meta["sandbox_mode"] if role_meta else ("read-only" if active_role in ("visual-critic", "code-reviewer", "scout") else "workspace-write")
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

    critics = [r["name"] for r in roles_info["active_review"]] or [r["name"] for r in roles_info["review"]] or list(spec.get("review", ()))
    critics = _dedupe([c for c in critics if c != active_role])
    if not critics:
        critics = ["visual-critic" if norm_skill in ("ags-art-ux", "ags-vfx", "ags-world") else "code-reviewer"]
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
    *,
    lenses: list[str] | None = None,
    target: str | None = None,
    mode: str | None = None,
) -> list[dict[str, Any]]:
    """Compile concise briefs for planned primary, active review, and engine subagents."""
    planned: list[tuple[str, str]] = []
    seen: set[str] = set()
    for kind, key in (("primary", "primary"), ("review", "active_review"), ("engine", "engine")):
        for entry in roles_info.get(key) or []:
            name = entry["name"]
            if name not in seen:
                seen.add(name)
                planned.append((kind, name))
    if not planned:
        for name in (roles_info.get("roster") or {}).get("requested") or []:
            if name in CORE_ROLES or name in _ALL_ENGINE_ROLES:
                if name not in seen:
                    seen.add(name)
                    planned.append(("engine" if name in _ALL_ENGINE_ROLES else "primary", name))
    out: list[dict[str, Any]] = []
    for kind, rname in planned[:5]:
        compiled = compile_role_brief(root, skill, role=rname, lenses=lenses, target=target, mode=mode)
        out.append(
            {
                "role": rname,
                "kind": kind,
                "sandbox_mode": compiled["sandbox_mode"],
                "role_path": compiled["role_path"],
                "brief": compiled["brief"],
            }
        )
    return out


def attach_preflight_briefs(payload: dict[str, Any], root: Path | None = None) -> dict[str, Any]:
    """Attach compiled `brief` and `subagent_briefs` onto a preflight payload dict."""
    resolved_root = Path(root) if root is not None else Path(payload.get("project_root") or ".")
    skill = str(payload.get("skill") or "ags-start")
    target = payload.get("system") or payload.get("target")
    roles_info = payload.get("roles") or {}
    sub = re.split(r"[\s:/]+", str(target or "").strip().lower(), maxsplit=1)[0].replace("_", "-") if target else None
    mode = sub if sub and sub != roles_info.get("domain") else None
    compiled = compile_role_brief(resolved_root, skill, target=str(target) if target else None, mode=mode)
    return {
        **payload,
        "brief": compiled["brief"],
        "brief_data": compiled,
        "subagent_briefs": _compile_subagent_briefs(resolved_root, skill, roles_info, target=str(target) if target else None, mode=mode),
    }
