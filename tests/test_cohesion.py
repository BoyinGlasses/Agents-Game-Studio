"""Repository-wide cohesion, structural compliance, budget, and parity tests for AGS v4."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ags import PACKAGE_NAME
from ags.build import run_build
from ags.config import GENRE_CHOICES, load_yaml, parse_frontmatter as _shared_parse_frontmatter
from ags.sim import SIM_ENGINES


ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "core"
SKILLS_DIR = CORE / "skills"
AGENTS_DIR = CORE / "agents"
GATES_DIR = CORE / "gates"
RULES_DIR = CORE / "rules"
GENRES_DIR = CORE / "genres"
TEMPLATES_DIR = CORE / "templates"
ENGINE_REF_DIR = CORE / "engine-reference"

EXPECTED_SKILLS = (
    "ags-new-game",
    "ags-start",
    "ags-settings",
    "ags-adopt",
    "ags-ideate",
    "ags-gdd",
    "ags-art-ux",
    "ags-audio",
    "ags-vfx",
    "ags-world",
    "ags-simulate",
    "ags-design-review",
    "ags-architect",
    "ags-arch-review",
    "ags-plan",
    "ags-dev",
    "ags-verify",
    "ags-qa",
    "ags-bugs",
    "ags-diagnose",
    "ags-team",
    "ags-gate",
    "ags-localize",
    "ags-gtm",
    "ags-release",
    "ags-skill-ops",
)

EXPECTED_CONTRACTS = (
    "ags-architect",
    "ags-art-ux",
    "ags-audio",
    "ags-dev",
    "ags-gate",
    "ags-gtm",
    "ags-plan",
    "ags-release",
    "ags-simulate",
    "ags-team",
    "ags-verify",
    "ags-vfx",
    "ags-world",
)

TIER1_ENGINE_PACKS = ("godot", "unity", "unreal")
TIER2_ENGINE_PACKS = ("web", "bevy", "love2d-defold", "gamemaker", "custom", "ugc")

LEGACY_75_SKILLS = (
    "ccgs-adopt", "ccgs-architecture-decision", "ccgs-architecture-review",
    "ccgs-art-bible", "ccgs-asset-audit", "ccgs-asset-spec",
    "ccgs-balance-check", "ccgs-brainstorm", "ccgs-bug-report",
    "ccgs-bug-triage", "ccgs-changelog", "ccgs-code-review",
    "ccgs-consistency-check", "ccgs-content-audit", "ccgs-create-architecture",
    "ccgs-create-control-manifest", "ccgs-create-epics", "ccgs-create-stories",
    "ccgs-day-one-patch", "ccgs-design-review", "ccgs-design-system",
    "ccgs-dev-story", "ccgs-estimate", "ccgs-gate-check", "ccgs-help",
    "ccgs-hotfix", "ccgs-launch-checklist", "ccgs-localize",
    "ccgs-map-systems", "ccgs-milestone-review", "ccgs-new-game",
    "ccgs-onboard", "ccgs-patch-notes", "ccgs-perf-profile",
    "ccgs-playtest-report", "ccgs-project-stage-detect",
    "ccgs-propagate-design-change", "ccgs-prototype", "ccgs-qa-plan",
    "ccgs-quick-design", "ccgs-regression-suite", "ccgs-release-checklist",
    "ccgs-retrospective", "ccgs-reverse-document", "ccgs-review-all-gdds",
    "ccgs-scope-check", "ccgs-security-audit", "ccgs-settings",
    "ccgs-setup-engine", "ccgs-skill-improve", "ccgs-skill-test",
    "ccgs-smoke-check", "ccgs-soak-test", "ccgs-sprint-plan",
    "ccgs-sprint-status", "ccgs-start", "ccgs-story-done",
    "ccgs-story-readiness", "ccgs-team-audio", "ccgs-team-combat",
    "ccgs-team-level", "ccgs-team-live-ops", "ccgs-team-narrative",
    "ccgs-team-polish", "ccgs-team-qa", "ccgs-team-release",
    "ccgs-team-ui", "ccgs-tech-debt", "ccgs-test-evidence-review",
    "ccgs-test-flakiness", "ccgs-test-helpers", "ccgs-test-setup",
    "ccgs-ux-design", "ccgs-ux-review", "ccgs-vertical-slice",
)

LEGACY_49_AGENTS = (
    "accessibility-specialist", "ai-programmer", "analytics-engineer",
    "art-director", "audio-director", "community-manager", "creative-director",
    "devops-engineer", "economy-designer", "engine-programmer", "game-designer",
    "gameplay-programmer", "godot-csharp-specialist",
    "godot-gdextension-specialist", "godot-gdscript-specialist",
    "godot-shader-specialist", "godot-specialist", "lead-programmer",
    "level-designer", "live-ops-designer", "localization-lead",
    "narrative-director", "network-programmer", "performance-analyst",
    "producer", "prototyper", "qa-lead", "qa-tester", "release-manager",
    "security-engineer", "sound-designer", "systems-designer",
    "technical-artist", "technical-director", "tools-programmer",
    "ue-blueprint-specialist", "ue-gas-specialist", "ue-replication-specialist",
    "ue-umg-specialist", "ui-programmer", "unity-addressables-specialist",
    "unity-dots-specialist", "unity-shader-specialist", "unity-specialist",
    "unity-ui-specialist", "unreal-specialist", "ux-designer",
    "world-builder", "writer",
)

EXPECTED_CORE_ROLES = (
    "scout",
    "creative-director",
    "technical-director",
    "qa-lead",
    "code-reviewer",
    "visual-critic",
    "producer",
    "game-designer",
    "art-ux-director",
    "prototyper",
    "gameplay-coder",
    "tech-artist",
    "test-engineer",
)

REQUIRED_SKILL_SECTIONS = (
    "## Contract",
    "## Preflight",
    "## Phases",
    "## Gate & Verdict",
)

FORBIDDEN_SKILL_PATTERNS = (
    ("May I write", re.compile(r"may i write", re.IGNORECASE)),
    ("Glob", re.compile(r"\bGlob\b")),
    ("Grep", re.compile(r"\bGrep\b")),
    ("AskUserQuestion", re.compile(r"\bAskUserQuestion\b")),
    ("subagent_type", re.compile(r"\bsubagent_type\b")),
    ("CLAUDE.md", re.compile(r"CLAUDE\.md")),
    ("yaml-helper.sh", re.compile(r"yaml-helper\.sh")),
    (".claude/", re.compile(r"\.claude/")),
    ("$ccgs-", re.compile(r"\$ccgs-")),
)

STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "by", "do", "for", "from",
    "if", "in", "into", "is", "it", "not", "of", "on", "or", "the", "to",
    "use", "when", "with", "you", "your",
})


def _parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Validate opening/closing YAML frontmatter fences and parse via shared ags.config parser."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("Missing opening '---' frontmatter fence")
    if not any(ln.strip() == "---" for ln in lines[1:]):
        raise ValueError("Missing closing '---' frontmatter fence")
    meta, body = _shared_parse_frontmatter(text)
    return {str(k): ("" if v is None else str(v)) for k, v in meta.items()}, body


def _all_role_stems() -> set[str]:
    """Return every role stem across core, all 9 engine packs, and lenses."""
    return {p.stem for p in AGENTS_DIR.rglob("*.md")}


def _extract_contract_field(text: str, label: str) -> str:
    """Extract the value of a `- Label: ...`, `**Label:** ...`, or `**Label**: ...` line."""
    m = re.search(
        rf"^(?:[-*]\s*)?(?:\*\*)?{re.escape(label)}(?::\*\*|\*\*:|:)\s*(.+)$",
        text,
        re.MULTILINE,
    )
    return m.group(1).strip() if m else ""


def _extract_skill_submodes(skill_text: str) -> set[str]:
    """Extract canonical sub-mode tokens declared in a skill's Preflight/Phase-1 routing."""
    m_pre = re.search(r"(?ms)^## Preflight\s*\n(.*?)(?=^## Phases\b)", skill_text)
    preflight_block = m_pre.group(1) if m_pre else ""
    m_ph = re.search(r"(?ms)^## Phases\s*\n(.*?)(?=^## Gate & Verdict\b|\Z)", skill_text)
    phases_block = m_ph.group(1) if m_ph else ""
    m_ph1 = re.split(r"(?m)^###\s+(?:Phase\s+[2-9]|[2-9]\.)\b", phases_block, maxsplit=1)
    phase1_block = m_ph1[0] if m_ph1 else phases_block

    modes: set[str] = set()
    # 1) Routing markdown tables in Preflight or Phase 1 (first column backticked tokens, excluding quoted phrases)
    for tbl_src in (preflight_block, phase1_block):
        for row in tbl_src.splitlines():
            if not row.lstrip().startswith("|") or re.match(r"^\|\s*[-:]+", row.lstrip()):
                continue
            col1 = row.strip().strip("|").split("|", 1)[0]
            for m in re.finditer(r'`([a-z][a-z0-9-]*)(?:[\s`\[|<]|$)', col1):
                tok = m.group(1)
                if not tok.startswith("ags-"):
                    modes.add(tok)
    if modes:
        return modes

    # 2) Preflight bullets / **Modes** / **Target phase** declarations
    for line in preflight_block.splitlines():
        if re.match(r"^\s{2,}-\s+`[a-z][a-z0-9-]*", line):
            bullet_body = re.sub(r"^\s*-\s+", "", line)
            head = re.split(r"\s+[—–-]\s+|:", bullet_body, maxsplit=1)[0]
            for tok in re.findall(r"`([a-z][a-z0-9-]*)(?:[\s`\[|]|$)", head):
                if not tok.startswith("ags-"):
                    modes.add(tok)
        elif re.match(r"^-\s+\*\*(?:Modes|Target phase)\*\*:", line):
            cleaned = re.sub(r"\([^)]*\)", "", line)
            for tok in re.findall(r"`([a-z][a-z0-9-]*)(?:\s+\[|`)", cleaned):
                if not tok.startswith("ags-"):
                    modes.add(tok)
    if modes:
        return modes

    # 3) Fallback to Phases sub-mode bullets / bold numbered headings (e.g. ags-bugs)
    for line in phases_block.splitlines():
        if re.match(r"^\s{2,}-\s+`[a-z][a-z0-9-]*", line):
            bullet_body = re.sub(r"^\s*-\s+", "", line)
            head = re.split(r"\s+[—–-]\s+|:", bullet_body, maxsplit=1)[0]
            for tok in re.findall(r"`([a-z][a-z0-9-]*)(?:[\s`\[|]|$)", head):
                if not tok.startswith("ags-"):
                    modes.add(tok)
        else:
            m_head = re.match(
                r"^\s*(?:\d+\.|-)\s+\*\*(?:`([a-z][a-z0-9-]*)(?:[\s`\[]|$)[^`]*`|[^*]*\(`([a-z][a-z0-9-]*)(?:[\s`\[]|$)[^`]*`\))\*\*",
                line,
            )
            if m_head:
                tok = m_head.group(1) or m_head.group(2)
                if tok and not tok.startswith("ags-"):
                    modes.add(tok)
    return modes


