"""Routing decisions from the skill charters and the nine team playbooks."""

import tempfile
import unittest
from pathlib import Path

from ags.roles import resolve_skill_roles
from tests.test_roles import REPO_ROOT, _mount_roles


def names(result, group):
    return [role["name"] for role in result[group]]


class TestRoster(unittest.TestCase):
    def test_gate_width_depends_on_workflow_even_when_a_voter_is_primary(self):
        for mode in ("lean", "full", "solo"):
            for workflow, voters in (
                ("minimal", ["producer"]),
                ("standard", ["technical-director", "producer"]),
                ("full", ["creative-director", "technical-director", "producer", "visual-critic"]),
            ):
                with self.subTest(mode=mode, workflow=workflow):
                    roles = resolve_skill_roles(REPO_ROOT, "gate", review_mode=mode, workflow=workflow,
                                                team_size="studio" if workflow == "minimal" else "individual")
                    panel = [] if mode == "solo" else voters
                    self.assertEqual(roles["phase_panel"], panel)
                    self.assertEqual(names(roles, "required_review"), panel)
                    self.assertEqual(names(roles, "active_review"), panel)
                    self.assertEqual(names(roles, "lenses"), ["art-director"] if len(panel) == 4 else [])
                    self.assertIn(f"Panel: {len(panel)} of 4", roles["protocol"])
                    self.assertFalse(set(panel) & set(names(roles, "consult")))

    def test_missing_director_does_not_shrink_the_voting_panel(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            _mount_roles(root)
            (root / ".ags/roles/technical-director.md").unlink()
            (root / ".ags/roles/visual-critic.md").unlink()
            roles = resolve_skill_roles(root, "gate", review_mode="lean", workflow="standard")
            self.assertEqual(roles["missing"], ["technical-director"])
            self.assertEqual(roles["phase_panel"], ["technical-director", "producer"])
            self.assertEqual(roles["roster"]["required_review"], ["technical-director", "producer"])
            self.assertIn("technical-director", roles["roster"]["requested"])
            self.assertNotIn("technical-director", roles["roster"]["active"])
            self.assertIn("NOT ASSESSED", roles["protocol"])
            self.assertIn("technical-director", roles["protocol"])
            self.assertIn("ags sync", roles["protocol"])

    def test_empty_and_mislabeled_mounts_cannot_supply_votes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            _mount_roles(root)
            mounts = root / ".ags/roles"
            (mounts / "producer.md").write_text("", encoding="utf-8")
            (mounts / "technical-director.md").write_bytes((mounts / "scout.md").read_bytes())
            gate = resolve_skill_roles(root, "gate", review_mode="lean", workflow="standard")
            self.assertEqual(set(gate["missing"]), {"producer", "technical-director"})
            self.assertFalse(gate["active_review"])
            self.assertNotIn("delegate", gate["protocol"])

    def test_team_sizes_follow_active_set_sections_without_leaking_domain_tokens(self):
        # Individual leads and lenses, then one distinguishing addition at each larger size.
        teams = {
            "audio": ("tech-artist sound-designer", "audio-director", "localization-lead"),
            "combat": ("gameplay-coder", "test-engineer", "code-reviewer"),
            "level": ("game-designer gameplay-coder level-designer", "lighting-artist", "asset-pipeline-artist"),
            "live-ops": ("producer game-designer live-ops-designer economy-designer", "analytics-engineer", "writer"),
            "narrative": ("game-designer writer", "narrative-director", "level-designer"),
            "polish": ("test-engineer tech-artist performance-analyst", "sound-designer", "lighting-artist"),
            "qa": ("test-engineer", "qa-lead", None),
            "release": ("producer release-manager", "devops-engineer", "localization-lead"),
            "ui": ("gameplay-coder art-ux-director ui-programmer ux-designer", "visual-critic", "asset-pipeline-artist"),
        }
        playbooks = REPO_ROOT / "core/skills/ags-team/references"
        self.assertEqual(set(teams), {p.stem[5:] for p in playbooks.glob("team-*.md")})
        for domain, (base, small, studio) in teams.items():
            playbook = (playbooks / f"team-{domain}.md").read_text(encoding="utf-8")
            if "cd-narrative.md" in playbook:
                playbook += (REPO_ROOT / "core/gates/cd-narrative.md").read_text(encoding="utf-8")
            for size in ("individual", "small", "studio"):
                with self.subTest(domain=domain, size=size):
                    roles = resolve_skill_roles(REPO_ROOT, "team", f"{domain} example", review_mode="full", team_size=size)
                    self.assertEqual(roles["domain"], domain)
                    self.assertEqual(roles["missing"], [])
                    roster = roles["roster"]
                    active = roster["active"]
                    self.assertEqual(len(active), len(set(active)))
                    self.assertFalse(set(active) & set(roster["skipped"]))
                    self.assertTrue(set(base.split()) <= set(active))
                    self.assertIn(base.split()[0], names(roles, "primary"))
                    for role in active:
                        self.assertIn(role, playbook, f"{domain} does not call {role}")
                    if size == "individual":
                        self.assertEqual(set(names(roles, "primary") + names(roles, "lenses")), set(base.split()))
                    else:
                        self.assertIn(small, active)
                    if studio:
                        self.assertIn(studio, active if size == "studio" else roster["skipped"])
                    self.assertIn("Active set", roles["protocol"])
                    self.assertIn("Not spawned", roles["protocol"])
                    self.assertIn("Skipped checks", roles["protocol"])

    def test_team_argument_and_feature_conditions_precede_mount_lookup(self):
        for target in (None, "invalid ui", "--review lean"):
            roles = resolve_skill_roles(REPO_ROOT, "team", target, "Unity")
            self.assertEqual(roles["primary"], [])
            self.assertEqual(roles["roster"]["active"], [])
            self.assertIn("usage", roles["protocol"].lower())
        audio = resolve_skill_roles(REPO_ROOT, "team", "--review solo audio combat", review_mode="full")
        self.assertEqual(audio["review_mode"], "solo")
        self.assertEqual(names(audio, "lenses"), ["sound-designer"])
        self.assertIn("NOT ASSESSED", audio["protocol"])
        ai = resolve_skill_roles(REPO_ROOT, "team", "combat NPC", review_mode="solo")
        self.assertEqual(names(ai, "lenses"), ["ai-programmer"])
        preview = resolve_skill_roles(REPO_ROOT, "team", "audio", review_mode="full")
        self.assertIn("Usage", preview["protocol"])
        self.assertIn("tech-artist", preview["protocol"])
        self.assertNotIn("delegate", preview["protocol"])
        for flags, expected in (({}, set()), ({"online": True}, {"security-engineer"}),
                                ({"player_data": True}, {"security-engineer"}),
                                ({"multiplayer": True}, {"security-engineer", "network-programmer"})):
            roles = resolve_skill_roles(REPO_ROOT, "team", "release", team_size="studio", review_mode="full", **flags)
            self.assertEqual(set(names(roles, "lenses")) & {"network-programmer", "security-engineer"}, expected)
            self.assertTrue(expected <= set(names(roles, "required_review")))
            self.assertFalse({"network-programmer", "security-engineer"} & set(names(roles, "consult")))
            self.assertIn("core", roles["protocol"])
            self.assertIn("release-manager", next(line for line in roles["protocol"].splitlines() if "votes" in line))
            self.assertNotIn("read-only review (qa-lead, technical-director, release-manager", roles["protocol"])

    def test_lean_skips_per_step_gates_but_keeps_workflow_signoffs(self):
        narrative = resolve_skill_roles(REPO_ROOT, "team", "narrative dialogue", review_mode="lean", team_size="small")
        self.assertNotIn("creative-director", names(narrative, "required_review"))
        self.assertIn("PHASE-GATE", narrative["protocol"])
        self.assertEqual(names(resolve_skill_roles(REPO_ROOT, "dev", review_mode="lean"), "active_review"), [])
        hotfix = resolve_skill_roles(REPO_ROOT, "release", "hotfix", review_mode="lean")
        self.assertEqual(set(names(hotfix, "required_review")), {"code-reviewer", "test-engineer", "producer", "qa-lead"})
        self.assertIn("lead-programmer", names(hotfix, "lenses"))
        self.assertNotIn("read-only review (code-reviewer, test-engineer", hotfix["protocol"])

    def test_advisory_roles_are_routed_through_leads_without_becoming_votes(self):
        audio = resolve_skill_roles(REPO_ROOT, "team", "audio hub", "Godot", "lean", team_size="individual")
        self.assertIn("audio-director", names(audio, "consult"))
        self.assertNotIn("audio-director", audio["roster"]["active"])
        self.assertIn("tech-artist", audio["protocol"])
        self.assertEqual(audio["active_review"], [])
        self.assertEqual(audio["phase_panel"], ["creative-director", "technical-director", "producer"])
        self.assertIn("decision", audio["protocol"])
        for size in ("small", "studio"):
            qa = resolve_skill_roles(REPO_ROOT, "team", "qa", review_mode="solo", team_size=size)
            self.assertIn("qa-lead", names(qa, "primary"))
            self.assertNotIn("qa-lead", names(qa, "required_review"))
        ui = resolve_skill_roles(REPO_ROOT, "team", "ui HUD", "Unity", "full", team_size="studio")
        self.assertIn("unity-ui-specialist", names(ui, "engine"))
        self.assertIn("accessibility-specialist", names(ui, "lenses"))

    def test_dispatch_follows_skill_and_submode_charters(self):
        for skill, target, expected in (
            ("gtm", "compliance", ["technical-director"]),
            ("gtm", "compliance --review=lean", []),
            ("gtm", "hook-store", []),
            ("simulate", "graph-solver", ["qa-lead"]),
            ("simulate", "odds", ["qa-lead", "game-designer"]),
            ("audio", "sound-bible", ["creative-director"]),
            ("plan", "stories sprint-2", ["qa-lead"]),
            ("plan", "status", []),
            ("qa", "playtest-report", ["creative-director"]),
            ("art-ux", "ux-review", ["visual-critic"]),
            ("architect", "manifest", ["technical-director"]),
            ("localize", "cultural-review", ["producer"]),
            ("diagnose", "perf", ["technical-director"]),
            ("diagnose", "security", ["code-reviewer"]),
        ):
            with self.subTest(skill=skill, target=target):
                roles = resolve_skill_roles(REPO_ROOT, skill, target, review_mode="full")
                self.assertEqual(names(roles, "required_review"), expected)
                self.assertFalse(set(expected) & set(names(roles, "consult")))
        gtm = resolve_skill_roles(REPO_ROOT, "gtm", "compliance", review_mode="full")
        self.assertEqual(names(gtm, "lenses"), ["platform-cert-engineer"])
        self.assertNotIn("qa-lead", gtm["protocol"])
        sim = resolve_skill_roles(REPO_ROOT, "simulate", "combat-ttk", review_mode="full")
        self.assertEqual(names(sim, "primary"), ["game-designer"])
        self.assertIn("qa-lead", sim["protocol"])
        self.assertNotIn("technical-director", sim["protocol"])
        self.assertIn("test-engineer", names(resolve_skill_roles(REPO_ROOT, "dev"), "consult"))
        contributor = resolve_skill_roles(REPO_ROOT, "start", "contributor game-designer")
        self.assertEqual(names(contributor, "consult"), ["game-designer"])
        self.assertEqual(resolve_skill_roles(REPO_ROOT, "settings", "team.size", "Unity")["engine"], [])
        self.assertEqual(resolve_skill_roles(REPO_ROOT, "arch-review", "scope", "Unity")["engine"], [])

    def test_target_informs_ownership_without_selecting_unrelated_engine_specialists(self):
        ux = resolve_skill_roles(REPO_ROOT, "art-ux", "ux-review hud", "Unity", "full")
        self.assertNotIn("unity-shader-specialist", names(ux, "engine"))
        self.assertEqual(names(ux, "primary"), ["art-ux-director"])
        sim = resolve_skill_roles(REPO_ROOT, "simulate", "graph-solver")
        self.assertIn("pcg-world-specialist", names(sim, "lenses"))
        self.assertNotIn("economy-designer", names(sim, "lenses"))
        config = resolve_skill_roles(REPO_ROOT, "dev", "story-ui.md", "Unity", story_type="Config/Data")
        self.assertEqual(config["lenses"], [])
        self.assertEqual(config["consult"], [])
        story = resolve_skill_roles(REPO_ROOT, "dev", "story-ui.md", "Unity", story_type="Logic")
        self.assertEqual(names(story, "primary"), ["gameplay-coder"])
        self.assertEqual(names(resolve_skill_roles(REPO_ROOT, "dev", story_type="Audio"), "primary"), ["tech-artist"])

    def test_story_signoffs_follow_type_and_handoff_even_in_solo(self):
        for kind, handoff, expected in (
            ("Logic", "Technical", []), ("Asset", "Mixed", ["visual-critic"]),
            ("UI", "Technical", ["visual-critic"]), ("Visual/Feel", "Mixed", ["visual-critic"]),
            ("Audio", "Technical", ["creative-director"]), ("Audio", "Player-facing", ["visual-critic", "creative-director"]),
        ):
            with self.subTest(kind=kind, handoff=handoff):
                roles = resolve_skill_roles(REPO_ROOT, "verify", "story", review_mode="solo", story_type=kind,
                                            handoff_class=handoff)
                self.assertIn("code-reviewer", names(roles, "primary"))
                self.assertEqual(names(roles, "required_review"), expected)
                if kind == "Audio":
                    self.assertIn("audio-director", names(roles, "lenses"))
        verify = resolve_skill_roles(REPO_ROOT, "verify", "story", review_mode="full", qa_level="minimal", story_type="Logic")
        self.assertNotIn("qa-lead", names(verify, "active_review"))
        self.assertIn("code-reviewer", names(verify, "required_review"))
        config = resolve_skill_roles(REPO_ROOT, "verify", "story", review_mode="full", story_type="Config/Data")
        self.assertNotIn("qa-lead", names(config, "active_review"))
        ui = resolve_skill_roles(REPO_ROOT, "verify", "story", review_mode="lean", story_type="UI", strict_visual_gate=False)
        self.assertIn("visual-critic", names(ui, "consult"))
        self.assertNotIn("visual-critic", names(ui, "required_review"))
        data = resolve_skill_roles(REPO_ROOT, "dev", "story-ui.md", "Godot", story_type="Config/Data")
        self.assertEqual(data["engine"], [])

    def test_language_and_paths_select_only_relevant_specialists(self):
        for language, expected in (("C#", ["godot-csharp-specialist"]), ("GDScript", ["godot-gdscript-specialist"]),
                                   ("Both", ["godot-gdscript-specialist", "godot-csharp-specialist"])):
            dev = resolve_skill_roles(REPO_ROOT, "dev", r"production\epics\hud\story_ui.md", "Godot", language=language)
            self.assertEqual(names(dev, "engine"), ["godot-specialist", *expected])
            self.assertTrue({"ui-programmer", "ux-designer"} <= set(names(dev, "lenses")))
        cpp = resolve_skill_roles(REPO_ROOT, "verify", "code-review", "Unreal", language="C++")
        self.assertNotIn("ue-blueprint-specialist", names(cpp, "engine"))
        native = resolve_skill_roles(REPO_ROOT, "dev", engine="Godot", language="GDExtension")
        self.assertIn("godot-gdextension-specialist", names(native, "engine"))
        both = {"code": "godot-gdscript-specialist", "additional": ["godot-csharp-specialist"]}
        mixed = resolve_skill_roles(REPO_ROOT, "dev", "src/Hud.cs", "Godot", language="GDScript", specialists=both)
        self.assertEqual(names(mixed, "engine"), ["godot-specialist", "godot-csharp-specialist"])
        for value in (None, "null", ""):
            ui = resolve_skill_roles(REPO_ROOT, "dev", "ui", "Unity", specialists={"ui": value})
            self.assertEqual(names(ui, "engine"), ["unity-specialist", "unity-ui-specialist"])

    def test_missing_subspecialist_is_reported_only_when_selected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            _mount_roles(root, "godot")
            (root / ".ags/roles/godot-csharp-specialist.md").unlink()
            (root / ".ags/roles/qa-lead.md").unlink()
            gd = resolve_skill_roles(root, "dev", engine="Godot", review_mode="lean", language="GDScript")
            self.assertEqual(gd["missing"], [])
            cs = resolve_skill_roles(root, "dev", engine="Godot", review_mode="lean", language="C#")
            self.assertEqual(cs["missing"], ["godot-csharp-specialist"])
            self.assertIn("godot-csharp-specialist", cs["protocol"])
            self.assertIn("NOT ASSESSED", cs["protocol"])

    def test_ags_audio_uses_read_only_creative_director_critic_never_self_review(self):
        from ags.roles import compile_role_brief

        roles = resolve_skill_roles(REPO_ROOT, "ags-audio", "sound-bible", review_mode="full")
        self.assertEqual(names(roles, "primary"), ["tech-artist"])
        self.assertEqual(names(roles, "active_review"), ["creative-director"])
        self.assertEqual(roles["active_review"][0]["sandbox_mode"], "read-only")
        self.assertIn("audio-director", names(roles, "lenses"))
        self.assertNotIn("tech-artist", names(roles, "active_review"))
        brief = compile_role_brief(REPO_ROOT, "ags-audio", mode="sound-bible")
        self.assertEqual(brief["role"], "tech-artist")
        self.assertEqual(brief["critic_protocol"]["critics"], ["creative-director"])
