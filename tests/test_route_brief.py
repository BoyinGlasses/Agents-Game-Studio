"""Unit and integration tests for AGS v4.5.0 bilingual router, brief compiler, expanded path-lenses, CLI/MCP, and proactive hooks."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import ags.config as config_mod
import ags.roles as roles_mod
from ags.adapters.claude import apply_claude
from ags.adapters.common import bundle_standalone_cli
from ags.adapters.opencode import apply_opencode
from ags.config import preflight
from ags.hooks import hook_post_tool_use, hook_pre_edit, run_hook_cli
from ags.mcp import handle_mcp_request
from ags.roles import (
    READ_ONLY_CORE_ROLES,
    SKILL_ROLES,
    TEAM_DOMAIN_ROLES,
    _SKILL_ROUTE_RULES,
    attach_preflight_briefs,
    compile_role_brief,
    route_request,
    suggest_lenses_for_paths,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def _mount_roles(root: Path, engine_pack: str | None = "unity") -> None:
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


def _setup_creative_project(
    root: Path,
    *,
    engine: str = "Unity",
    stage: str = "Production",
    genres: tuple[str, ...] = ("roguelike-arpg",),
    with_dna: bool = True,
) -> Path:
    root = root.resolve()
    genres_yaml = ", ".join(genres)
    (root / "project.yaml").write_text(
        "\n".join(
            [
                "schema_version: 3",
                "project:",
                '  name: "BladeEcho"',
                f"  stage: {stage}",
                f"genres: [{genres_yaml}]",
                "engine:",
                f"  name: {engine}",
                '  version: "6.0"',
                "modes:",
                "  rigor: full",
                "creative:",
                '  dimension: "2d"',
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    pack = engine.lower() if engine.lower() != "none" else None
    _mount_roles(root, engine_pack=pack)

    if with_dna:
        sb = root / "design" / "art" / "style-bible.yaml"
        sb.parent.mkdir(parents=True, exist_ok=True)
        sb.write_text(
            "\n".join(
                [
                    "style_bible_version: 1",
                    'dimension: "2d"',
                    'art_style: "hand-painted inkcel gothic"',
                    "palette:",
                    '  background: ["#141622", "#1E2233"]',
                    '  foreground: ["#E8DFD1", "#D9A05B"]',
                    '  accent: ["#FF6B35", "#FFD166"]',
                    "lighting:",
                    "  key_temp_k: 4200",
                    "  fill_temp_k: 7800",
                    '  tonemapper: "AgX"',
                    "  bloom_threshold: 1.05",
                    "sprites_2d:",
                    '  render_mode: "hd_hand_painted"',
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        snd = root / "design" / "audio" / "sound-bible.md"
        snd.parent.mkdir(parents=True, exist_ok=True)
        snd.write_text(
            "# Sound Bible: BladeEcho\n\n"
            "## Audio Vision\n\n"
            "### Audio Pillars\n"
            "1. **Tactile Steel**: Crisp transient clangs and phase-aligned sub hits.\n"
            "2. **Living Hollow**: Breathing 3-layer wind and cave acoustics.\n\n"
            "Target loudness: -16 LUFS integrated, -1.0 dBTP true peak.\n",
            encoding="utf-8",
        )
        if pack:
            src_ver = REPO_ROOT / "core" / "engine-reference" / pack / "VERSION.md"
            if src_ver.is_file():
                dst_ver = root / "docs" / "engine-reference" / pack / "VERSION.md"
                dst_ver.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_ver, dst_ver)

    active = root / "production" / "session-state" / "active.md"
    active.parent.mkdir(parents=True, exist_ok=True)
    active.write_text(
        "<!-- STATUS -->\nEpic: Combat Feel\nTask: ags-vfx boss slash\n<!-- /STATUS -->\n",
        encoding="utf-8",
    )
    return root


class TestBilingualRouter(unittest.TestCase):
    def test_all_26_skills_registered_and_routable(self) -> None:
        self.assertEqual(set(_SKILL_ROUTE_RULES.keys()), set(SKILL_ROLES.keys()))
        with tempfile.TemporaryDirectory() as tmp:
            root = _setup_creative_project(Path(tmp))
            for skill in sorted(SKILL_ROLES):
                res = route_request(f"/{skill} run this workflow", root=root)
                self.assertTrue(res["matched"], skill)
                self.assertEqual(res["skill"], skill)
                self.assertEqual(res["confidence"], "high")
                self.assertTrue(res["next_command"].startswith(f"python .ags/cli.py preflight {skill}"))

    def test_all_9_team_domains_route_to_ags_team(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _setup_creative_project(Path(tmp))
            for domain in sorted(TEAM_DOMAIN_ROLES):
                res = route_request(f"ags-team {domain} feature sprint", root=root)
                self.assertTrue(res["matched"], domain)
                self.assertEqual(res["skill"], "ags-team", domain)
                self.assertEqual(res["domain"], domain)
                self.assertEqual(res["confidence"], "high")
                self.assertIn(f"preflight ags-team {domain}", res["next_command"])

    def test_bilingual_en_and_vi_diacritic_and_ascii_creative_submodes(self) -> None:
        cases = [
            # Art & UX sub-modes
            ("create art bible and gamut masking color script", "ags-art-ux", "art-bible"),
            ("định hướng mỹ thuật và bảng màu game", "ags-art-ux", "art-bible"),
            ("lock style-bible.yaml and master anchors", "ags-art-ux", "style-lock"),
            ("khoa style va master anchor", "ags-art-ux", "style-lock"),
            ("build asset inventory and asset-nnn specs", "ags-art-ux", "asset-spec"),
            ("vẽ sprite nhân vật và hoạt ảnh chiến đấu", "ags-art-ux", "asset-produce"),
            ("hoat anh nhan vat 2d dead cells multi pass", "ags-art-ux", "asset-produce"),
            ("run asset audit for orphan assets", "ags-art-ux", "asset-audit"),
            ("thiết kế giao diện HUD và menu chính", "ags-art-ux", "ux-design"),
            ("giao dien diegetic ui va thanh mau", "ags-art-ux", "ux-design"),
            ("run ux review and ui audit on hud", "ags-art-ux", "ux-review"),
            # VFX & Lighting sub-modes
            ("ánh sáng và đổ bóng màu cho hang động", "ags-vfx", "lookdev-lighting"),
            ("anh sang va do bong atmospheric fog", "ags-vfx", "lookdev-lighting"),
            ("viết shader đổ bóng cel shading ramp lut", "ags-vfx", "shader-recipe"),
            ("hiệu ứng đòn đánh slash và alpha erosion", "ags-vfx", "vfx-particles"),
            ("hieu ung don danh particle sparks", "ags-vfx", "vfx-particles"),
            ("tune game feel hitstop screenshake and 3cs", "ags-vfx", "juice-matrix"),
            ("cảm giác đánh rung màn hình và coyote time", "ags-vfx", "juice-matrix"),
            # Audio sub-modes
            ("author sound bible and 3-layer ambient soundscape", "ags-audio", "sound-bible"),
            ("âm thanh môi trường và thiết kế âm thanh", "ags-audio", "sound-bible"),
            ("tạo âm thanh đòn đánh kiếm 4 tầng", "ags-audio", "produce-sfx"),
            ("am thanh don danh va foley combat sfx", "ags-audio", "produce-sfx"),
            ("design fmod audio bus and rtpc middleware", "ags-audio", "middleware"),
            ("hòa sắc nhạc nền boss phase 2 5 lớp", "ags-audio", "adaptive-dsp"),
            ("hoa sac nhac nen adaptive music leitmotif", "ags-audio", "adaptive-dsp"),
            # World sub-modes
            ("implement side-scroller camera look-ahead and ground latch", "ags-world", "camera-system"),
            ("tạo cắt cảnh mở đầu boss với j-cut", "ags-world", "cutscene-director"),
            ("cat canh boss intro cutscene", "ags-world", "cutscene-director"),
            ("thiết kế màn chơi parallax nhiều lớp", "ags-world", "level-blockout"),
            ("man choi blockout va sightline", "ags-world", "level-blockout"),
            ("design invisible ftue onboarding and kishotenketsu pacing", "ags-world", "ftue-pacing"),
            ("viết cốt truyện và lời thoại nhân vật", "ags-world", "narrative-voice"),
            ("cot truyen va hoi thoai reactive barks", "ags-world", "narrative-voice"),
            # Diagnostics / QA / Simulate
            ("tối ưu hiệu năng tụt FPS và memory leak", "ags-diagnose", "perf"),
            ("toi uu hieu nang giat lag", "ags-diagnose", "perf"),
            ("kiểm thử smoke test và báo cáo playtest", "ags-qa", None),
            ("kiem thu playtest game", "ags-qa", None),
            ("mô phỏng cân bằng kinh tế và tỷ lệ gacha", "ags-simulate", None),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = _setup_creative_project(Path(tmp))
            for prompt, exp_skill, exp_mode in cases:
                with self.subTest(prompt=prompt):
                    res = route_request(prompt, root=root)
                    self.assertTrue(res["matched"], prompt)
                    self.assertEqual(res["skill"], exp_skill, (prompt, res))
                    if exp_mode is not None:
                        self.assertEqual(res["mode"], exp_mode, (prompt, res))
                    self.assertIn(res["confidence"], ("high", "medium"))
                    self.assertTrue(res["matched_signals"])
                    self.assertTrue(res["subagent_plan"])

    def test_greetings_and_noise_stay_low_and_unmatched(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _setup_creative_project(Path(tmp))
            for text in ("", "   ", "hey", "hi", "ok", "thanks", "chào", "xin chào", "alo", "random chatter"):
                res = route_request(text, root=root, include_brief=True)
                self.assertFalse(res["matched"], text)
                self.assertIsNone(res["skill"], text)
                self.assertEqual(res["confidence"], "low", text)
                self.assertIsNone(res["brief"])
                self.assertEqual(res["subagent_briefs"], [])

    def test_contextual_paths_project_yaml_and_active_md_signals(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _setup_creative_project(Path(tmp), engine="Godot", genres=("rhythm",))
            # Path signal alone routes accurately even with minimal text
            res_shader = route_request("polish this", paths=["res://shaders/cel_ramp.gdshader"], root=root)
            self.assertEqual(res_shader["skill"], "ags-vfx")
            self.assertEqual(res_shader["mode"], "shader-recipe")
            self.assertIn("path:shader/VFX", res_shader["matched_signals"])
            self.assertIn("engine:godot", res_shader["matched_signals"])
            self.assertIn("godot-shader-specialist", res_shader["engine_role"])

            # Active rhythm genre boosts adaptive-dsp for audio prompts
            res_rhythm = route_request("design audio loop", root=root)
            self.assertEqual(res_rhythm["skill"], "ags-audio")
            self.assertIn("genre:rhythm", res_rhythm["matched_signals"])

            # include_brief=True returns ready-to-paste brief and subagent_briefs
            res_brief = route_request("create boss slash vfx", root=root, include_brief=True)
            self.assertIn("active.md:ags-vfx", res_brief["matched_signals"])
            self.assertIn("Visual #1", res_brief["brief"])
            self.assertTrue(res_brief["subagent_briefs"])

    def test_router_domain_fallback_bug_qa_priority_and_bilingual_cues(self) -> None:
        cases = [
            ("design a boss fight with 3 phases", "ags-gdd", "design-system"),
            ("build a parry and combo system", "ags-dev", None),
            ("parry and combo timing", "ags-team", None),
            ("fix crash in audio manager when playing bgm", "ags-bugs", None),
            ("sửa lỗi crash khi vào menu", "ags-bugs", None),
            ("test menu ui with gamepad", "ags-qa", None),
            ("write unit tests for audio manager", "ags-qa", None),
            ("viết unit test cho hệ thống lưu game", "ags-qa", None),
            ("implement enemy patrol behavior", "ags-dev", None),
            ("add gamepad support for movement", "ags-dev", None),
            ("build save data persistence", "ags-dev", None),
            ("save data schema architecture", "ags-architect", None),
            ("tạo game hành động 2d mới", "ags-new-game", None),
            ("lên ý tưởng tạo game roguelike mới", "ags-ideate", "brainstorm"),
            ("create a new 2d platformer game", "ags-new-game", None),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = _setup_creative_project(Path(tmp), engine="Unity")
            for prompt, exp_skill, exp_mode in cases:
                with self.subTest(prompt=prompt):
                    res = route_request(prompt, root=root)
                    self.assertTrue(res["matched"], prompt)
                    self.assertEqual(res["skill"], exp_skill, (prompt, res))
                    if exp_mode is not None:
                        self.assertEqual(res["mode"], exp_mode, (prompt, res))
                    self.assertIn(res["confidence"], ("high", "medium"))

            for noise in ("hi", "hello", "cam on", "cảm ơn", "cảm ơn bạn", "test", "map", "attack"):
                with self.subTest(noise=noise):
                    res = route_request(noise, root=root)
                    self.assertFalse(res["matched"], (noise, res))


class TestBriefCompilerAndPathLenses(unittest.TestCase):
    def test_compile_role_brief_extracts_dna_priority_checklists_and_critic_protocol(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _setup_creative_project(Path(tmp), engine="Unity", with_dna=True)

            # Audio brief checks 5-layer music, 3-layer ambience, 4-zone combat SFX, and sound-bible DNA
            audio_b = compile_role_brief(root, "ags-audio", mode="adaptive-dsp")
            lines = audio_b["brief"].splitlines()
            self.assertGreaterEqual(len(lines), 12)
            self.assertLessEqual(len(lines), 25)
            self.assertIn("Visual #1", audio_b["brief"])
            self.assertIn("Audio #2", audio_b["brief"])
            self.assertIn("Backend #3", audio_b["brief"])
            self.assertIn("5-Layer Music Orchestration", audio_b["brief"])
            self.assertIn("3-Layer Living Ambient Soundscape", audio_b["brief"])
            self.assertIn("4-Zone Phase-Aligned Combat SFX", audio_b["brief"])
            self.assertIn("hand-painted inkcel gothic", audio_b["brief"])
            self.assertIn("-16 LUFS", audio_b["brief"])
            self.assertTrue(audio_b["creative_dna"]["engine_pin"]["exists"])
            self.assertTrue(audio_b["critic_protocol"]["independent"])
            self.assertEqual(audio_b["critic_protocol"]["max_passes"], 2)
            self.assertNotIn(audio_b["role"], audio_b["critic_protocol"]["critics"])

            # Verify domain-specific mastercraft checklists across pillars
            pillar_expectations = [
                ("ags-art-ux", "asset-produce", "Dead Cells"),
                ("ags-art-ux", "ux-design", "Persona 5"),
                ("ags-vfx", "shader-recipe", "AO-as-Shadow-Nudge"),
                ("ags-vfx", "vfx-particles", "5-Layer Impact Anatomy"),
                ("ags-world", "level-blockout", "7-Plane Parallax Depth Stack"),
                ("ags-world", "cutscene-director", "Walter Murch"),
                ("ags-world", "narrative-voice", "Dialogue Priority Queue"),
            ]
            for sk, md, expected_phrase in pillar_expectations:
                with self.subTest(skill=sk, mode=md):
                    b = compile_role_brief(root, sk, mode=md)
                    self.assertIn(expected_phrase, b["brief"])
                    self.assertLessEqual(len(b["brief"].splitlines()), 25)

    def test_compile_role_brief_degrades_gracefully_without_dna_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _setup_creative_project(Path(tmp), engine="none", with_dna=False)
            b = compile_role_brief(root, "ags-vfx", role="tech-artist", lenses=["vfx-specialist"], target="boss_slash")
            self.assertEqual(b["role"], "tech-artist")
            self.assertIn("vfx-specialist", b["lenses"])
            self.assertFalse(b["creative_dna"]["style_bible"]["exists"])
            self.assertFalse(b["creative_dna"]["sound_bible"]["exists"])
            self.assertIn("missing (design/art/style-bible.yaml)", b["brief"])
            self.assertIn("boss_slash", b["brief"])

    def test_expanded_domain_path_lenses_cover_unity_unreal_godot_and_custom_trees(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _setup_creative_project(Path(tmp), engine="Unity", with_dna=False)
            cases = [
                ("Assets/_Project/VFX/HitSpark.vfx", "shader/VFX", "vfx-specialist"),
                ("Content/Particles/P_Slash.uasset", "shader/VFX", "vfx-specialist"),
                ("res://shaders/cel_ramp.gdshader", "shader/VFX", "vfx-specialist"),
                ("custom/shaders/fog.wgsl", "shader/VFX", "vfx-specialist"),
                ("Assets/_Project/Lighting/CaveRig.asset", "lighting/postprocess", "lighting-artist"),
                ("Assets/_Project/Audio/BossTrack.wav", "audio", "sound-designer"),
                ("Content/Music/BossPhase2.ogg", "audio", "sound-designer"),
                ("res://sfx/parry_01.wav", "audio", "sound-designer"),
                ("Assets/_Project/UI/MainMenu.uxml", "UI/UX", "ui-programmer"),
                ("Content/HUD/HealthBar.uasset", "UI/UX", "ui-programmer"),
                ("Assets/_Project/Art/Sprites/Hero.png", "art/assets", "art-director"),
                ("Content/Models/Boss.glb", "art/assets", "asset-pipeline-artist"),
                ("res://textures/stone_n.png", "art/assets", "art-director"),
                ("Assets/_Project/Parallax/ForestFar.png", "art/assets", "art-director"),
                ("design/art/style-bible.yaml", "art/assets", "art-director"),
                ("design/audio/sound-bible.md", "audio", "sound-designer"),
                ("Content/Cutscenes/BossIntro.uasset", "cutscenes/cinematics", "cinematic-director"),
                ("Assets/_Project/Cinematics/Ending.playable", "cutscenes/cinematics", "cinematic-director"),
                ("Assets/_Project/Anim/HeroRun.anim", "animation", "tech-animator"),
                ("res://animations/boss.tres", "animation", "tech-animator"),
                ("Assets/_Project/Combat/ParryWindow.cs", "combat/gameplay", "combat-feel-designer"),
                ("Content/Levels/Act1_Crypt.umap", "levels/scenes", "level-designer"),
                ("models/prop_crate.gltf", "art/assets", "asset-pipeline-artist"),
            ]
            for rel, exp_dom, exp_lens in cases:
                with self.subTest(path=rel):
                    found = suggest_lenses_for_paths(root, [rel], engine="Unity")
                    self.assertTrue(found, f"No match for {rel}")
                    self.assertEqual(found[0]["domain"], exp_dom, rel)
                    self.assertIn(exp_lens, [e["name"] for e in found], rel)

            # Hidden dot-dirs, parent escapes, and external absolute paths remain rejected
            self.assertEqual(
                suggest_lenses_for_paths(
                    root,
                    [".src/audio/bgm.ogg", ".hidden/vfx/a.hlsl", "../outside/ui/menu.css", "/etc/audio/x.wav"],
                    engine="Unity",
                ),
                [],
            )

    def test_h2_file_uri_and_absolute_workspace_path_routing(self) -> None:
        from ags.hooks import evaluate_hook
        from ags.roles import _normalize_rel_path

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            proj_dir = base / "proj"
            proj_dir.mkdir()
            root = _setup_creative_project(proj_dir, engine="Godot", with_dna=True)
            outside = base / "outside"
            outside.mkdir()
            ext_shader = outside / "water.gdshader"
            ext_shader.write_text("shader_type spatial;\n", encoding="utf-8")

            # 1) External file:// URI and external absolute path must NEVER match **/*.gdshader
            for bad in (
                ext_shader.as_uri(),
                str(ext_shader),
                "file:///tmp/external/water.gdshader",
                "file://remote-host/share/water.gdshader",
                "https://example.com/shaders/water.gdshader",
            ):
                with self.subTest(external=bad):
                    self.assertIsNone(_normalize_rel_path(bad, root=root))
                    self.assertIsNone(_normalize_rel_path(bad))
                    res_ext = route_request("fix this file", paths=[bad], root=root)
                    self.assertFalse(res_ext["matched"], (bad, res_ext))
                    out_ext, _ = evaluate_hook(
                        "opencode",
                        "UserPromptSubmit",
                        {"directory": str(root), "prompt": "fix this file", "paths": [bad]},
                        root=root,
                    )
                    self.assertEqual(out_ext.message, "", (bad, out_ext))

            # 2) In-repo file:// URI for design/art/style-bible.yaml routes to ags-art-ux / style-lock
            style_uri = (root / "design" / "art" / "style-bible.yaml").as_uri()
            self.assertEqual(_normalize_rel_path(style_uri, root=root), "design/art/style-bible.yaml")
            res_style = route_request("update this file", paths=[style_uri], root=root)
            self.assertTrue(res_style["matched"], res_style)
            self.assertEqual(res_style["skill"], "ags-art-ux")
            self.assertEqual(res_style["mode"], "style-lock")
            out_style, _ = evaluate_hook(
                "opencode",
                "UserPromptSubmit",
                {"directory": str(root), "prompt": "update this file", "files": [{"uri": style_uri}]},
                root=root,
            )
            self.assertIn("[AGS Route] ags-art-ux/style-lock", out_style.message)

            # 3) In-repo absolute path for shaders/water.gdshader routes to ags-vfx
            abs_shader = str(root / "shaders" / "water.gdshader")
            self.assertEqual(_normalize_rel_path(abs_shader, root=root), "shaders/water.gdshader")
            res_shader = route_request("fix this file", paths=[abs_shader], root=root)
            self.assertTrue(res_shader["matched"], res_shader)
            self.assertEqual(res_shader["skill"], "ags-vfx")
            self.assertEqual(res_shader["mode"], "shader-recipe")

            # 4) Percent-encoded spaces in in-repo file:// URI decode cleanly; hidden .ags/ paths remain rejected
            spaced_shader = root / "my shaders" / "water.gdshader"
            self.assertEqual(_normalize_rel_path(spaced_shader.as_uri(), root=root), "my shaders/water.gdshader")
            self.assertIsNone(_normalize_rel_path((root / ".ags" / "state" / "receipt.json").as_uri(), root=root))

    def test_unmounted_fallback_keeps_all_six_read_only_core_roles(self) -> None:
        expected_ro = {
            "creative-director",
            "technical-director",
            "qa-lead",
            "visual-critic",
            "code-reviewer",
            "scout",
        }
        self.assertEqual(READ_ONLY_CORE_ROLES, expected_ro)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text("schema_version: 3\nmodes:\n  rigor: full\n", encoding="utf-8")
            for r in sorted(expected_ro):
                with self.subTest(read_only_role=r):
                    b = compile_role_brief(root, "ags-dev", role=r)
                    self.assertEqual(b["sandbox_mode"], "read-only")
            for r in ("gameplay-coder", "tech-artist", "producer", "game-designer"):
                with self.subTest(write_role=r):
                    b = compile_role_brief(root, "ags-dev", role=r)
                    self.assertEqual(b["sandbox_mode"], "workspace-write")

            # Unmounted route_request subagent_plan also preserves read-only for technical-director / qa-lead / creative-director
            res_arch = route_request("design system architecture adr", root=root)
            by_role = {x["role"]: x["sandbox_mode"] for x in res_arch["subagent_plan"]}
            self.assertEqual(by_role.get("technical-director"), "read-only")

            pf_qa = attach_preflight_briefs(preflight("ags-qa", root=root), root=root)
            qa_sb = {x["role"]: x["sandbox_mode"] for x in pf_qa["subagent_briefs"]}
            self.assertEqual(qa_sb.get("qa-lead"), "read-only")

    def test_generator_never_equals_critic_even_for_critic_roles(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _setup_creative_project(Path(tmp), engine="Unity", with_dna=False)
            pairs = [
                ("ags-vfx", "visual-critic", None),
                ("ags-art-ux", "visual-critic", "asset-produce"),
                ("ags-world", "visual-critic", "camera-system"),
                ("ags-verify", "code-reviewer", "code-review"),
                ("ags-diagnose", "code-reviewer", "security"),
                ("ags-architect", "code-reviewer", None),
                ("ags-custom-unknown", "code-reviewer", None),
            ]
            for sk, active, md in pairs:
                with self.subTest(skill=sk, role=active, mode=md):
                    b = compile_role_brief(root, sk, role=active, mode=md)
                    critics = b["critic_protocol"]["critics"]
                    self.assertTrue(critics)
                    self.assertNotIn(active, critics)
                    self.assertTrue(b["critic_protocol"]["independent"])

    def test_attach_preflight_briefs_only_assigns_valid_skill_modes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _setup_creative_project(Path(tmp), engine="Unity", with_dna=False)
            p_story = attach_preflight_briefs(
                preflight("ags-dev", target="production/stories/story-01-jump.md", root=root), root=root
            )
            self.assertNotIn("ags-dev/production", p_story["brief"])
            self.assertTrue(p_story["brief"].startswith("# AGS Brief: ags-dev -- "))

            p_sys = attach_preflight_briefs(preflight("ags-gdd", target="inventory", root=root), root=root)
            self.assertNotIn("ags-gdd/inventory", p_sys["brief"])
            self.assertTrue(p_sys["brief"].startswith("# AGS Brief: ags-gdd -- "))

            p_path = attach_preflight_briefs(preflight("ags-qa", target="qa/smoke.py", root=root), root=root)
            self.assertNotIn("ags-qa/qa", p_path["brief"])

            p_valid_dev = attach_preflight_briefs(
                preflight("ags-dev", target="implement production/stories/story-01-jump.md", root=root), root=root
            )
            self.assertTrue(p_valid_dev["brief"].startswith("# AGS Brief: ags-dev/implement -- "))

            p_valid_ux = attach_preflight_briefs(preflight("ags-art-ux", target="ux-design", root=root), root=root)
            self.assertTrue(p_valid_ux["brief"].startswith("# AGS Brief: ags-art-ux/ux-design -- "))

            p_team = attach_preflight_briefs(preflight("ags-team", target="combat", root=root), root=root)
            self.assertTrue(p_team["brief"].startswith("# AGS Brief: ags-team/combat -- "))

    def test_preflight_brief_single_pass_reads_and_compact_delta_payload(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _setup_creative_project(Path(tmp), engine="Unity", with_dna=True)
            with (
                mock.patch.object(config_mod, "resolve_config", wraps=config_mod.resolve_config) as m_cfg,
                mock.patch.object(roles_mod, "_extract_style_dna", wraps=roles_mod._extract_style_dna) as m_style,
                mock.patch.object(roles_mod, "_extract_sound_dna", wraps=roles_mod._extract_sound_dna) as m_sound,
                mock.patch.object(roles_mod, "_extract_engine_pin", wraps=roles_mod._extract_engine_pin) as m_pin,
            ):
                pf = preflight("ags-vfx", target="vfx-particles", root=root)
                pf_b = attach_preflight_briefs(pf, root=root)
                self.assertEqual(m_cfg.call_count, 1)
                self.assertEqual(m_style.call_count, 1)
                self.assertEqual(m_sound.call_count, 1)
                self.assertEqual(m_pin.call_count, 1)

            # No redundant brief_data copy; subagent_briefs carry concise per-role deltas without duplicated DNA/checklists
            self.assertNotIn("brief_data", pf_b)
            self.assertGreaterEqual(len(pf_b["subagent_briefs"]), 4)
            for sub in pf_b["subagent_briefs"]:
                self.assertNotIn("## Mastercraft Checklist", sub["brief"])
                self.assertNotIn("Creative DNA (Art)", sub["brief"])
                self.assertLessEqual(len(sub["brief"]), 650)
            self.assertLess(len(json.dumps(pf_b, indent=2)), 18000)

            # route_request(..., include_brief=True) also computes config & DNA once
            with (
                mock.patch.object(config_mod, "resolve_config", wraps=config_mod.resolve_config) as m_cfg2,
                mock.patch.object(roles_mod, "_extract_style_dna", wraps=roles_mod._extract_style_dna) as m_style2,
                mock.patch.object(roles_mod, "_extract_sound_dna", wraps=roles_mod._extract_sound_dna) as m_sound2,
                mock.patch.object(roles_mod, "_extract_engine_pin", wraps=roles_mod._extract_engine_pin) as m_pin2,
            ):
                routed = route_request("create boss slash vfx", root=root, include_brief=True)
                self.assertTrue(routed["subagent_briefs"])
                self.assertEqual(m_cfg2.call_count, 1)
                self.assertEqual(m_style2.call_count, 1)
                self.assertEqual(m_sound2.call_count, 1)
                self.assertEqual(m_pin2.call_count, 1)


class TestCliMcpAndProactiveHooks(unittest.TestCase):
    def test_cli_route_brief_preflight_brief_and_bundle_size(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _setup_creative_project(Path(tmp), engine="Unity")
            cli_py = root / ".ags" / "cli.py"
            bundle_standalone_cli(cli_py)
            self.assertLess(cli_py.stat().st_size, 240 * 1024)

            p_route = subprocess.run(
                [sys.executable, "-B", str(cli_py), "route", "hòa sắc nhạc nền boss", "--path", "Assets/_Project/Music/boss.ogg", "--brief", "--json"],
                cwd=root,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(p_route.returncode, 0, p_route.stderr)
            rdata = json.loads(p_route.stdout)
            self.assertEqual(rdata["skill"], "ags-audio")
            self.assertEqual(rdata["mode"], "adaptive-dsp")
            self.assertIn("5-Layer Music Orchestration", rdata["brief"])
            self.assertTrue(rdata["subagent_briefs"])

            p_brief = subprocess.run(
                [sys.executable, "-B", str(cli_py), "brief", "ags-vfx", "--mode", "shader-recipe", "--role", "tech-artist", "--lens", "lighting-artist", "--json"],
                cwd=root,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(p_brief.returncode, 0, p_brief.stderr)
            bdata = json.loads(p_brief.stdout)
            self.assertEqual(bdata["role"], "tech-artist")
            self.assertIn("lighting-artist", bdata["lenses"])
            self.assertIn("AO-as-Shadow-Nudge", bdata["brief"])

            p_pre = subprocess.run(
                [sys.executable, "-B", str(cli_py), "preflight", "ags-art-ux", "ux-design", "--brief"],
                cwd=root,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(p_pre.returncode, 0, p_pre.stderr)
            pdata = json.loads(p_pre.stdout)
            self.assertIn("brief", pdata)
            self.assertIn("subagent_briefs", pdata)
            self.assertIn("Persona 5", pdata["brief"])

    def test_mcp_ags_route_and_preflight_include_brief(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _setup_creative_project(Path(tmp), engine="Unity")
            route_resp = handle_mcp_request(
                {
                    "jsonrpc": "2.0",
                    "id": 101,
                    "method": "tools/call",
                    "params": {
                        "name": "ags_route",
                        "arguments": {
                            "request": "tạo cắt cảnh boss",
                            "paths": ["Assets/_Project/Cutscenes/boss_intro.playable"],
                            "include_brief": True,
                        },
                    },
                },
                default_root=root,
            )
            self.assertFalse(route_resp["result"]["isError"])
            payload = json.loads(route_resp["result"]["content"][0]["text"])
            self.assertEqual(payload["skill"], "ags-world")
            self.assertEqual(payload["mode"], "cutscene-director")
            self.assertIn("Walter Murch", payload["brief"])

            pf_resp = handle_mcp_request(
                {
                    "jsonrpc": "2.0",
                    "id": 102,
                    "method": "tools/call",
                    "params": {
                        "name": "ags_preflight",
                        "arguments": {"skill": "ags-vfx", "target": "vfx-particles", "include_brief": True},
                    },
                },
                default_root=root,
            )
            self.assertFalse(pf_resp["result"]["isError"])
            pf_data = json.loads(pf_resp["result"]["content"][0]["text"])
            self.assertIn("5-Layer Impact Anatomy", pf_data["brief"])
            self.assertTrue(pf_data["subagent_briefs"])

    def test_proactive_pre_tool_use_persona_dedupes_with_post_tool_use(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _setup_creative_project(Path(tmp), engine="Unity")
            # Active story satisfies rigor=full code_root guard
            story = root / "production" / "stories" / "story-vfx.md"
            story.parent.mkdir(parents=True, exist_ok=True)
            story.write_text("Status: In Progress\n", encoding="utf-8")

            shader = root / "Assets" / "_Project" / "Shaders" / "cel.hlsl"
            shader.parent.mkdir(parents=True, exist_ok=True)
            shader.write_text("float4 frag() { return float4(1,1,1,1); }\n", encoding="utf-8")

            # PreToolUse emits [AGS Persona] BEFORE editing
            pre_out = hook_pre_edit(root, "Write", [(str(shader), "float4 frag() { return float4(1,1,1,1); }\n")], harness="claude")
            self.assertFalse(pre_out.blocked)
            self.assertIn("[AGS Persona] Editing shader/VFX -> apply lens .ags/roles/vfx-specialist.md", pre_out.message)

            # Subsequent PostToolUse on the same domain stays silent (shared session dedupe state)
            post_out = hook_post_tool_use(root, [(str(shader), "")])
            self.assertFalse(post_out.blocked)
            self.assertEqual(post_out.message, "")

    def test_user_prompt_submit_hook_and_claude_opencode_adapters(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _setup_creative_project(Path(tmp), engine="Unity")

            # UserPromptSubmit emits concise 1-2 line [AGS Route] on medium/high confidence, silent on greetings
            for harness in ("claude", "codex", "opencode", "antigravity"):
                with self.subTest(harness=harness):
                    rc, out, err = run_hook_cli(
                        harness,
                        "UserPromptSubmit",
                        json.dumps({"prompt": "hiệu ứng đòn đánh và hitstop"}),
                        root=root,
                    )
                    self.assertEqual((rc, err), (0, ""))
                    self.assertIn("[AGS Route] ags-vfx", out)
                    # Extract displayed text to verify <= 2 lines
                    parsed = json.loads(out)
                    if harness in ("claude", "codex"):
                        msg = parsed["hookSpecificOutput"]["additionalContext"]
                    elif harness == "opencode":
                        msg = parsed["additionalContext"]
                    else:
                        msg = parsed["injectSteps"][0]["systemMessage"]["systemMessage"]
                    self.assertLessEqual(len(msg.splitlines()), 2)

                    rc_g, out_g, err_g = run_hook_cli(
                        harness,
                        "UserPromptSubmit",
                        json.dumps({"message": "chào"}),
                        root=root,
                    )
                    self.assertEqual((rc_g, err_g), (0, ""))
                    self.assertNotIn("[AGS Route]", out_g)

            # Claude adapter registers UserPromptSubmit in .claude/settings.json
            apply_claude(root, [])
            cl_settings = json.loads((root / ".claude" / "settings.json").read_text(encoding="utf-8"))
            self.assertIn("UserPromptSubmit", cl_settings["hooks"])
            self.assertIn("UserPromptSubmit", cl_settings["hooks"]["UserPromptSubmit"][0]["hooks"][0]["command"])

            # OpenCode adapter registers chat.message -> UserPromptSubmit and mirrors top-level shell permissions
            apply_opencode(root, [])
            oc_cfg = json.loads((root / "opencode.json").read_text(encoding="utf-8"))
            self.assertEqual(oc_cfg["permission"]["shell"], oc_cfg["permission"]["bash"])
            ts_text = (root / ".opencode" / "plugins" / "ags-hooks.ts").read_text(encoding="utf-8")
            self.assertIn("UserPromptSubmit", ts_text)
            self.assertIn('"chat.message"', ts_text)

    def test_opencode_v2_plugin_node_esm_hooks_and_guards(self) -> None:
        node_bin = shutil.which("node")
        if not node_bin:
            self.skipTest("Node.js required for OpenCode V2 ESM plugin verification")
        ver = subprocess.check_output([node_bin, "-p", "process.versions.node"], text=True, encoding="utf-8").strip()
        ver_tuple = tuple(map(int, ver.split(".")[:2]))
        if ver_tuple < (22, 6):
            self.skipTest(f"TypeScript stripping requires Node 22.6+ (found {ver})")

        with tempfile.TemporaryDirectory() as tmp:
            root = _setup_creative_project(Path(tmp), engine="Unity")
            apply_opencode(root, [])
            bundle_standalone_cli(root / ".ags" / "cli.py")
            data_file = root / "assets" / "data" / "items.json"
            data_file.parent.mkdir(parents=True, exist_ok=True)
            data_file.write_text('{"ok": true}\n', encoding="utf-8")

            node_script = """
                import plugin from './.opencode/plugins/ags-hooks.ts';
                import assert from 'node:assert/strict';

                const v1 = await plugin.server({ directory: process.cwd() });
                const out1 = { parts: [{ type: 'text', text: 'tạo âm thanh đòn đánh kiếm' }] };
                await v1['chat.message']({ sessionID: 'rt1' }, out1);
                assert.equal(out1.parts.length, 2);
                assert.match(out1.parts[1].text, /\\[AGS Route\\] ags-audio/);
                const out2 = { parts: [{ type: 'text', text: 'hey' }] };
                await v1['chat.message']({ sessionID: 'rt1' }, out2);
                assert.equal(out2.parts.length, 1);

                // Fallback to chat.hook('message') when ctx.session.hook is absent
                const chatHooks = new Map();
                const cleanup = await plugin.setup({
                  location: { directory: process.cwd() },
                  chat: { hook: async (name, fn) => chatHooks.set(name, fn) },
                });
                assert.ok(chatHooks.has('message'));
                const evPrompt = { sessionID: 'rt2', prompt: 'tạo âm thanh đòn đánh kiếm' };
                await chatHooks.get('message')(evPrompt);
                assert.ok(Array.isArray(evPrompt.parts) && evPrompt.parts.length === 1);
                assert.match(evPrompt.parts[0].text, /\\[AGS Route\\] ags-audio/);
                const evGreet = { sessionID: 'rt2', prompt: 'hey' };
                await chatHooks.get('message')(evGreet);
                assert.equal(evGreet.parts, undefined);
                if (typeof cleanup === 'function') cleanup();

                // Dual-API host (session + chat + tool + event): prefer session.hook('prompt'), no duplicate chat.hook('message')
                const v2SessionHooks = new Map();
                const dualChatHooks = new Map();
                const v2ToolHooks = new Map();
                let v2RegisterCount = 0;
                const v2Events = [
                  { type: 'session.created', properties: { info: { id: 'child-1', parentID: 'parent-1' } } },
                ];
                const v2Ctx = {
                  location: { directory: process.cwd() },
                  event: {
                    subscribe: async function* () {
                      for (const ev of v2Events) yield ev;
                    },
                  },
                  session: {
                    hook: async (name, fn) => {
                      v2RegisterCount++;
                      v2SessionHooks.set(name, fn);
                    },
                  },
                  chat: {
                    hook: async (name, fn) => dualChatHooks.set(name, fn),
                  },
                  tool: {
                    hook: async (name, fn) => v2ToolHooks.set(name, fn),
                  },
                };
                const cleanupV2 = await plugin.setup(v2Ctx);
                await new Promise((r) => setTimeout(r, 25));
                assert.ok(v2SessionHooks.has('prompt'));
                assert.ok(v2SessionHooks.has('context'));
                assert.equal(dualChatHooks.size, 0, 'must not double-register chat.hook when session.hook exists');
                const countAfterFirst = v2RegisterCount;
                const dupCleanup = await plugin.setup({ ...v2Ctx, location: { directory: '.' } });
                assert.equal(v2RegisterCount, countAfterFirst, 'normalized locKey must dedup duplicate setup');
                assert.equal(typeof dupCleanup, 'function');

                // sessionId / session_id variants work end-to-end
                await v2SessionHooks.get('prompt')({
                  sessionId: 'v2-s1',
                  prompt: { text: 'tạo âm thanh đòn đánh kiếm' },
                });
                const ctxEv = { session_id: 'v2-s1', system: [] };
                await v2SessionHooks.get('context')(ctxEv);
                assert.ok(ctxEv.system.some((s) => /\\[AGS Compass\\]/.test(s.text)));
                assert.ok(ctxEv.system.some((s) => /\\[AGS Route\\] ags-audio/.test(s.text)));

                // Child session tracked via event.properties.info is skipped for route hints
                await v2SessionHooks.get('prompt')({
                  sessionID: 'child-1',
                  prompt: { text: 'tạo âm thanh đòn đánh kiếm' },
                });
                const childCtx = { sessionID: 'child-1', system: [] };
                await v2SessionHooks.get('context')(childCtx);
                assert.ok(!childCtx.system.some((s) => /\\[AGS Route\\]/.test(s.text)));

                // Non-matching follow-up prompt clears stale route hint
                await v2SessionHooks.get('prompt')({
                  sessionID: 'v2-s1',
                  prompt: { text: 'hey' },
                });
                const ctxEv2 = { sessionID: 'v2-s1', system: [] };
                await v2SessionHooks.get('context')(ctxEv2);
                assert.ok(!ctxEv2.system.some((s) => /\\[AGS Route\\]/.test(s.text)));

                // V2 tool.execute.before enforces workdir and patchText guards through ags-hooks.ts
                await assert.rejects(
                  v2ToolHooks.get('execute.before')({
                    sessionID: 'v2-s1',
                    tool: 'shell',
                    input: { command: 'rm -rf *', workdir: '.ags/state' },
                  }),
                  /BLOCKED/,
                );
                await assert.rejects(
                  v2ToolHooks.get('execute.before')({
                    sessionID: 'v2-s1',
                    tool: 'shell',
                    input: { command: 'echo "Status: Complete" >> S-01.md', workdir: 'production/stories' },
                  }),
                  /BLOCKED/,
                );
                await assert.rejects(
                  v2ToolHooks.get('execute.before')({
                    sessionID: 'v2-s1',
                    tool: 'patch',
                    input: {
                      patchText: '*** Begin Patch\\n*** Update File: assets/data/items.json\\n@@\\n-{"ok": true}\\n+{"ok": true,\\n*** End Patch',
                    },
                  }),
                  /not valid JSON/i,
                );

                // V2 session.execution.succeeded / interrupted events accepted without error
                await v1.event({ event: { type: 'session.execution.interrupted', data: { sessionID: 'v2-s1' } } });
                await v1.event({ event: { type: 'session.execution.succeeded', data: { sessionID: 'v2-s1' } } });
                if (typeof cleanupV2 === 'function') cleanupV2();
            """
            node_cmd = [node_bin]
            if (22, 6) <= ver_tuple < (22, 18):
                node_cmd.append("--experimental-strip-types")
            node_cmd.extend(["--input-type=module", "-e", node_script])
            proc = subprocess.run(
                node_cmd,
                cwd=root,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=45,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)


if __name__ == "__main__":
    unittest.main()