class TestCohesion(unittest.TestCase):
    """Verify AGS v4 skill compliance, budgets, cross-references, parity, and build sync."""

    def test_all_26_skills_and_13_contracts_comply(self) -> None:
        self.assertTrue(SKILLS_DIR.is_dir(), f"Missing {SKILLS_DIR}")
        actual = sorted(p.name for p in SKILLS_DIR.iterdir() if p.is_dir())
        self.assertEqual(actual, sorted(EXPECTED_SKILLS))

        actual_contracts = sorted(p.parent.name for p in SKILLS_DIR.glob("*/CONTRACT.md"))
        self.assertEqual(actual_contracts, sorted(EXPECTED_CONTRACTS))
        for cname in EXPECTED_CONTRACTS:
            cpath = SKILLS_DIR / cname / "CONTRACT.md"
            clines = cpath.read_text(encoding="utf-8").splitlines()
            self.assertLessEqual(len(clines), 80, f"{cname}/CONTRACT.md has {len(clines)} lines (>80)")

        trigger_clauses: dict[str, str] = {}
        trigger_tokens: dict[str, set[str]] = {}

        for skill_name in EXPECTED_SKILLS:
            skill_md = SKILLS_DIR / skill_name / "SKILL.md"
            with self.subTest(skill=skill_name):
                self.assertTrue(skill_md.is_file(), f"Missing {skill_md}")
                text = skill_md.read_text(encoding="utf-8")
                lines = text.splitlines()
                self.assertLessEqual(
                    len(lines),
                    220,
                    f"{skill_name}/SKILL.md has {len(lines)} lines (>220)",
                )

                fm, _ = _parse_frontmatter(text)
                self.assertEqual(set(fm.keys()), {"name", "description"})
                self.assertEqual(fm["name"], skill_name)
                desc = fm["description"]
                self.assertTrue(desc, f"{skill_name} description is empty")
                self.assertIn("Use when", desc)

                for heading in REQUIRED_SKILL_SECTIONS:
                    self.assertRegex(
                        text,
                        rf"(?m)^{re.escape(heading)}\s*$",
                        f"{skill_name} missing section {heading!r}",
                    )

                for label, pattern in FORBIDDEN_SKILL_PATTERNS:
                    m = pattern.search(text)
                    self.assertIsNone(
                        m,
                        f"{skill_name}/SKILL.md contains forbidden token {label!r}: {m.group(0) if m else ''}",
                    )

                trigger = re.split(r"\bDo\s+NOT\s+use\b", desc, maxsplit=1)[0].strip()
                norm_trigger = re.sub(r"\s+", " ", trigger.lower())
                self.assertNotIn(
                    norm_trigger,
                    trigger_clauses.values(),
                    f"Duplicate trigger clause in {skill_name}: {trigger}",
                )
                trigger_clauses[skill_name] = norm_trigger
                words = set(re.findall(r"[a-z0-9-]+", norm_trigger)) - STOPWORDS
                trigger_tokens[skill_name] = words

        names = list(EXPECTED_SKILLS)
        for i, a in enumerate(names):
            for b in names[i + 1 :]:
                ta, tb = trigger_tokens[a], trigger_tokens[b]
                if not ta or not tb:
                    continue
                jaccard = len(ta & tb) / len(ta | tb)
                self.assertLess(
                    jaccard,
                    0.75,
                    f"Trigger descriptions overlap excessively between {a} and {b} (Jaccard={jaccard:.2f})",
                )

    def test_skill_and_agents_references_resolve(self) -> None:
        role_stems = _all_role_stems()
        self.assertEqual(len(role_stems), 84)
        skill_set = set(EXPECTED_SKILLS)
        agents_md = RULES_DIR / "AGENTS.md"
        self.assertTrue(agents_md.is_file(), f"Missing {agents_md}")
        agents_text = agents_md.read_text(encoding="utf-8")
        self.assertLess(
            len(agents_text.splitlines()),
            110,
            f"core/rules/AGENTS.md has {len(agents_text.splitlines())} lines (expected <110)",
        )

        for skill_name in EXPECTED_SKILLS:
            self.assertIn(skill_name, agents_text, f"{skill_name} missing from AGENTS.md")

        for m in re.finditer(r"\bags-[a-z0-9-]+\b", agents_text):
            self.assertIn(m.group(0), skill_set, f"Unknown skill in AGENTS.md: {m.group(0)}")

        for row in agents_text.splitlines():
            if not row.strip().startswith("|") or "ags-" not in row:
                continue
            for token in re.findall(r"`([a-z][a-z0-9-]+)`", row):
                if token.startswith("ags-"):
                    self.assertIn(token, skill_set, f"Unknown skill {token} in AGENTS.md")
                elif token not in {"engine", "godot", "unity", "unreal"}:
                    self.assertIn(
                        token,
                        role_stems,
                        f"Unresolved role {token!r} in AGENTS.md row: {row}",
                    )

        for skill_name in EXPECTED_SKILLS:
            skill_dir = SKILLS_DIR / skill_name
            text = (skill_dir / "SKILL.md").read_text(encoding="utf-8")

            roles_val = _extract_contract_field(text, "Roles")
            next_val = _extract_contract_field(text, "Next Skill")

            with self.subTest(skill=skill_name, check="next_skill"):
                for ref in re.findall(r"\bags-[a-z0-9-]+\b", next_val):
                    self.assertIn(
                        ref,
                        skill_set,
                        f"{skill_name} Next Skill references unknown skill {ref!r}",
                    )

            with self.subTest(skill=skill_name, check="roles"):
                for ref in re.findall(r"`([a-z][a-z0-9-]+)`", roles_val):
                    if ref.startswith("ags-") or ref in {"none", "optional", "all"}:
                        continue
                    self.assertIn(
                        ref,
                        role_stems,
                        f"{skill_name} Contract Roles references unknown role {ref!r}",
                    )

            with self.subTest(skill=skill_name, check="paths"):
                for ref_path in re.findall(r"\breferences/[A-Za-z0-9_./-]+\.md\b", text):
                    self.assertTrue(
                        (skill_dir / ref_path).is_file(),
                        f"{skill_name} references missing file {ref_path}",
                    )
                for tpl in re.findall(r"\.ags/templates/([A-Za-z0-9_./-]+\.md)\b", text):
                    self.assertTrue(
                        (TEMPLATES_DIR / tpl).is_file(),
                        f"{skill_name} references missing template {tpl}",
                    )
                for gate in re.findall(r"\.ags/gates/([A-Za-z0-9_.-]+\.md)\b", text):
                    self.assertTrue(
                        (GATES_DIR / gate).is_file(),
                        f"{skill_name} references missing gate {gate}",
                    )
                for role in re.findall(r"\.ags/roles/([a-z0-9-]+)\.md\b", text):
                    self.assertIn(
                        role,
                        role_stems,
                        f"{skill_name} references missing role {role}.md",
                    )

    def test_v4_budgets_bidirectional_lenses_genres_gates_and_parity(self) -> None:
        # Runtime media module line-count caps
        media_lines = (ROOT / "ags" / "media.py").read_text(encoding="utf-8").splitlines()
        workshop_lines = (ROOT / "ags" / "media_workshop.py").read_text(encoding="utf-8").splitlines()
        self.assertLessEqual(len(media_lines), 650, f"ags/media.py has {len(media_lines)} lines (>650)")
        self.assertLessEqual(len(workshop_lines), 450, f"ags/media_workshop.py has {len(workshop_lines)} lines (>450)")

        ledger = ROOT / "docs" / "PARITY-LEDGER.md"
        self.assertTrue(ledger.is_file(), f"Missing {ledger}")
        ledger_text = ledger.read_text(encoding="utf-8")

        self.assertEqual(len(LEGACY_75_SKILLS), 75)
        for name in LEGACY_75_SKILLS:
            self.assertIn(name, ledger_text, f"Legacy skill {name} missing from PARITY-LEDGER.md")

        self.assertEqual(len(LEGACY_49_AGENTS), 49)
        for agent_name in LEGACY_49_AGENTS:
            self.assertIn(agent_name, ledger_text, f"Legacy agent {agent_name} missing from PARITY-LEDGER.md")

        # 12 Genre Cartridges with valid YAML frontmatter
        genre_files = sorted(GENRES_DIR.glob("*.md"))
        self.assertEqual([p.stem for p in genre_files], sorted(GENRE_CHOICES))
        for gpath in genre_files:
            gmeta, gbody = _shared_parse_frontmatter(gpath.read_text(encoding="utf-8"))
            self.assertEqual(gmeta.get("slug"), gpath.stem)
            self.assertIsInstance(gmeta.get("adr_invariants"), list)
            self.assertTrue(gmeta.get("adr_invariants"), f"{gpath.name} missing adr_invariants")
            self.assertIsInstance(gmeta.get("gdd_extensions"), dict)
            self.assertTrue(gmeta.get("gdd_extensions"), f"{gpath.name} missing gdd_extensions")
            self.assertIsInstance(gmeta.get("recommended_lenses"), list)
            for lref in gmeta.get("recommended_lenses") or []:
                self.assertTrue(
                    (AGENTS_DIR / "lenses" / f"{lref}.md").is_file(),
                    f"{gpath.name} recommended_lenses references unknown lens {lref}",
                )
            self.assertTrue(gbody.strip(), f"{gpath.name} has empty body")

        # Templates: 47 .md files and 0 orphaned templates
        templates = sorted(TEMPLATES_DIR.rglob("*.md"))
        self.assertEqual(len(templates), 47, f"Expected 47 templates, got {len(templates)}")
        skills_corpus = "\n".join(p.read_text(encoding="utf-8") for p in SKILLS_DIR.rglob("*.md"))
        for tpl in templates:
            rel = tpl.relative_to(TEMPLATES_DIR).as_posix()
            self.assertTrue(
                rel in skills_corpus or tpl.name in skills_corpus,
                f"Orphaned template {rel} is never referenced in core/skills/",
            )

        # Markdown byte caps to prevent context-window bloat
        for rpath in sorted(RULES_DIR.glob("*.md")):
            cap = 12 * 1024 if rpath.name == "AGENTS.md" else 4 * 1024
            size = rpath.stat().st_size
            self.assertLessEqual(size, cap, f"{rpath.relative_to(ROOT)} exceeds {cap}B ({size}B)")
        for spath in sorted(SKILLS_DIR.glob("*/SKILL.md")):
            size = spath.stat().st_size
            self.assertLessEqual(size, 16 * 1024, f"{spath.relative_to(ROOT)} exceeds 16KB ({size}B)")
        for ref_path in sorted(SKILLS_DIR.glob("*/references/*.md")):
            size = ref_path.stat().st_size
            self.assertLessEqual(size, 24 * 1024, f"{ref_path.relative_to(ROOT)} exceeds 24KB ({size}B)")

        # Engine reference: 9 packs, 84 files, all modules/*.md <= 180 lines
        engine_refs = [p for p in ENGINE_REF_DIR.rglob("*") if p.is_file()]
        self.assertEqual(len(engine_refs), 84, f"Expected 84 engine reference files, got {len(engine_refs)}")
        for pack in TIER1_ENGINE_PACKS:
            pdir = ENGINE_REF_DIR / pack
            for req in ("VERSION.md", "PLUGINS.md", "breaking-changes.md", "current-best-practices.md", "deprecated-apis.md"):
                self.assertTrue((pdir / req).is_file(), f"Missing {pack}/{req}")
            self.assertEqual(len(list((pdir / "modules").glob("*.md"))), 9)
        for pack in TIER2_ENGINE_PACKS:
            pdir = ENGINE_REF_DIR / pack
            for req in ("VERSION.md", "breaking-changes.md", "current-best-practices.md", "deprecated-apis.md"):
                self.assertTrue((pdir / req).is_file(), f"Missing {pack}/{req}")
            self.assertTrue((pdir / "modules" / "core.md").is_file(), f"Missing {pack}/modules/core.md")
        for mod_md in ENGINE_REF_DIR.glob("*/modules/*.md"):
            mlines = mod_md.read_text(encoding="utf-8").splitlines()
            self.assertLessEqual(
                len(mlines),
                180,
                f"{mod_md.relative_to(ROOT)} has {len(mlines)} lines (>180)",
            )

        # Gates: 38 gates + INDEX.md, NOT ASSESSED + Special Handling, 0 orphans
        gate_files = sorted(p for p in GATES_DIR.glob("*.md") if p.name != "INDEX.md")
        self.assertEqual(len(gate_files), 38, f"Expected 38 gate files, got {len(gate_files)}")
        index_text = (GATES_DIR / "INDEX.md").read_text(encoding="utf-8")
        for gpath in gate_files:
            gtext = gpath.read_text(encoding="utf-8")
            self.assertIn("NOT ASSESSED", gtext, f"{gpath.name} missing NOT ASSESSED ranking")
            self.assertIn("Special Handling", gtext, f"{gpath.name} missing Special Handling")
            self.assertTrue(
                gpath.name in index_text or gpath.stem in index_text,
                f"{gpath.name} missing from gates/INDEX.md",
            )
            self.assertTrue(
                gpath.name in skills_corpus or gpath.stem in skills_corpus,
                f"Orphaned gate {gpath.name} never referenced in core/skills/",
            )

        # Agents: 13 core + 33 engine (5x3 + 3x6) <= 2500B; 38 lenses <= 3000B + bidirectional sync
        core_files = sorted((AGENTS_DIR / "core").glob("*.md"))
        self.assertEqual({p.stem for p in core_files}, set(EXPECTED_CORE_ROLES))
        core_to_lenses: dict[str, set[str]] = {}
        for cmd in core_files:
            raw = cmd.read_bytes()
            self.assertLessEqual(len(raw), 2500, f"{cmd.name} exceeds 2500B ({len(raw)}B)")
            meta, _ = _shared_parse_frontmatter(raw.decode("utf-8"))
            core_to_lenses[cmd.stem] = set(meta.get("lenses") or [])

        for pack in TIER1_ENGINE_PACKS:
            eng_files = list((AGENTS_DIR / "engines" / pack).glob("*.md"))
            self.assertEqual(len(eng_files), 5, f"Expected 5 specialists for {pack}")
            for ef in eng_files:
                self.assertLessEqual(len(ef.read_bytes()), 2500, f"{ef.name} > 2500B")

        for pack in TIER2_ENGINE_PACKS:
            eng_files = list((AGENTS_DIR / "engines" / pack).glob("*.md"))
            self.assertEqual(len(eng_files), 3, f"Expected 3 specialists for {pack}")
            for ef in eng_files:
                self.assertLessEqual(len(ef.read_bytes()), 2500, f"{ef.name} > 2500B")

        lens_files = sorted((AGENTS_DIR / "lenses").glob("*.md"))
        self.assertEqual(len(lens_files), 38, f"Expected 38 lens files, got {len(lens_files)}")
        lens_to_parents: dict[str, set[str]] = {}
        for lmd in lens_files:
            raw = lmd.read_bytes()
            self.assertLessEqual(len(raw), 3000, f"{lmd.name} exceeds 3000B ({len(raw)}B)")
            lmeta, _ = _shared_parse_frontmatter(raw.decode("utf-8"))
            self.assertEqual(lmeta.get("role_kind"), "lens", f"{lmd.name} missing role_kind: lens")
            self.assertNotIn("sandbox_mode", lmeta, f"{lmd.name} must not declare sandbox_mode")
            parents = set(lmeta.get("core_parents") or [])
            self.assertTrue(parents, f"{lmd.name} has empty core_parents")
            lens_to_parents[lmd.stem] = parents

        # Enforce 100% bidirectional core.lenses <-> lens.core_parents
        for c_stem, c_lenses in core_to_lenses.items():
            for l_stem in c_lenses:
                self.assertIn(l_stem, lens_to_parents, f"{c_stem} references unknown lens {l_stem}")
                self.assertIn(
                    c_stem,
                    lens_to_parents[l_stem],
                    f"{c_stem} lists lens {l_stem}, but {l_stem}.core_parents lacks {c_stem}",
                )
        for l_stem, l_parents in lens_to_parents.items():
            for c_stem in l_parents:
                self.assertIn(c_stem, core_to_lenses, f"{l_stem} references unknown core role {c_stem}")
                self.assertIn(
                    l_stem,
                    core_to_lenses[c_stem],
                    f"{l_stem} lists parent {c_stem}, but {c_stem}.lenses lacks {l_stem}",
                )

        # Rules: AGENTS.md + 22 rule files, each <= 45 lines with paths frontmatter
        rule_files = sorted(p for p in RULES_DIR.glob("*.md") if p.name != "AGENTS.md")
        self.assertEqual(len(rule_files), 22, f"Expected 22 rule files, got {len(rule_files)}")
        for rfile in rule_files:
            rtext = rfile.read_text(encoding="utf-8")
            rlines = rtext.splitlines()
            self.assertLessEqual(len(rlines), 45, f"{rfile.name} has {len(rlines)} lines (>45)")
            rmeta, _ = _shared_parse_frontmatter(rtext)
            self.assertTrue(rmeta.get("paths"), f"{rfile.name} missing paths frontmatter")

    def test_eval_catalog_covers_current_skills_and_roles(self) -> None:
        """Check the current sources and behavioral specs independently of historical results."""
        eval_dir = ROOT / "tests" / "eval"
        catalog = load_yaml(eval_dir / "catalog.yaml")
        self.assertEqual(catalog.errors, [])

        role_cases: dict[str, str] = {}

        def check_spec(spec: str, title: str, role_path: str | None = None) -> None:
            path = ROOT / spec
            self.assertTrue(path.is_file(), f"Missing spec: {spec}")
            text = path.read_text(encoding="utf-8")
            self.assertEqual(text.partition("\n")[0], f"# {title}", spec)
            header, _, remainder = text.partition("\n## Test Cases\n")
            section = remainder.partition("\n## ")[0]
            cases = re.split(r"(?m)^### Case \d+\w*: .+\n", section)[1:]
            self.assertGreaterEqual(len(cases), 2, spec)
            for case in cases:
                # Legacy roles list expected behavior directly. Newer cases use assertion checklists.
                parts = re.split(r"\*\*(?:Expected|Assertions)\b", case, maxsplit=1)
                self.assertEqual(len(parts), 2, f"Missing expectations in {spec}")
                self.assertRegex(parts[0], r"\*\*(?:Fixture|Scenario|Input)\b[^\n]*?\*\*[^*]*\w", spec)
                self.assertRegex(parts[1], r"(?m)^[ \t]*- [^\n]*\w", spec)
            if role_path:
                if "core/agents/" in header:
                    self.assertIn(role_path, header, spec)
                previous = role_cases.get(section.strip())
                self.assertIsNone(previous, f"{spec} duplicates the cases in {previous}")
                role_cases[section.strip()] = spec

        skills = catalog.data["skills"]
        self.assertEqual(len(skills), 26)
        self.assertCountEqual([s["name"] for s in skills], EXPECTED_SKILLS)
        skill_specs = set()
        shared_legacy = {"ags-audio": "ags-team", "ags-simulate": "ags-design-review", "ags-gtm": "ags-release"}
        for entry in skills:
            name = entry["name"]
            with self.subTest(skill=name):
                path = SKILLS_DIR / name / "SKILL.md"
                self.assertEqual(entry["skill_path"], path.relative_to(ROOT).as_posix())
                meta, body = _parse_frontmatter(path.read_text(encoding="utf-8"))
                self.assertEqual(set(meta), {"name", "description"})
                self.assertEqual(meta["name"], name)
                self.assertRegex(meta["description"], r"^Use when .+Do NOT use when .+")
                self.assertEqual(re.findall(r"^## .+$", body, re.MULTILINE), list(REQUIRED_SKILL_SECTIONS))
                preflight = body.partition("## Preflight")[2].partition("## Phases")[0]
                self.assertIn(f"python .ags/cli.py preflight {name}", preflight)
                self.assertIn("NOT ASSESSED", body.partition("## Gate & Verdict")[2])
                for spec in {entry["spec"], *entry.get("legacy_specs", [])}:
                    owner = name if spec == entry["spec"] else shared_legacy.get(name, name)
                    check_spec(spec, f"Skill Test Spec: {owner}")
                    skill_specs.add(spec)
        self.assertEqual(skill_specs, {p.relative_to(ROOT).as_posix() for p in (eval_dir / "skills").rglob("*.md")})

        agents = catalog.data["agents"]
        role_paths = {p.stem: p for p in AGENTS_DIR.rglob("*.md")}
        self.assertEqual(len(agents), 84)
        self.assertCountEqual([a["name"] for a in agents], role_paths.keys())
        self.assertCountEqual(
            [a.get("spec") for a in agents],
            [p.relative_to(ROOT).as_posix() for p in (eval_dir / "agents").rglob("*.md")],
        )
        spec_names = {"art-director": "art-director (lens)"}
        read_only_cores = {"scout", "creative-director", "technical-director", "qa-lead", "code-reviewer", "visual-critic"}
        for entry in agents:
            name = entry["name"]
            with self.subTest(role=name):
                path = role_paths[name]
                self.assertEqual(entry["role_path"], path.relative_to(ROOT).as_posix())
                check_spec(entry["spec"], f"Agent Test Spec: {spec_names.get(name, name)}", entry["role_path"])
                meta, body = _shared_parse_frontmatter(path.read_text(encoding="utf-8"))
                self.assertEqual(meta["name"], name)
                self.assertTrue(meta["description"].strip())
                self.assertRegex(body, r"(?m)^(?:- |\d+\. )\S")
                folder = path.relative_to(AGENTS_DIR).parts[0]
                kind = {"core": "core", "engines": "engine", "lenses": "lens"}[folder]
                self.assertEqual(meta["role_kind"], kind)
                self.assertEqual(entry["role_kind"], kind)
                self.assertIn(meta["model_reasoning_effort"], {"low", "medium", "high"})
                if kind == "lens":
                    self.assertNotIn("sandbox_mode", meta)
                    self.assertNotIn("sandbox_mode", entry)
                    self.assertTrue(meta["core_parents"])
                    continue
                sandbox = "read-only" if name in read_only_cores else "workspace-write"
                self.assertEqual(meta["sandbox_mode"], sandbox)
                self.assertEqual(entry["sandbox_mode"], sandbox)
                if kind == "engine":
                    self.assertEqual(meta["engine"], path.parent.name)
                    self.assertEqual(entry["engine"], path.parent.name)
                else:
                    self.assertEqual(meta["model_reasoning_effort"], entry["model_reasoning_effort"])
                    if sandbox == "workspace-write":
                        self.assertIn("BLOCKED_ON_DECISION", body)

    def test_workflow_catalog_skills_and_modes_match_skill_specs(self) -> None:
        wf_cat = load_yaml(CORE / "workflow-catalog.yaml").data
        phases = wf_cat.get("phases") or {}
        self.assertEqual(
            list(phases.keys()),
            ["concept", "systems-design", "technical-setup", "pre-production", "production", "polish", "release"],
        )
        skill_modes = {
            sname: _extract_skill_submodes((SKILLS_DIR / sname / "SKILL.md").read_text(encoding="utf-8"))
            for sname in EXPECTED_SKILLS
        }
        self.assertEqual(skill_modes["ags-simulate"], set(SIM_ENGINES))
        self.assertEqual(skill_modes["ags-dev"], {"readiness", "implement"})
        self.assertEqual(
            skill_modes["ags-gate"],
            {"systems-design", "technical-setup", "pre-production", "production", "polish", "release"},
        )
        self.assertEqual(skill_modes["ags-start"], {"start", "help", "stage", "contributor"})
        self.assertEqual(skill_modes["ags-gtm"], {"hook-store", "playtest-demo", "press-trailer", "compliance"})
        invalid_pairs: list[str] = []
        prod_step_ids: set[str] = set()
        for phase_id, pdata in phases.items():
            for step in pdata.get("steps") or []:
                sid = step.get("id")
                sname = step.get("skill")
                smode = step.get("mode")
                if phase_id == "production" and sid:
                    prod_step_ids.add(str(sid))
                self.assertIn(sname, EXPECTED_SKILLS, f"Unknown skill {sname!r} in phase {phase_id}:{sid}")
                valid_modes = skill_modes.get(sname) or set()
                if not smode or smode not in valid_modes:
                    invalid_pairs.append(
                        f"{phase_id}.{sid}: ({sname}, mode={smode!r}) not in {sorted(valid_modes)}"
                    )
        self.assertEqual(invalid_pairs, [], "Invalid (skill, mode) in workflow-catalog.yaml:\n" + "\n".join(invalid_pairs))
        self.assertIn("smoke-check", prod_step_ids, "production phase in workflow-catalog.yaml is missing smoke-check")

        for cc in wf_cat.get("cross_cutting_skills") or []:
            self.assertIn(cc.get("skill"), EXPECTED_SKILLS)

    def test_all_core_markdown_files_clean_and_linked(self) -> None:
        """Scan ALL core/**/*.md (including references/, CONTRACT.md, genres/, agents/, gates/, rules/, templates/)."""
        role_stems = _all_role_stems()
        skill_set = set(EXPECTED_SKILLS)
        allowed_non_skill_ags = {
            "ags-hooks",
            "ags-rules",
            "ags-rotate",
            "ags-bundle",
            "ags-v2",
            "ags-v3",
            "ags-v4",
            "ags-allow-placeholder",
            "ags-studio",
        }

        all_core_mds = sorted(CORE.rglob("*.md"))
        self.assertGreaterEqual(len(all_core_mds), 350)

        stale_v1_invocation_re = re.compile(
            r"`?ags-architect`?\s+\(?`?(?:create-architecture|architecture-decision|create-control-manifest)\b"
            r"|`?ags-plan`?\s+\(?`?(?:create-epics|create-stories|sprint-plan|sprint-status|milestone-review|retrospective)\b"
            r"|`?ags-dev`?\s+\(?`?(?:dev-story|story-readiness)\b"
            r"|`?ags-verify`?\s+\(?`?(?:story-done|test-evidence-review)\b"
            r"|`?ags-design-review`?\s+\(?`?(?:balance-check|consistency-check|propagate-design-change|review-all-gdds)\b"
            r"|`?ags-diagnose`?\s+\(?`?(?:perf-profile|security-audit)\b"
            r"|`?ags-arch-review`?\s+\(?`?(?:architecture-review|scope-check)\b"
            r"|`?ags-qa`?\s+(?:`|(?!\())(?:setup|plan|playtest|smoke|sprint)\b(?![-a-z])"
            r"|`?ags-qa`?\s+\(`(?:setup|plan|playtest|smoke|sprint)\b(?![-a-z])"
            r"|`?ags-team`?\s+(?:`|(?!\())(?:feature|sprint)\b"
            r"|`?ags-team`?\s+\(`(?:feature|sprint)\b"
        )
        stale_schema_v1_re = re.compile(r"(?m)^schema_version:\s*1\b")

        for md_path in all_core_mds:
            rel = str(md_path.relative_to(ROOT)).replace("\\", "/")
            text = md_path.read_text(encoding="utf-8")
            self.assertIsNone(
                stale_v1_invocation_re.search(text),
                f"{rel} contains stale v1 sub-mode invocation: {stale_v1_invocation_re.search(text).group(0) if stale_v1_invocation_re.search(text) else ''}",
            )
            self.assertIsNone(
                stale_schema_v1_re.search(text),
                f"{rel} contains stale schema_version: 1 snippet",
            )
            self.assertNotIn(
                "[category]_[name]_[variant]_[size]",
                text,
                f"{rel} contains stale 4-segment asset naming pattern",
            )
            for gdoc in re.findall(r"\.ags/templates/guidance/([A-Za-z0-9_./-]+\.md)\b", text):
                self.assertTrue(
                    (TEMPLATES_DIR / "guidance" / gdoc).is_file(),
                    f"{rel} references missing guidance template guidance/{gdoc}",
                )
            for label, pattern in FORBIDDEN_SKILL_PATTERNS:
                m = pattern.search(text)
                self.assertIsNone(
                    m,
                    f"{rel} contains forbidden token {label!r}: {m.group(0) if m else ''}",
                )

            if md_path.is_relative_to(SKILLS_DIR):
                sdir = md_path.parent if md_path.parent.parent == SKILLS_DIR else md_path.parent.parent
                for ref_path in re.findall(r"\breferences/[A-Za-z0-9_./-]+\.md\b", text):
                    self.assertTrue(
                        (sdir / ref_path).is_file(),
                        f"{rel} references missing file {ref_path}",
                    )
                for tpl in re.findall(r"\.ags/templates/([A-Za-z0-9_./-]+\.md)\b", text):
                    self.assertTrue(
                        (TEMPLATES_DIR / tpl).is_file(),
                        f"{rel} references missing template {tpl}",
                    )
                for gate in re.findall(r"\.ags/gates/([A-Za-z0-9_.-]+\.md)\b", text):
                    self.assertTrue(
                        (GATES_DIR / gate).is_file(),
                        f"{rel} references missing gate {gate}",
                    )
                for role in re.findall(r"\.ags/roles/([a-z0-9-]+)\.md\b", text):
                    self.assertIn(
                        role,
                        role_stems,
                        f"{rel} references missing role {role}.md",
                    )
                for token in re.findall(r"\bags-[a-z0-9-]+\b", text):
                    if token not in allowed_non_skill_ags:
                        self.assertIn(
                            token,
                            skill_set,
                            f"{rel} references unknown skill token {token!r}",
                        )

        # Assert schema_version: 3 alignment across AGENTS.md, ags-settings, ags-start, and ags-new-game
        for rel_check in (
            RULES_DIR / "AGENTS.md",
            SKILLS_DIR / "ags-settings" / "SKILL.md",
            SKILLS_DIR / "ags-start" / "SKILL.md",
            SKILLS_DIR / "ags-new-game" / "SKILL.md",
        ):
            self.assertIn(
                "schema_version: 3",
                rel_check.read_text(encoding="utf-8"),
                f"{rel_check.relative_to(ROOT)} missing schema_version: 3 reference",
            )

    def test_build_check_reports_all_manifest_and_generated_skill_drift_without_repair(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            skill = root / "core/skills/ags-start"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_bytes(b"Start\n")
            (skill / "guide.md").write_bytes(b"Guide\n")
            self.assertEqual(run_build(root)[0], 0)
            self.assertEqual(run_build(root, check=True)[0], 0)

            generated = root / "skills/ags-start"
            (generated / "SKILL.md").write_bytes(b"Start\r\n")
            (generated / "guide.md").unlink()
            (generated / "extra.md").write_bytes(b"Stale\n")
            changes = {
                "hooks.json": (PACKAGE_NAME, "enabled", 0),  # JSON number, not false
                "plugin.json": ("version", "0.0.0"),
                ".codex-plugin/plugin.json": ("skills", "./old/"),
                ".agents/plugins/marketplace.json": ("plugins", 0, "source", "ref", "old-branch"),
            }
            for name, (*keys, field, value) in changes.items():
                path = root / name
                data = target = json.loads(path.read_bytes())
                with self.subTest(regenerated=name):
                    self.assertEqual(data, json.loads((ROOT / name).read_bytes()))
                for key in keys:
                    target = target[key]
                target[field] = value
                path.write_text(json.dumps(data), encoding="utf-8")

            rc, msg = run_build(root, check=True)
            self.assertEqual(rc, 1, msg)
            for name in changes:
                with self.subTest(manifest=name):
                    self.assertIn(f"- {name}:", msg)
            for reason, filename in (("differs", "SKILL.md"), ("missing", "guide.md"), ("stale", "extra.md")):
                self.assertRegex(msg, rf"skills/ .*{reason}.*ags-start/{re.escape(filename)}")
            self.assertEqual((generated / "SKILL.md").read_bytes(), b"Start\r\n")
            self.assertEqual(run_build(root)[0], 0)
            self.assertEqual(run_build(root, check=True)[0], 0)

    def test_build_check_rejects_empty_source_and_malformed_nested_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            skill = root / "core/skills/ags-start/SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_bytes(b"Start\n")
            self.assertEqual(run_build(root)[0], 0)
            skill.unlink()
            (root / "skills/ags-start/SKILL.md").unlink()
            rc, msg = run_build(root, check=True)
            self.assertEqual(rc, 1, msg)
            self.assertIn("core/skills", msg)

            skill.write_bytes(b"Start\n")
            self.assertEqual(run_build(root)[0], 0)
            (root / "plugin.json").write_text('{"extensions": 1}', encoding="utf-8")
            rc, msg = run_build(root, check=True)
            self.assertEqual(rc, 1, msg)
            self.assertIn("plugin.json", msg)

    def test_role_and_gate_verdict_templates_use_unbracketed_gate_ids(self) -> None:
        bracketed_gate_re = re.compile(r"\[[A-Z0-9]+-[A-Z0-9-]+\]:")
        offenders: list[str] = []
        for directory in (AGENTS_DIR, GATES_DIR):
            for md_path in sorted(directory.rglob("*.md")):
                rel = md_path.relative_to(ROOT).as_posix()
                for lineno, line in enumerate(md_path.read_text(encoding="utf-8").splitlines(), 1):
                    match = bracketed_gate_re.search(line)
                    if match:
                        offenders.append(f"{rel}:{lineno}: {match.group(0)}")
        self.assertEqual(
            offenders,
            [],
            "Role/gate verdict templates must use unbracketed <GATE-ID>: syntax, found:\n"
            + "\n".join(offenders),
        )

        visual_critic = (AGENTS_DIR / "core" / "visual-critic.md").read_text(encoding="utf-8")
        self.assertIn("<GATE-ID>: APPROVE | CONCERNS | REJECT | NOT ASSESSED", visual_critic)
        self.assertIn("VC-VISUAL-QA: REJECT", visual_critic)

    def test_host_lens_pairings_and_readonly_critics_across_gates_and_skills(self) -> None:
        core_lenses: dict[str, set[str]] = {}
        core_sandbox: dict[str, str] = {}
        for cmd in sorted((AGENTS_DIR / "core").glob("*.md")):
            meta, _ = _shared_parse_frontmatter(cmd.read_text(encoding="utf-8"))
            core_lenses[cmd.stem] = set(meta.get("lenses") or [])
            core_sandbox[cmd.stem] = str(meta.get("sandbox_mode") or "")

        lens_parents: dict[str, set[str]] = {}
        for lmd in sorted((AGENTS_DIR / "lenses").glob("*.md")):
            meta, _ = _shared_parse_frontmatter(lmd.read_text(encoding="utf-8"))
            lens_parents[lmd.stem] = set(meta.get("core_parents") or [])

        violations: list[str] = []

        # 1) Every gate file must bind a valid Core role, valid bidirectional (host, lens) pairs,
        #    and a read-only host whenever Generator != Critic or AU-SOUND-BIBLE / LD-LEVEL-FLOW applies.
        for gpath in sorted(p for p in GATES_DIR.glob("*.md") if p.name != "INDEX.md"):
            gtext = gpath.read_text(encoding="utf-8")
            m = re.search(r"Core role:\s*`([a-z0-9-]+)`(?:\s*\|\s*Lens role:\s*([^|\n]+))?", gtext)
            if not m:
                violations.append(f"core/gates/{gpath.name}: missing Core role header")
                continue
            host = m.group(1)
            if host not in core_lenses:
                violations.append(f"core/gates/{gpath.name}: unknown core role {host!r}")
                continue
            if (
                "Generator != Critic" in gtext
                or gpath.stem in {"au-sound-bible", "ld-level-flow"}
            ) and core_sandbox.get(host) != "read-only":
                violations.append(
                    f"core/gates/{gpath.name}: requires read-only host, got {host!r} ({core_sandbox.get(host)!r})"
                )
            if m.group(2):
                for lens in re.findall(r"`([a-z0-9-]+)`", m.group(2)):
                    if lens not in lens_parents:
                        violations.append(f"core/gates/{gpath.name}: unknown lens {lens!r}")
                    elif lens not in core_lenses[host] or host not in lens_parents[lens]:
                        violations.append(f"core/gates/{gpath.name}: illegal ({host}, {lens}) pairing")

        # 2) core/gates/INDEX.md prefix dispatch table
        index_text = (GATES_DIR / "INDEX.md").read_text(encoding="utf-8")
        for lineno, line in enumerate(index_text.splitlines(), 1):
            if not re.match(r"^\|\s*`[A-Z]+-`\s*\|", line):
                continue
            cols = [c.strip() for c in line.strip().strip("|").split("|")]
            hosts = [t for t in re.findall(r"`([a-z0-9-]+)`", cols[1]) if t in core_lenses]
            lenses = [t for t in re.findall(r"`([a-z0-9-]+)`", cols[2]) if t in lens_parents]
            for host in hosts:
                for lens in lenses:
                    if lens not in core_lenses[host] or host not in lens_parents[lens]:
                        violations.append(f"core/gates/INDEX.md:{lineno}: illegal ({host}, {lens}) pairing")

        # 3) Every core/skills/*/SKILL.md and core/templates/*.md parenthetical/dispatch (host, lens) pairing
        scan_paths = list(sorted(SKILLS_DIR.glob("*/SKILL.md"))) + list(sorted(TEMPLATES_DIR.rglob("*.md")))
        for md_path in scan_paths:
            rel = md_path.relative_to(ROOT).as_posix()
            text = md_path.read_text(encoding="utf-8")
            for hm in re.finditer(r"`([a-z0-9-]+)`\s*\(([^)\n]+)\)", text):
                host, paren = hm.group(1), hm.group(2)
                if host not in core_lenses:
                    continue
                for tok in re.findall(r"`([a-z0-9-]+)`", paren):
                    if tok in lens_parents and (tok not in core_lenses[host] or host not in lens_parents[tok]):
                        violations.append(f"{rel}: illegal ({host}, {tok}) in {hm.group(0)!r}")
            for dm in re.finditer(r"`([a-z0-9-]+)`\s+with\s+`\.ags/roles/([a-z0-9-]+)\.md`", text):
                host, lens = dm.group(1), dm.group(2)
                if host in core_lenses and lens in lens_parents:
                    if lens not in core_lenses[host] or host not in lens_parents[lens]:
                        violations.append(f"{rel}: illegal dispatch ({host}, {lens})")

        self.assertEqual(violations, [], "Illegal (core_role, lens) pairings found:\n" + "\n".join(violations))

        # 4) ags-team inline lens roster must match all lens-bearing core roles 100%
        team_text = (SKILLS_DIR / "ags-team" / "SKILL.md").read_text(encoding="utf-8")
        parsed_roster: dict[str, set[str]] = {}
        for line in team_text.splitlines():
            m = re.match(r"^\s+-\s+`([a-z0-9-]+)`(?:\s+\([^)]+\))?\s+lenses:\s+(.+)$", line)
            if m:
                parsed_roster[m.group(1)] = set(re.findall(r"`([a-z0-9-]+)`", m.group(2)))
        expected_roster = {c: ls for c, ls in core_lenses.items() if ls}
        self.assertEqual(parsed_roster, expected_roster, "ags-team inline lens roster drifted from core/agents/core/")

    def test_no_truncated_media_hash_prefixes_in_core_and_eval(self) -> None:
        offenders: list[str] = []
        for base in (CORE, ROOT / "tests" / "eval"):
            for md_path in sorted(base.rglob("*.md")):
                rel = md_path.relative_to(ROOT).as_posix()
                for lineno, line in enumerate(md_path.read_text(encoding="utf-8").splitlines(), 1):
                    if "media_hash[:8]" in line:
                        offenders.append(f"{rel}:{lineno}: {line.strip()}")
        self.assertEqual(
            offenders,
            [],
            "Truncated media_hash[:8] is banned; cite full 64-char media_hash:\n" + "\n".join(offenders),
        )

    def test_skill_structure_rule_globs_and_engine_specialist_refs(self) -> None:
        # 1) All 26 skills declare Persona Load in ## Preflight and >= 2 ### sub-phases in ## Phases
        for skill_name in EXPECTED_SKILLS:
            text = (SKILLS_DIR / skill_name / "SKILL.md").read_text(encoding="utf-8")
            preflight = text.partition("## Preflight")[2].partition("## Phases")[0]
            self.assertIn("Persona Load", preflight, f"{skill_name}/SKILL.md missing Persona Load in ## Preflight")
            phases = text.partition("## Phases")[2].partition("## Gate & Verdict")[0]
            h3s = re.findall(r"(?m)^###\s+.+$", phases)
            self.assertGreaterEqual(len(h3s), 2, f"{skill_name}/SKILL.md has {len(h3s)} ### phase headings (<2)")

        # 2) Every glob advertised in core/rules/AGENTS.md exists in the matching rule YAML paths: frontmatter
        agents_text = (RULES_DIR / "AGENTS.md").read_text(encoding="utf-8")
        for line in agents_text.splitlines():
            m = re.match(r"^- `\.ags/rules/([a-z0-9-]+\.md)` -> (.+)$", line)
            if not m:
                continue
            rname, globs_str = m.group(1), m.group(2)
            rmeta, _ = _shared_parse_frontmatter((RULES_DIR / rname).read_text(encoding="utf-8"))
            yaml_globs = set(rmeta.get("paths") or [])
            for glob_pat in re.findall(r"`([^`]+)`", globs_str):
                self.assertIn(
                    glob_pat,
                    yaml_globs,
                    f"core/rules/{rname} YAML paths: missing AGENTS.md glob {glob_pat!r}",
                )

        # 3) All 33 engine specialists reference docs/engine-reference/ (and lua-perf-specialist pins VERSION.md)
        for ef in sorted((AGENTS_DIR / "engines").rglob("*.md")):
            etext = ef.read_text(encoding="utf-8")
            self.assertIn("docs/engine-reference/", etext, f"{ef.relative_to(ROOT)} missing docs/engine-reference/")
        lua_perf = (AGENTS_DIR / "engines" / "love2d-defold" / "lua-perf-specialist.md").read_text(encoding="utf-8")
        self.assertIn("VERSION.md", lua_perf)

    def test_build_check_passes(self) -> None:
        result = subprocess.run(
            [sys.executable, "-B", "-m", "ags.build", "--check"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
        self.assertEqual(
            result.returncode,
            0,
            f"`python -m ags.build --check` failed:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}",
        )


if __name__ == "__main__":
    unittest.main()
