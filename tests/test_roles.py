"""Unit and integration tests for ags.roles, preflight persona routing, and PostToolUse lens advisories."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ags.adapters.common import bundle_standalone_cli
from ags.config import preflight
from ags.hooks import hook_post_tool_use, hook_session_start, run_hook_cli
from ags.roles import (
    DOMAIN_PATH_LENSES,
    SKILL_ROLES,
    TEAM_DOMAIN_ROLES,
    _ENGINE_DOMAIN_SPECIALISTS,
    _ENGINE_GENERALISTS,
    _TARGET_LENS_HINTS,
    normalize_skill_name,
    resolve_skill_roles,
    suggest_lenses_for_paths,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def _mount_roles(root: Path, engine_pack: str | None = "unity") -> None:
    """Copy core, lens, and optional engine-pack role markdown files into `<root>/.ags/roles/`."""
    roles_dir = root / ".ags" / "roles"
    roles_dir.mkdir(parents=True, exist_ok=True)
    for sub in ("core", "lenses"):
        for src in (REPO_ROOT / "core" / "agents" / sub).glob("*.md"):
            shutil.copy2(src, roles_dir / src.name)
    if engine_pack and engine_pack != "none":
        eng_dir = REPO_ROOT / "core" / "agents" / "engines" / engine_pack
        if eng_dir.is_dir():
            for src in eng_dir.glob("*.md"):
                shutil.copy2(src, roles_dir / src.name)


def _setup_project(
    root: Path,
    *,
    engine: str = "Unity",
    rigor: str = "full",
    review_mode: str | None = None,
    mount_roles: bool = True,
) -> None:
    lines = [
        "schema_version: 3",
        "project:",
        '  name: "TestGame"',
        "  stage: Production",
        "engine:",
        f"  name: {engine}",
        "modes:",
        f"  rigor: {rigor}",
    ]
    if review_mode:
        lines.append(f"  review_mode: {review_mode}")
    (root / "project.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    if mount_roles:
        pack = engine.lower() if engine.lower() != "none" else None
        _mount_roles(root, engine_pack=pack)


class TestRoleRegistryParity(unittest.TestCase):
    def test_all_26_skills_registered_and_match_agents_md(self) -> None:
        disk_skills = {
            p.name
            for p in (REPO_ROOT / "core" / "skills").iterdir()
            if p.is_dir() and p.name.startswith("ags-")
        }
        self.assertEqual(len(disk_skills), 26)
        self.assertEqual(set(SKILL_ROLES.keys()), disk_skills)

        agents_md = (REPO_ROOT / "core" / "rules" / "AGENTS.md").read_text(encoding="utf-8")
        rows = re.findall(r"^\|[^|]+\|\s*`(ags-[a-z-]+)`\s*\|\s*([^|]+)\|\s*([^|]+)\|", agents_md, re.M)
        self.assertEqual(len(rows), 26)
        for skill, prim_col, rev_col in rows:
            expected_primary = tuple(re.findall(r"`([a-z-]+)`", prim_col))
            expected_review = tuple(re.findall(r"`([a-z-]+)`", rev_col))
            self.assertEqual(SKILL_ROLES[skill]["primary"], expected_primary, skill)
            self.assertEqual(SKILL_ROLES[skill]["review"], expected_review, skill)

    def test_every_named_role_lens_and_engine_exists_on_disk(self) -> None:
        core_names = {p.stem for p in (REPO_ROOT / "core" / "agents" / "core").glob("*.md")}
        lens_names = {p.stem for p in (REPO_ROOT / "core" / "agents" / "lenses").glob("*.md")}
        eng_names = {p.stem for p in (REPO_ROOT / "core" / "agents" / "engines").rglob("*.md")}

        for skill, spec in SKILL_ROLES.items():
            for role in spec["primary"] + spec["review"]:
                self.assertIn(role, core_names, f"{skill} unknown core role {role}")
            for lens in spec["lenses"]:
                self.assertIn(lens, lens_names, f"{skill} unknown lens {lens}")
            self.assertIsInstance(spec["engine_specialist"], bool, skill)

        for domain, spec in TEAM_DOMAIN_ROLES.items():
            for role in spec["primary"] + spec["review"]:
                self.assertIn(role, core_names, f"ags-team {domain} unknown core role {role}")
            for lens in spec["lenses"]:
                self.assertIn(lens, lens_names, f"ags-team {domain} unknown lens {lens}")

        for domain, spec in DOMAIN_PATH_LENSES.items():
            self.assertGreaterEqual(len(spec["lenses"]), 1, domain)
            self.assertLessEqual(len(spec["lenses"]), 2, domain)
            for lens in spec["lenses"]:
                self.assertIn(lens, lens_names, f"DOMAIN_PATH_LENSES[{domain}] unknown lens {lens}")

        for eng, roles in _ENGINE_GENERALISTS.items():
            for role in roles:
                self.assertIn(role, eng_names, f"generalist {eng}: {role}")
        for dom, emap in _ENGINE_DOMAIN_SPECIALISTS.items():
            for eng, roles in emap.items():
                for role in roles:
                    self.assertIn(role, eng_names, f"domain {dom}/{eng}: {role}")
        for tok, lenses in _TARGET_LENS_HINTS.items():
            for lens in lenses:
                self.assertIn(lens, lens_names, f"target hint {tok}: {lens}")


class TestResolveSkillRoles(unittest.TestCase):
    def test_normalize_skill_name(self) -> None:
        self.assertEqual(normalize_skill_name("ags-gdd"), "ags-gdd")
        self.assertEqual(normalize_skill_name("gdd"), "ags-gdd")
        self.assertEqual(normalize_skill_name("/ags-vfx"), "ags-vfx")
        self.assertEqual(normalize_skill_name("  AGS-TEAM  "), "ags-team")
        self.assertEqual(normalize_skill_name("custom-unknown"), "custom-unknown")

    def test_team_target_normalization(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_project(root, engine="Unity", rigor="full")
            # Underscore and multi-word target arguments normalize cleanly
            live_ops = resolve_skill_roles(root, "team", target="live_ops season-1", engine="Unity", review_mode="full")
            self.assertEqual(live_ops["domain"], "live-ops")
            combat_phrase = resolve_skill_roles(root, "ags-team", target="combat parry system", engine="Unreal", review_mode="full")
            self.assertEqual(combat_phrase["domain"], "combat")

    def test_solo_review_mode_separates_active_and_skipped_review(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_project(root, engine="Godot", rigor="minimal", review_mode="solo")
            solo = resolve_skill_roles(root, "ags-vfx", engine="Godot", review_mode="solo")
            self.assertEqual([r["name"] for r in solo["review"]], ["visual-critic"])
            self.assertEqual(solo["active_review"], [])
            self.assertEqual([r["name"] for r in solo["skipped_review"]], ["visual-critic"])
            self.assertIn("solo", solo["protocol"])

            full = resolve_skill_roles(root, "ags-vfx", engine="Godot", review_mode="full")
            self.assertEqual([r["name"] for r in full["active_review"]], ["visual-critic"])
            self.assertEqual(full["skipped_review"], [])
            self.assertIn("delegate read-only review (visual-critic)", full["protocol"])
            self.assertIn("Active Persona(s):", full["protocol"])

            # Workspace-write review role (gameplay-coder) is not mislabeled read-only
            bugs = resolve_skill_roles(root, "ags-bugs", "analyze", engine="Godot", review_mode="full")
            self.assertIn("gameplay-coder", [role["name"] for role in bugs["consult"]])
            self.assertNotIn("read-only review (gameplay-coder)", bugs["protocol"])

            # Mixed read-only + workspace-write review roles separate accurately
            combat = resolve_skill_roles(root, "ags-team", "combat parry", "Godot", "full", team_size="studio")
            self.assertIn("code-reviewer, visual-critic", combat["protocol"])
            self.assertIn("test-engineer", [role["name"] for role in combat["primary"]])
            self.assertNotIn("test-engineer", [role["name"] for role in combat["active_review"]])

    def test_metadata_is_compact_and_missing_roles_handled_cleanly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_project(root, engine="Unity", rigor="full", mount_roles=False)
            # Without .ags/roles, nothing crashes and missing roles are reported cleanly
            unmounted = resolve_skill_roles(root, "ags-vfx", engine="Unity", review_mode="full")
            self.assertEqual(unmounted["primary"], [])
            self.assertIn("tech-artist", unmounted["missing"])
            self.assertIn("visual-critic", unmounted["missing"])
            self.assertIn("unity-specialist", unmounted["missing"])
            self.assertIn("ags sync", unmounted["protocol"])

            # Mount roles and remove one file to verify partial-missing behavior + compact charters
            _mount_roles(root, engine_pack="unity")
            (root / ".ags" / "roles" / "visual-critic.md").unlink()
            partial = resolve_skill_roles(root, "ags-vfx", engine="Unity", review_mode="full")
            self.assertEqual(partial["missing"], ["visual-critic"])
            self.assertEqual([r["name"] for r in partial["primary"]], ["tech-artist", "game-designer"])
            for group in ("primary", "review", "engine", "lenses"):
                for entry in partial[group]:
                    self.assertEqual(set(entry.keys()), {"name", "path", "category", "sandbox_mode", "charter"})
                    self.assertTrue(entry["path"].startswith(".ags/roles/"))
                    self.assertNotIn("\\", entry["path"])
                    self.assertLessEqual(len(entry["charter"]), 140)
                    self.assertNotIn("\n", entry["charter"])

    def test_preflight_integration_and_standalone_cli_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_project(root, engine="Unity", rigor="full")

            pf_vfx = preflight("ags-vfx", root=root)
            self.assertIn("roles", pf_vfx)
            self.assertIn("creative", pf_vfx)
            self.assertIn("session_state", pf_vfx)
            self.assertEqual([r["name"] for r in pf_vfx["roles"]["primary"]], ["tech-artist", "game-designer"])
            self.assertEqual([r["name"] for r in pf_vfx["roles"]["active_review"]], ["visual-critic"])
            eng_names = [r["name"] for r in pf_vfx["roles"]["engine"]]
            self.assertIn("unity-specialist", eng_names)
            self.assertIn("unity-shader-specialist", eng_names)
            self.assertIn("vfx-specialist", [r["name"] for r in pf_vfx["roles"]["lenses"]])
            self.assertEqual(pf_vfx["roles"]["primary"][0]["path"], ".ags/roles/tech-artist.md")

            pf_dev = preflight("ags-dev", root=root)
            self.assertEqual([r["name"] for r in pf_dev["roles"]["primary"]], ["gameplay-coder", "tech-artist"])
            self.assertIn("unity-specialist", [r["name"] for r in pf_dev["roles"]["engine"]])

            pf_team = preflight("ags-team", "combat npc", root=root)
            self.assertEqual(pf_team["roles"]["domain"], "combat")
            self.assertIn("ai-programmer", [r["name"] for r in pf_team["roles"]["lenses"]])
            self.assertIn("gameplay-coder", [r["name"] for r in pf_team["roles"]["primary"]])

            pf_gdd_ai = preflight("ags-gdd", target="ai", root=root)
            self.assertIn("ai-programmer", [r["name"] for r in pf_gdd_ai["roles"]["lenses"]])
            self.assertEqual(pf_gdd_ai["roles"]["engine"], [])

            # Bundled .ags/cli.py size stays well under 240 KB and runs preflight with roles cleanly
            cli_py = root / ".ags" / "cli.py"
            bundle_standalone_cli(cli_py)
            self.assertLess(cli_py.stat().st_size, 240 * 1024)
            proc = subprocess.run(
                [sys.executable, "-B", str(cli_py), "preflight", "ags-team", "ui HUD"],
                cwd=str(root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            cli_pf = json.loads(proc.stdout)
            self.assertEqual(cli_pf["roles"]["domain"], "ui")
            self.assertIn("unity-specialist", [r["name"] for r in cli_pf["roles"]["engine"]])
            self.assertIn("ui-programmer", cli_pf["roles"]["roster"]["active"])

    def test_godot_language_token_matching_handles_compound_languages(self) -> None:
        from ags.roles import _engine_names

        self.assertEqual(
            _engine_names("godot", ["dev"], "GDScript + CSharp", {}, ""),
            ["godot-specialist", "godot-gdscript-specialist", "godot-csharp-specialist"],
        )
        self.assertEqual(
            _engine_names("godot", ["dev"], "GDScript / GDExtension", {}, ""),
            ["godot-specialist", "godot-gdscript-specialist", "godot-gdextension-specialist"],
        )
        self.assertEqual(
            _engine_names("godot", ["dev"], "C++", {}, ""),
            ["godot-specialist", "godot-gdextension-specialist"],
        )
        self.assertEqual(
            _engine_names("godot", ["dev"], "notcsharp", {}, ""),
            ["godot-specialist"],
        )


class TestPathLensesAndPostToolUseAdvisory(unittest.TestCase):
    def test_suggest_lenses_for_paths_covers_domains_and_specificity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_project(root, engine="Unity", rigor="standard")

            cases = [
                ("Assets\\Shaders\\water.hlsl", "shader/VFX", "vfx-specialist"),
                ("assets/vfx/hit_spark.vfx", "shader/VFX", "vfx-specialist"),
                ("src/lighting/day_cycle.gd", "lighting/postprocess", "lighting-artist"),
                ("src/audio/sfx_bus.gd", "audio", "sound-designer"),
                ("Assets/Scripts/UI/HudController.cs", "UI/UX", "ui-programmer"),
                ("Assets/Features/Boss/AI/BossBrain.cs", "AI", "ai-programmer"),
                ("src/networking/rollback.rs", "networking", "network-programmer"),
                ("src/animation/blend_tree.gd", "animation", "tech-animator"),
                ("src/save/profile_store.cs", "save/security", "security-engineer"),
                ("scenes/level_01.tscn", "levels/scenes", "level-designer"),
                ("design/narrative/act1.md", "narrative", "narrative-director"),
                ("localization/en.po", "localization", "localization-lead"),
                ("src/core/ecs_world.rs", "engine core", "engine-programmer"),
                ("src/gameplay/parry.gd", "combat/gameplay", "combat-feel-designer"),
                ("tests/test_perf_combat.py", "tests/perf", "performance-analyst"),
            ]
            for rel, expected_dom, expected_lens in cases:
                found = suggest_lenses_for_paths(root, [rel], engine="Unity")
                self.assertTrue(found, f"Expected lens match for {rel}")
                self.assertEqual(found[0]["domain"], expected_dom, rel)
                self.assertIn(expected_lens, [e["name"] for e in found], rel)

            # Engine domain sub-specialist surfaces when engine configured and mounted
            shader_matches = suggest_lenses_for_paths(root, ["Assets/Shaders/water.hlsl"], engine="Unity")
            self.assertIn("unity-shader-specialist", [e["name"] for e in shader_matches])

            # Non-domain, parent-escape, dot-prefixed, and external absolute paths do not false-match
            self.assertEqual(
                suggest_lenses_for_paths(
                    root,
                    [
                        "README.md",
                        "production/stories/story-1.md",
                        "../other_repo/src/ui/hud.css",
                        "src/../other_repo/src/ui/hud.css",
                        ".src/audio/sfx.gd",
                        ".src/ui/hud.cs",
                        "/abs/external/src/ui/hud.css",
                        "C:\\external\\src\\ui\\hud.css",
                    ],
                    engine="Unity",
                ),
                [],
            )
            # Explicit ./ in-repo prefix still resolves cleanly
            dot_slash = suggest_lenses_for_paths(root, ["././src/audio/sfx.gd"], engine="Unity")
            self.assertIn("sound-designer", [e["name"] for e in dot_slash])

    def test_hook_post_tool_use_emits_once_dedupes_coexists_and_never_blocks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_project(root, engine="Unity", rigor="standard")
            seen_path = root / ".ags" / "state" / "session-rules-seen.json"
            seen_path.parent.mkdir(parents=True, exist_ok=True)
            seen_path.write_text(json.dumps(["shader-code.md"]) + "\n", encoding="utf-8")

            shader_a = root / "Assets" / "Shaders" / "water.hlsl"
            shader_b = root / "Assets" / "Shaders" / "fire.hlsl"
            audio_a = root / "src" / "audio" / "sfx.gd"
            shader_a.parent.mkdir(parents=True, exist_ok=True)
            audio_a.parent.mkdir(parents=True, exist_ok=True)
            shader_a.write_text("float4 frag() { return float4(1,1,1,1); }\n", encoding="utf-8")
            shader_b.write_text("float4 frag() { return float4(1,0,0,1); }\n", encoding="utf-8")
            audio_a.write_text("extends Node\n", encoding="utf-8")

            # First edit to shader/VFX emits advisory [AGS Persona] and never blocks
            out1 = hook_post_tool_use(root, [(str(shader_a), "")])
            self.assertFalse(out1.blocked)
            self.assertFalse(out1.error_feedback)
            self.assertIn("[AGS Persona] Editing shader/VFX -> apply lens .ags/roles/vfx-specialist.md", out1.message)
            self.assertIn("lighting-artist.md", out1.message)

            # Coexists cleanly with existing rule-path key in session-rules-seen.json
            seen_data = json.loads(seen_path.read_text(encoding="utf-8"))
            self.assertIn("shader-code.md", seen_data)
            self.assertIn("persona:vfx-specialist", seen_data)
            self.assertIn("persona:lighting-artist", seen_data)

            # Second edit in same domain stays completely silent
            out2 = hook_post_tool_use(root, [(str(shader_b), "")])
            self.assertFalse(out2.blocked)
            self.assertEqual(out2.message, "")

            # Edit in a different domain emits its own one-time advisory across harnesses with rc=0
            cl_payload = json.dumps({"tool_name": "Write", "tool_input": {"file_path": str(audio_a)}})
            rc, out, err = run_hook_cli("claude", "PostToolUse", cl_payload, root=root)
            self.assertEqual(rc, 0)
            self.assertEqual(err, "")
            cl_json = json.loads(out)
            self.assertIn("[AGS Persona] Editing audio -> apply lens .ags/roles/sound-designer.md", cl_json["hookSpecificOutput"]["additionalContext"])

            # Repeat on same audio file via opencode stays silent and non-blocking
            oc_payload = json.dumps({"tool": "edit", "input": {"filePath": str(audio_a)}})
            rc_oc, out_oc, _ = run_hook_cli("opencode", "PostToolUse", oc_payload, root=root)
            self.assertEqual(rc_oc, 0)
            oc_json = json.loads(out_oc)
            self.assertTrue(oc_json["allow"])
            self.assertFalse(oc_json["blocked"])
            self.assertEqual(oc_json["additionalContext"], "")

            # Codex and Antigravity PostToolUse formats stay non-blocking with advisory
            net_file = root / "src" / "networking" / "sync.rs"
            net_file.parent.mkdir(parents=True, exist_ok=True)
            net_file.write_text("pub fn tick() {}\n", encoding="utf-8")
            cx_payload = json.dumps({"tool_name": "Write", "tool_input": {"file_path": str(net_file)}})
            rc_cx, out_cx, _ = run_hook_cli("codex", "PostToolUse", cx_payload, root=root)
            self.assertEqual(rc_cx, 0)
            self.assertIn("[AGS Persona] Editing networking", json.loads(out_cx)["hookSpecificOutput"]["additionalContext"])

            anim_file = root / "src" / "animation" / "rig.gd"
            anim_file.parent.mkdir(parents=True, exist_ok=True)
            anim_file.write_text("extends Node\n", encoding="utf-8")
            ag_payload = json.dumps({"toolCall": {"name": "write_file", "args": {"TargetFile": str(anim_file), "CodeContent": "extends Node\n"}}})
            rc_ag, out_ag, err_ag = run_hook_cli("antigravity", "PostToolUse", ag_payload, root=root)
            self.assertEqual(rc_ag, 0)
            self.assertEqual(json.loads(out_ag), {})
            self.assertIn("[AGS Persona] Editing animation", err_ag)

            # SessionStart remains <= 12 lines
            ss = hook_session_start(root)
            self.assertLessEqual(len(ss.message.splitlines()), 12)

    def test_hook_post_tool_use_corrupt_seen_recovery_and_error_isolation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_project(root, engine="none", rigor="standard")
            seen_path = root / ".ags" / "state" / "session-rules-seen.json"
            seen_path.parent.mkdir(parents=True, exist_ok=True)
            seen_path.write_text("{corrupt", encoding="utf-8")

            # Broken JSON in economy/data blocks on syntax without polluting persona seen keys
            bad_json = root / "assets" / "data" / "items.json"
            bad_json.parent.mkdir(parents=True, exist_ok=True)
            bad_json.write_text("{broken", encoding="utf-8")
            out_err = hook_post_tool_use(root, [(str(bad_json), "")])
            self.assertTrue(out_err.blocked)
            self.assertNotIn("[AGS Persona]", out_err.message)
            self.assertEqual(seen_path.read_text(encoding="utf-8"), "{corrupt")

            # Valid edit recovers gracefully from corrupt session-rules-seen.json
            ui_file = root / "src" / "ui" / "hud.css"
            ui_file.parent.mkdir(parents=True, exist_ok=True)
            ui_file.write_text(".hud { display: flex; }\n", encoding="utf-8")
            out_ok = hook_post_tool_use(root, [(str(ui_file), "")])
            self.assertFalse(out_ok.blocked)
            self.assertIn("[AGS Persona] Editing UI/UX", out_ok.message)
            self.assertIn("persona:ui-programmer", json.loads(seen_path.read_text(encoding="utf-8")))

            # Unconfigured engine="none" produces empty engine list cleanly
            pf_none = preflight("ags-vfx", target=str(root))
            self.assertEqual(pf_none["roles"]["engine"], [])
            self.assertIsNone(pf_none["roles"]["domain"])

    def test_hook_post_tool_use_ignores_missing_roles_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _setup_project(root, engine="Unity", rigor="standard", mount_roles=False)
            shader = root / "Assets" / "Shaders" / "water.hlsl"
            shader.parent.mkdir(parents=True, exist_ok=True)
            shader.write_text("float4 frag() { return float4(1,1,1,1); }\n", encoding="utf-8")

            out = hook_post_tool_use(root, [(str(shader), "")])
            self.assertFalse(out.blocked)
            self.assertEqual(out.message, "")
            self.assertFalse((root / ".ags" / "state" / "session-rules-seen.json").exists())

    def test_ags_vfx_lenses_have_declared_core_parents_in_primary_hosts(self) -> None:
        from ags.config import parse_frontmatter

        prim = set(SKILL_ROLES["ags-vfx"]["primary"])
        self.assertEqual(SKILL_ROLES["ags-vfx"]["primary"], ("tech-artist", "game-designer"))
        for lens in SKILL_ROLES["ags-vfx"]["lenses"]:
            fm, _ = parse_frontmatter((REPO_ROOT / "core" / "agents" / "lenses" / f"{lens}.md").read_text(encoding="utf-8"))
            parents = set(fm.get("core_parents") or ())
            self.assertTrue(
                prim & parents,
                f"ags-vfx lens '{lens}' requires core_parents {sorted(parents)}, none in primary {sorted(prim)}",
            )


if __name__ == "__main__":
    unittest.main()
