"""Integration tests for ags init & sync adapters across all 11 engines and 4 harnesses."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

try:
    import tomllib  # type: ignore[import-not-found]
except ModuleNotFoundError:  # Python 3.10 fallback
    tomllib = None  # type: ignore[assignment]

from ags.adapters import ENGINE_PACK_MAP
from ags.checks import _validate_toml_fallback
from ags.config import parse_frontmatter


def _loads_toml(text: str) -> dict:
    """Parse TOML using stdlib tomllib on Python 3.11+ or a strict stdlib fallback on 3.10."""
    if tomllib is not None:
        return tomllib.loads(text)
    err = _validate_toml_fallback(text)
    if err:
        raise ValueError(err)
    root: dict = {}
    cur = root
    in_ml = False
    ml_key = ""
    ml_buf: list[str] = []
    for raw in text.splitlines():
        if in_ml:
            if raw.strip() == '"""':
                cur[ml_key] = "\n".join(ml_buf)
                in_ml = False
                ml_key = ""
                ml_buf = []
            else:
                ml_buf.append(raw)
            continue
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("[") and stripped.endswith("]"):
            cur = root
            for part in stripped[1:-1].split("."):
                cur = cur.setdefault(part.strip().strip('"').strip("'"), {})
            continue
        if "=" in stripped:
            k, v = stripped.split("=", 1)
            key = k.strip().strip('"').strip("'")
            val = v.strip()
            if val == '"""':
                in_ml = True
                ml_key = key
                ml_buf = []
            elif val == "true":
                cur[key] = True
            elif val == "false":
                cur[key] = False
            elif val.startswith("[") or val.startswith('"'):
                cur[key] = json.loads(val)
            else:
                cur[key] = val
    return root


ROOT = Path(__file__).resolve().parents[1]
CLI_PATH = ROOT / "ags_cli.py"

ENGINE_PREFIXES = {
    "godot": ("godot-",),
    "unity": ("unity-",),
    "unreal": ("unreal-", "ue-"),
    "web": ("web-",),
    "bevy": ("bevy-",),
    "love2d-defold": ("love2d-", "defold-"),
    "gamemaker": ("gamemaker-", "gml-"),
    "custom": ("custom-", "sdl-"),
    "ugc": ("roblox-", "uefn-"),
}


class TestAdaptersInit(unittest.TestCase):
    """Test `ags init` & `ags sync` engine isolation, harness configs, MCP, genres, and `.ags/cli.py`."""

    def _run_init(
        self,
        target: Path,
        engine: str,
        harness: str,
        extra_args: list[str] | None = None,
    ) -> dict:
        cmd = [
            sys.executable,
            "-B",
            str(CLI_PATH),
            "init",
            str(target),
            "--engine",
            engine,
            "--harness",
            harness,
            "--rigor",
            "standard",
            "--name",
            f"Test-{engine}",
        ]
        if extra_args:
            cmd.extend(extra_args)
        proc = subprocess.run(
            cmd,
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
        )
        self.assertEqual(proc.returncode, 0, f"init failed:\n{proc.stdout}\n{proc.stderr}")
        return json.loads(proc.stdout)

    def test_init_all_engines_isolated_and_standalone_cli_works(self) -> None:
        all_harnesses = "codex,antigravity,opencode,claude"
        with tempfile.TemporaryDirectory() as tmp:
            for engine in ("godot", "unity", "unreal"):
                proj = Path(tmp) / f"proj_{engine}"
                with self.subTest(engine=engine):
                    res = self._run_init(proj, engine=engine, harness=all_harnesses)
                    self.assertEqual(res["engine"], engine)

                    # Core common files present
                    self.assertTrue((proj / "AGENTS.md").is_file())
                    self.assertTrue((proj / "project.yaml").is_file())
                    self.assertTrue((proj / ".gitignore").is_file())
                    self.assertTrue((proj / ".gitattributes").is_file())
                    self.assertTrue((proj / ".ags" / "cli.py").is_file())
                    self.assertLess((proj / ".ags" / "cli.py").stat().st_size, 240 * 1024)
                    ga_text = (proj / ".gitattributes").read_text(encoding="utf-8")
                    for ext_pat in ("*.ttf binary", "*.otf binary", "*.woff2 binary", "*.hdr binary", "*.exr binary", "*.ktx2 binary"):
                        self.assertIn(ext_pat, ga_text)
                    self.assertTrue((proj / ".ags" / "manifest.json").is_file())
                    self.assertTrue((proj / ".ags" / "workflow-catalog.yaml").is_file())
                    self.assertEqual(len(list((proj / ".agents" / "skills").glob("*/SKILL.md"))), 26)
                    gi_text = (proj / ".gitignore").read_text(encoding="utf-8")
                    if engine == "godot":
                        self.assertIn(".godot/*", gi_text)
                    elif engine == "unity":
                        self.assertIn("[Ll]ibrary/", gi_text)
                    elif engine == "unreal":
                        self.assertIn("DerivedDataCache/", gi_text)

                    # tests/eval/ MUST NOT be copied into user game projects
                    self.assertFalse((proj / "tests" / "eval").exists())
                    self.assertFalse((proj / ".ags" / "eval").exists())

                    # ONLY selected engine reference installed
                    ref_root = proj / "docs" / "engine-reference"
                    self.assertTrue((ref_root / engine).is_dir())
                    for other_pack in set(ENGINE_PACK_MAP.values()) - {engine}:
                        if other_pack:
                            self.assertFalse(
                                (ref_root / other_pack).exists(),
                                f"{other_pack} engine-reference leaked into {engine} project",
                            )

                    # ONLY selected engine roles installed in .ags/roles and harness agent dirs
                    role_stems = {p.stem for p in (proj / ".ags" / "roles").glob("*.md")}
                    for own_pref in ENGINE_PREFIXES[engine]:
                        self.assertTrue(
                            any(s.startswith(own_pref) for s in role_stems),
                            f"Missing {own_pref}* roles for {engine}",
                        )
                    for other, other_prefs in ENGINE_PREFIXES.items():
                        if other == engine:
                            continue
                        for op in other_prefs:
                            leaked = [s for s in role_stems if s.startswith(op)]
                            self.assertEqual(leaked, [], f"{other} roles leaked into {engine}: {leaked}")

                    # Codex adapter validation: core (13) + Tier-1 engine (5) = 18 subagents; + 38 lenses = 56 roles
                    expected_subagent_count = 18
                    self.assertEqual(len(role_stems), 56)
                    cfg_toml = _loads_toml((proj / ".codex" / "config.toml").read_text(encoding="utf-8"))
                    self.assertTrue(cfg_toml["features"]["multi_agent"])
                    codex_agents = list((proj / ".codex" / "agents").glob("*.toml"))
                    self.assertEqual(len(codex_agents), expected_subagent_count)
                    for agent_toml in codex_agents:
                        raw_toml = agent_toml.read_text(encoding="utf-8")
                        self.assertIn('developer_instructions = """', raw_toml)
                        parsed = _loads_toml(raw_toml)
                        self.assertIn("sandbox_mode", parsed)
                        self.assertIn("model_reasoning_effort", parsed)
                        self.assertIn(parsed["sandbox_mode"], ("read-only", "workspace-write"))
                    vc_toml = _loads_toml((proj / ".codex" / "agents" / "visual-critic.toml").read_text(encoding="utf-8"))
                    self.assertEqual(vc_toml["sandbox_mode"], "read-only")
                    codex_hooks = json.loads((proj / ".codex" / "hooks.json").read_text(encoding="utf-8"))
                    self.assertIn("SessionStart", codex_hooks["hooks"])
                    self.assertIn("PreToolUse", codex_hooks["hooks"])
                    self.assertIn("mcp.*run_checks", codex_hooks["hooks"]["PreToolUse"][0]["matcher"])
                    self.assertIn("mcp.*apply_edits", codex_hooks["hooks"]["PreToolUse"][1]["matcher"])

                    # Antigravity adapter validation (.agents/hooks.json camelCase + 22 glob rules)
                    ag_hooks_raw = json.loads((proj / ".agents" / "hooks.json").read_text(encoding="utf-8"))
                    ag_hooks = ag_hooks_raw["ags-hooks"]
                    self.assertIsInstance(ag_hooks["SessionStart"], list)
                    self.assertIsInstance(ag_hooks["Stop"], list)
                    self.assertEqual(
                        ag_hooks["PreToolUse"][0]["matcher"],
                        "run_command|edit_file|write_file|write_to_file|replace_file_content|multi_replace_file_content|delete_file|remove_file|move_file|rename_file|call_mcp_tool|mcp_call_tool|mcp_.*(?:apply_edits|run_checks)",
                    )
                    self.assertEqual(
                        ag_hooks["PostToolUse"][0]["matcher"],
                        "edit_file|write_file|write_to_file|replace_file_content|multi_replace_file_content|delete_file|remove_file|move_file|rename_file|call_mcp_tool|mcp_call_tool|mcp_.*apply_edits",
                    )
                    self.assertTrue((proj / ".agents" / "rules" / "ags-rules.md").is_file())
                    ags_rules_txt = (proj / ".agents" / "rules" / "ags-rules.md").read_text(encoding="utf-8")
                    ags_rules_meta, _ = parse_frontmatter(ags_rules_txt)
                    self.assertEqual(ags_rules_meta.get("trigger"), "always_on")
                    for pref in ("VC-*", "LF-*", "LD-*", "AU-*", "UX-*"):
                        self.assertIn(pref, ags_rules_txt)
                    agy_glob_rules = [
                        p for p in (proj / ".agents" / "rules").glob("ags-*.md") if p.name != "ags-rules.md"
                    ]
                    self.assertEqual(len(agy_glob_rules), 22)
                    for rpath in agy_glob_rules:
                        rmeta, _ = parse_frontmatter(rpath.read_text(encoding="utf-8"))
                        self.assertEqual(rmeta.get("trigger"), "glob", rpath.name)
                        self.assertIsInstance(rmeta.get("globs"), str, rpath.name)
                        self.assertTrue(rmeta["globs"].strip(), rpath.name)
                        for part in [s.strip() for s in rmeta["globs"].split(",")]:
                            self.assertTrue(part.startswith(("**/", "/")), f"{rpath.name}: {part}")

                    # OpenCode adapter validation
                    oc_cfg = json.loads((proj / "opencode.json").read_text(encoding="utf-8"))
                    self.assertIn("AGENTS.md", oc_cfg["instructions"])
                    self.assertEqual(len(oc_cfg["agent"]), expected_subagent_count)
                    self.assertEqual(oc_cfg["agent"]["code-reviewer"]["permission"]["bash"], "deny")
                    self.assertEqual(oc_cfg["agent"]["code-reviewer"]["permission"]["edit"], "deny")
                    self.assertEqual(oc_cfg["agent"]["visual-critic"]["permission"]["bash"], "deny")
                    self.assertEqual(oc_cfg["agent"]["visual-critic"]["permission"]["edit"], "deny")
                    oc_agents = list((proj / ".opencode" / "agents").glob("*.md"))
                    self.assertEqual(len(oc_agents), expected_subagent_count)
                    for oc_md in oc_agents:
                        meta, body = parse_frontmatter(oc_md.read_text(encoding="utf-8"))
                        self.assertEqual(meta["mode"], "subagent")
                        self.assertTrue(body.strip())
                    ts_plugin = (proj / ".opencode" / "plugins" / "ags-hooks.ts").read_text(encoding="utf-8")
                    self.assertIn(".ags/cli.py", ts_plugin)
                    self.assertIn("findAgsCli", ts_plugin)
                    self.assertIn("tool.execute.before", ts_plugin)
                    self.assertIn("experimental.chat.system.transform", ts_plugin)
                    self.assertIn("[AGS PostToolUse]", ts_plugin)

                    # Claude adapter validation + 22 path-scoped rules
                    self.assertIn("@AGENTS.md", (proj / "CLAUDE.md").read_text(encoding="utf-8"))
                    claude_settings = json.loads((proj / ".claude" / "settings.json").read_text(encoding="utf-8"))
                    self.assertIn("SessionStart", claude_settings["hooks"])
                    self.assertEqual(
                        claude_settings["hooks"]["PreToolUse"][0]["matcher"],
                        "Bash|Edit|MultiEdit|Write|mcp__.*(?:apply_edits|run_checks)",
                    )
                    self.assertEqual(
                        claude_settings["hooks"]["PostToolUse"][0]["matcher"],
                        "Edit|MultiEdit|Write|mcp__.*apply_edits",
                    )
                    claude_agents = list((proj / ".claude" / "agents").glob("*.md"))
                    self.assertEqual(len(claude_agents), expected_subagent_count)
                    claude_rules = list((proj / ".claude" / "rules").glob("ags-*.md"))
                    self.assertEqual(len(claude_rules), 22)
                    rev_meta, _ = parse_frontmatter((proj / ".claude" / "agents" / "code-reviewer.md").read_text(encoding="utf-8"))
                    self.assertEqual(rev_meta["model"], "inherit")

                    # Standalone `.ags/cli.py` works inside isolated temp project with no PYTHONPATH
                    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
                    doc_proc = subprocess.run(
                        [sys.executable, "-B", ".ags/cli.py", "doctor", "--json"],
                        cwd=proj,
                        env=env,
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        timeout=30,
                    )
                    self.assertEqual(doc_proc.returncode, 0, f"standalone doctor failed:\n{doc_proc.stdout}\n{doc_proc.stderr}")
                    doc_data = json.loads(doc_proc.stdout)
                    self.assertTrue(doc_data["ok"])

                    ver_proc = subprocess.run(
                        [sys.executable, "-B", ".ags/cli.py", "verify", "--json"],
                        cwd=proj,
                        env=env,
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        timeout=30,
                    )
                    self.assertEqual(ver_proc.returncode, 0, f"standalone verify failed:\n{ver_proc.stdout}\n{ver_proc.stderr}")
                    ver_data = json.loads(ver_proc.stdout)
                    self.assertEqual(ver_data["verdict"], "PASS")
                    self.assertEqual(ver_data["engine"], engine)
                    self.assertIn(ver_data["verification_tier"], ("FULL", "STATIC_ONLY"))
                    self.assertTrue((proj / ".ags" / "state" / "receipt.json").is_file())

                    # Verify emitted Codex & Antigravity hook commands execute cleanly inside proj
                    codex_cmd_entry = codex_hooks["hooks"]["SessionStart"][0]["hooks"][0]
                    codex_cmd = codex_cmd_entry.get("commandWindows" if os.name == "nt" else "command")
                    c_hook = subprocess.run(
                        codex_cmd,
                        cwd=proj,
                        env=env,
                        shell=True,
                        input="{}",
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        timeout=30,
                    )
                    self.assertEqual(c_hook.returncode, 0, f"codex hook cmd failed:\n{c_hook.stderr}")
                    self.assertIn("[AGS Compass]", json.loads(c_hook.stdout)["hookSpecificOutput"]["additionalContext"])

                    agy_cmd = ag_hooks["SessionStart"][0]["command"]
                    a_hook = subprocess.run(
                        agy_cmd,
                        cwd=proj,
                        env=env,
                        shell=True,
                        input="{}",
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        timeout=30,
                    )
                    self.assertEqual(a_hook.returncode, 0, f"antigravity hook cmd failed:\n{a_hook.stderr}")
                    self.assertIn(
                        "[AGS Compass]",
                        json.loads(a_hook.stdout)["injectSteps"][0]["systemMessage"]["systemMessage"],
                    )

    def test_init_tier2_engines_genres_lfs_and_mcp(self) -> None:
        tier2_engines = ("web", "bevy", "love2d", "defold", "gamemaker", "custom", "roblox", "uefn")
        with tempfile.TemporaryDirectory() as tmp:
            for engine in tier2_engines:
                proj = Path(tmp) / f"t2_{engine}"
                with self.subTest(engine=engine):
                    res = self._run_init(
                        proj,
                        engine=engine,
                        harness="codex,opencode,claude",
                        extra_args=["--genre", "fps,roguelite", "--mcp", "--lfs"],
                    )
                    self.assertEqual(res["engine"], engine)
                    self.assertEqual(res["genres"], ["shooter", "roguelike-arpg"])
                    self.assertTrue((proj / "docs" / "engine-reference" / engine / "VERSION.md").is_file())
                    # 13 core + 3 Tier-2 specialists = 16 subagents; + 38 lenses = 54 roles
                    self.assertEqual(len(list((proj / ".ags" / "roles").glob("*.md"))), 54)
                    self.assertEqual(len(list((proj / ".codex" / "agents").glob("*.toml"))), 16)
                    # Genre cartridges mounted in .ags/genres/
                    mounted_genres = sorted(p.stem for p in (proj / ".ags" / "genres").glob("*.md"))
                    self.assertEqual(mounted_genres, ["roguelike-arpg", "shooter"])
                    # MCP server mounted across Claude (.mcp.json), Codex (.codex/config.toml), OpenCode (opencode.json)
                    self.assertIn("ags-studio", json.loads((proj / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"])
                    codex_toml = _loads_toml((proj / ".codex" / "config.toml").read_text(encoding="utf-8"))
                    self.assertIn("ags-studio", codex_toml["mcp_servers"])
                    oc_json = json.loads((proj / "opencode.json").read_text(encoding="utf-8"))
                    self.assertIn("ags-studio", oc_json["mcp"])
                    # project.yaml has exactly one genres: declaration (no duplicate key)
                    self.assertEqual((proj / "project.yaml").read_text(encoding="utf-8").count("genres:"), 1)
                    if engine == "web":
                        # Subsequent `ags sync` without --mcp preserves MCP server configs
                        sync_mcp = subprocess.run(
                            [sys.executable, "-B", str(CLI_PATH), "sync", str(proj)],
                            cwd=ROOT,
                            capture_output=True,
                            text=True,
                            encoding="utf-8",
                            timeout=60,
                        )
                        self.assertEqual(sync_mcp.returncode, 0, sync_mcp.stderr)
                        self.assertTrue((proj / ".mcp.json").is_file())
                        self.assertIn(
                            "ags-studio",
                            _loads_toml((proj / ".codex" / "config.toml").read_text(encoding="utf-8"))["mcp_servers"],
                        )

    def test_sync_rejects_invalid_core_without_changing_mounted_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for explicit in (False, True):
                with self.subTest(explicit=explicit):
                    proj = Path(tmp) / ("explicit" if explicit else "standalone")
                    self._run_init(proj, engine="godot", harness="codex", extra_args=["--genre", "fighting"])
                    shadow = proj / "core"
                    shadow.mkdir()
                    if explicit:
                        for name in ("skills", "agents", "gates", "templates"):
                            (shadow / name).mkdir()
                    before = {p: p.read_bytes() for p in proj.rglob("*") if p.is_file()}
                    env = dict(os.environ, HOME=tmp, USERPROFILE=tmp)
                    env.pop("PYTHONPATH", None)
                    cmd = [sys.executable, "-B", str(CLI_PATH) if explicit else ".ags/cli.py", "sync", ".", "--force"]
                    if explicit:
                        cmd.extend(["--core", str(shadow)])
                    proc = subprocess.run(cmd, cwd=proj, env=env, capture_output=True, text=True, encoding="utf-8", timeout=60)
                    self.assertEqual(proc.returncode, 2, proc.stdout)
                    self.assertIn("core", proc.stderr)
                    for path, original in before.items():
                        self.assertTrue(path.is_file(), path)
                        self.assertEqual(path.read_bytes(), original, path)

    def test_incomplete_core_fails_before_init_or_sync_writes(self) -> None:
        from ags.init_cmd import find_core_dir, run_init, run_sync

        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "game"
            run_init(project, engine="godot", genres="rhythm")
            source = Path(tmp) / "core"
            shutil.copytree(ROOT / "core", source)
            before = {p: p.read_bytes() for p in project.rglob("*") if p.is_file()}
            for name in (
                "workflow-catalog.yaml", "rules/AGENTS.md", "skills/ags-start/SKILL.md",
                "agents/core/scout.md", "gates/INDEX.md", "templates/project.yaml",
                "engine-reference/godot/VERSION.md", "genres/rhythm.md",
            ):
                with self.subTest(name=name):
                    path = source / name
                    path.unlink()
                    with self.assertRaisesRegex(ValueError, "core"):
                        find_core_dir(source)
                    path.write_bytes(b" \n")
                    with self.assertRaisesRegex(ValueError, "core"):
                        run_init(project, core_dir=source, force=True)
                    with self.assertRaisesRegex(ValueError, "core"):
                        run_sync(project, core_dir=source, force=True)
                    self.assertEqual({p: p.read_bytes() for p in project.rglob("*") if p.is_file()}, before)
                    shutil.copyfile(ROOT / "core" / name, path)

    def test_offline_sync_requires_matching_manifest_and_mounted_roles(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "game"
            self._run_init(project, engine="godot", harness="codex")
            env = dict(os.environ, HOME=tmp, USERPROFILE=tmp)
            env.pop("PYTHONPATH", None)
            for rel, data in (
                ("project.yaml", b"engine:\n  name: Unity\n"),
                (".ags/manifest.json", b"{}"),
                (".ags/roles/scout.md", b""),
                (".ags/rules/engine-code.md", b""),
            ):
                with self.subTest(rel=rel):
                    path = project / rel
                    original = path.read_bytes()
                    path.write_bytes(data)
                    before = {p: p.read_bytes() for p in project.rglob("*") if p.is_file()}
                    proc = subprocess.run(
                        [sys.executable, "-B", ".ags/cli.py", "sync", ".", "--force"],
                        cwd=project, env=env, capture_output=True, text=True, encoding="utf-8", timeout=60,
                    )
                    self.assertEqual(proc.returncode, 2, proc.stdout)
                    self.assertIn("--core", proc.stderr)
                    self.assertEqual({p: p.read_bytes() for p in project.rglob("*") if p.is_file()}, before)
                    path.write_bytes(original)

    def test_non_destructive_sync_preserves_user_files_local_edits_and_offline_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "sync_proj"
            self._run_init(proj, engine="godot", harness="codex,claude", extra_args=["--genre", "fighting"])

            # 1) User adds custom skill and custom Claude agent
            custom_skill = proj / ".agents" / "skills" / "studio-custom" / "SKILL.md"
            custom_skill.parent.mkdir(parents=True)
            custom_skill.write_text("# Custom Studio Skill\n", encoding="utf-8")
            custom_agent = proj / ".claude" / "agents" / "custom-bot.md"
            custom_agent.write_text("# Custom Bot\n", encoding="utf-8")

            # 2) User locally customizes an AGS-managed gate file
            managed_gate = proj / ".ags" / "gates" / "cd-pillars.md"
            managed_gate.write_text("# Locally Customized Gate\n", encoding="utf-8")

            # 3) Run `ags sync` -> custom files stay intact AND local edit on managed gate is preserved!
            sync_proc = subprocess.run(
                [sys.executable, "-B", str(CLI_PATH), "sync", str(proj)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=60,
            )
            self.assertEqual(sync_proc.returncode, 0, sync_proc.stderr)
            sync_data = json.loads(sync_proc.stdout)
            self.assertTrue(custom_skill.is_file(), "Custom user skill was wiped by ags sync!")
            self.assertTrue(custom_agent.is_file(), "Custom Claude agent was wiped by ags sync!")
            self.assertEqual(managed_gate.read_text(encoding="utf-8"), "# Locally Customized Gate\n")
            self.assertIn(".ags/gates/cd-pillars.md", sync_data["preserved_local_edits"])

            # 4) Run `ags sync --force` -> managed file refreshed, custom files STILL intact!
            force_proc = subprocess.run(
                [sys.executable, "-B", str(CLI_PATH), "sync", str(proj), "--force"],
                cwd=ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=60,
            )
            self.assertEqual(force_proc.returncode, 0, force_proc.stderr)
            self.assertNotEqual(managed_gate.read_text(encoding="utf-8"), "# Locally Customized Gate\n")
            self.assertTrue(custom_skill.is_file())
            self.assertTrue(custom_agent.is_file())

            # 5) Offline `python .ags/cli.py sync` inside standalone project with NO core/ or home plugin works!
            fake_home = Path(tmp) / "empty_home"
            fake_home.mkdir()
            env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
            env["HOME"] = str(fake_home)
            env["USERPROFILE"] = str(fake_home)
            offline_proc = subprocess.run(
                [sys.executable, "-B", ".ags/cli.py", "sync", "."],
                cwd=proj,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=60,
            )
            self.assertEqual(offline_proc.returncode, 0, f"Offline sync failed:\n{offline_proc.stderr}")
            offline_data = json.loads(offline_proc.stdout)
            self.assertEqual(offline_data["mode"], "offline")
            self.assertTrue(custom_skill.is_file())
            self.assertTrue(custom_agent.is_file())

            # 6) Engine switch via `ags sync --engine unity` removes stale godot-specialist.md while keeping custom-bot.md!
            switch_proc = subprocess.run(
                [sys.executable, "-B", str(CLI_PATH), "sync", str(proj), "--engine", "unity"],
                cwd=ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=60,
            )
            self.assertEqual(switch_proc.returncode, 0, switch_proc.stderr)
            self.assertFalse((proj / ".claude" / "agents" / "godot-specialist.md").exists())
            self.assertTrue((proj / ".claude" / "agents" / "unity-specialist.md").is_file())
            self.assertTrue(custom_agent.is_file())

    def test_init_overwrite_guard_and_bundled_cli_hides_build(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "guarded"
            self._run_init(proj, engine="godot", harness="codex")
            custom_yaml = 'schema_version: 2\nproject:\n  name: "DoNotWipe"\n'
            (proj / "project.yaml").write_text(custom_yaml, encoding="utf-8")

            # Second init without --force must fail and preserve project.yaml
            blocked = subprocess.run(
                [sys.executable, "-B", str(CLI_PATH), "init", str(proj), "--engine", "unity"],
                cwd=ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=30,
            )
            self.assertEqual(blocked.returncode, 2)
            self.assertIn("ags sync", blocked.stderr)
            self.assertEqual((proj / "project.yaml").read_text(encoding="utf-8"), custom_yaml)

            # Bundled CLI hides framework-only `build` command
            help_proc = subprocess.run(
                [sys.executable, "-B", ".ags/cli.py", "--help"],
                cwd=proj,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=30,
            )
            self.assertEqual(help_proc.returncode, 0)
            self.assertNotIn("build", help_proc.stdout.split("positional arguments:")[0])

            # Jam/minimal rigor omits heavy templates/guidance directory
            jam_proj = Path(tmp) / "jam_proj"
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(CLI_PATH),
                    "init",
                    str(jam_proj),
                    "--engine",
                    "godot",
                    "--rigor",
                    "jam",
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=30,
            )
            self.assertFalse((jam_proj / ".ags" / "templates" / "guidance").exists())
            self.assertTrue((jam_proj / ".ags" / "templates" / "story.md").is_file())

    def test_mcp_default_enabled_in_indie_and_studio_with_no_mcp_opt_out(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # 1) --rigor indie and --rigor studio enable ags-studio MCP by default without --mcp
            for rigor in ("indie", "studio"):
                proj = Path(tmp) / f"mcp_default_{rigor}"
                proc = subprocess.run(
                    [
                        sys.executable,
                        "-B",
                        str(CLI_PATH),
                        "init",
                        str(proj),
                        "--engine",
                        "godot",
                        "--harness",
                        "codex,opencode,claude",
                        "--rigor",
                        rigor,
                    ],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=60,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertTrue((proj / ".mcp.json").is_file(), rigor)
                self.assertIn(
                    "ags-studio",
                    json.loads((proj / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"],
                )
                self.assertIn(
                    "ags-studio",
                    _loads_toml((proj / ".codex" / "config.toml").read_text(encoding="utf-8"))["mcp_servers"],
                )
                self.assertIn(
                    "ags-studio",
                    json.loads((proj / "opencode.json").read_text(encoding="utf-8"))["mcp"],
                )

            # 2) Explicit --no-mcp opts out even under --rigor studio
            opt_out = Path(tmp) / "mcp_opt_out"
            proc_no = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(CLI_PATH),
                    "init",
                    str(opt_out),
                    "--engine",
                    "godot",
                    "--harness",
                    "codex,opencode,claude",
                    "--rigor",
                    "studio",
                    "--no-mcp",
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=60,
            )
            self.assertEqual(proc_no.returncode, 0, proc_no.stderr)
            self.assertFalse((opt_out / ".mcp.json").exists())
            self.assertNotIn(
                "mcp_servers",
                _loads_toml((opt_out / ".codex" / "config.toml").read_text(encoding="utf-8")),
            )
            self.assertNotIn(
                "mcp",
                json.loads((opt_out / "opencode.json").read_text(encoding="utf-8")),
            )

            # 3) --rigor jam (minimal) keeps MCP off unless --mcp is passed
            jam = Path(tmp) / "mcp_jam"
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(CLI_PATH),
                    "init",
                    str(jam),
                    "--engine",
                    "godot",
                    "--harness",
                    "claude",
                    "--rigor",
                    "jam",
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=60,
            )
            self.assertFalse((jam / ".mcp.json").exists())

            # 4) `ags sync --no-mcp` cleanly disables MCP, removes .mcp.json, and persists across subsequent `ags sync`
            indie_proj = Path(tmp) / "mcp_default_indie"
            sync_off = subprocess.run(
                [sys.executable, "-B", str(CLI_PATH), "sync", str(indie_proj), "--no-mcp"],
                cwd=ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=60,
            )
            self.assertEqual(sync_off.returncode, 0, sync_off.stderr)
            self.assertFalse((indie_proj / ".mcp.json").exists())
            sync_again = subprocess.run(
                [sys.executable, "-B", str(CLI_PATH), "sync", str(indie_proj)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=60,
            )
            self.assertEqual(sync_again.returncode, 0, sync_again.stderr)
            self.assertFalse((indie_proj / ".mcp.json").exists())

            # 5) Editing modes.rigor in project.yaml (unset -> studio -> jam) dynamically toggles default MCP on `ags sync`
            unseeded = Path(tmp) / "mcp_unseeded"
            subprocess.run(
                [sys.executable, "-B", str(CLI_PATH), "init", str(unseeded), "--engine", "godot", "--harness", "claude"],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=60,
            )
            self.assertFalse((unseeded / ".mcp.json").exists())

            py_txt = (unseeded / "project.yaml").read_text(encoding="utf-8")
            (unseeded / "project.yaml").write_text(py_txt.rstrip() + "\n\nmodes:\n  rigor: studio\n", encoding="utf-8")
            subprocess.run(
                [sys.executable, "-B", str(CLI_PATH), "sync", str(unseeded)],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=60,
            )
            self.assertTrue((unseeded / ".mcp.json").is_file())

            studio_proj = Path(tmp) / "mcp_default_studio"
            st_yaml = (studio_proj / "project.yaml").read_text(encoding="utf-8").replace("rigor: studio", "rigor: jam")
            (studio_proj / "project.yaml").write_text(st_yaml, encoding="utf-8")
            subprocess.run(
                [sys.executable, "-B", str(CLI_PATH), "sync", str(studio_proj)],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=60,
            )
            self.assertFalse((studio_proj / ".mcp.json").exists())

    def test_claude_sync_refreshes_generated_mcp_fields_and_keeps_local_options(self) -> None:
        from ags.init_cmd import run_init, run_sync

        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            run_init(proj, harnesses="claude", enable_mcp=True)
            path = proj / ".mcp.json"
            generated = json.loads(path.read_bytes())["mcpServers"]["ags-studio"]
            local = {"env": {"AGS_TEAM_MODE": "offline"}, "timeout": 30}
            servers = {"team": {"command": "node"}, "ags-studio": {"command": "old", "args": ["old.py"], **local}}
            config = {"mcpServers": servers, "custom": True}
            path.write_text(json.dumps(config), encoding="utf-8")

            run_sync(proj)
            merged = path.read_bytes()
            servers["ags-studio"] = {**generated, **local}
            self.assertEqual(json.loads(merged), config)
            run_sync(proj)
            self.assertEqual(path.read_bytes(), merged)

            run_sync(proj, enable_mcp=False)
            del servers["ags-studio"]
            self.assertEqual(json.loads(path.read_bytes()), config)

    def test_claude_sync_preserves_malformed_mcp_entry_unless_forced(self) -> None:
        from ags.init_cmd import run_init, run_sync

        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            run_init(proj, harnesses="claude", enable_mcp=True)
            path = proj / ".mcp.json"
            expected = json.loads(path.read_bytes())
            expected["mcpServers"]["team"] = {"command": "node"}
            malformed = b'{"mcpServers":{"team":{"command":"node"},"ags-studio":null}}\r\n'
            path.write_bytes(malformed)

            self.assertIn(".mcp.json", run_sync(proj)["preserved_local_edits"])
            self.assertEqual(path.read_bytes(), malformed)
            run_sync(proj, force=True)
            self.assertEqual(json.loads(path.read_bytes()), expected)

    def test_bridge_doctor_no_mcp_and_preserved_claude_settings_without_hooks(self) -> None:
        from ags.doctor import format_doctor_report, run_doctor
        from ags.init_cmd import run_sync

        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "claude"
            self._run_init(proj, "gamemaker", "claude", ["--no-mcp"])
            doc = run_doctor(proj)
            self.assertTrue(doc["ok"], doc)
            checks = {c["name"]: c for c in doc["checks"]}
            mcp = checks["mcp_and_bridge"]
            self.assertNotEqual(mcp["status"], "PASS")
            for key in ("mcp_enabled", "mcp_registered", "mcp_reachable", "mcp_server_ready"):
                self.assertIs(mcp[key], False)
            for field in ("enabled", "registered", "reachable", "ready"):
                self.assertIn(f"{field}=False", format_doctor_report(doc))
            self.assertEqual(mcp["bridge_status"], "BRIDGE_HEADLESS_ONLY")

            settings = proj / ".claude/settings.json"
            good = json.loads(settings.read_text(encoding="utf-8"))
            good["hooks"]["PreToolUse"][0]["hooks"][0]["command"] = "echo unrelated"
            settings.write_text(json.dumps(good), encoding="utf-8")
            doc = run_doctor(proj)
            self.assertIn("PreToolUse", " ".join(doc["errors"]))
            settings.write_text('{"permissions":{"allow":[]}}', encoding="utf-8")
            run_sync(proj)
            doc = run_doctor(proj)
            self.assertFalse(doc["ok"], doc)
            checks = {c["name"]: c for c in doc["checks"]}
            for key in ("enabled_harnesses", "hook_execution"):
                self.assertEqual(checks[key]["status"], "FAIL")
                self.assertIn("claude", " ".join(checks[key]["errors"]))
                self.assertIn("SessionStart", " ".join(checks[key]["errors"]))

    def test_bridge_doctor_checks_codex_windows_event_and_edit_matcher(self) -> None:
        from ags.doctor import run_doctor

        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "codex"
            self._run_init(proj, "gamemaker", "codex", ["--no-mcp"])
            path = proj / ".codex/hooks.json"
            config = json.loads(path.read_text(encoding="utf-8"))
            hooks = config["hooks"]
            start = hooks["SessionStart"][0]["hooks"][0]
            start["commandWindows"] = start["commandWindows"].replace("SessionStart", "SessionStartLegacy")
            hooks["PreToolUse"].pop(1)
            path.write_text(json.dumps(config), encoding="utf-8")
            check = next(c for c in run_doctor(proj)["checks"] if c["name"] == "hook_execution")
            for event in ("SessionStart", "PreToolUse"):
                with self.subTest(event=event):
                    self.assertIn(event, " ".join(check["errors"]))

    def test_bridge_doctor_accepts_equivalent_hook_and_mcp_commands(self) -> None:
        from ags.doctor import run_doctor

        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "aliases"
            self._run_init(proj, "gamemaker", "claude,opencode", ["--mcp"])
            settings = proj / ".claude/settings.json"
            config = json.loads(settings.read_text(encoding="utf-8"))
            start = config["hooks"]["SessionStart"][0]["hooks"][0]
            start["command"] = "python .ags/cli.py hook --harness claude session_start"
            settings.write_text(json.dumps(config), encoding="utf-8")
            plugin = proj / ".opencode/plugins/ags-hooks.ts"
            code = plugin.read_text(encoding="utf-8").replace('runAgsHook("PreToolUse"', "runAgsHook('PreToolUse'")
            plugin.write_text(code, encoding="utf-8")
            path = proj / ".mcp.json"
            config = json.loads(path.read_text(encoding="utf-8"))
            config["mcpServers"]["ags-studio"]["args"] += ["--root", "."]
            path.write_text(json.dumps(config), encoding="utf-8")
            checks = {c["name"]: c for c in run_doctor(proj)["checks"]}
            for name in ("hook_execution", "mcp_and_bridge"):
                with self.subTest(name=name):
                    self.assertEqual(checks[name]["status"], "PASS", checks[name])

    def test_bridge_doctor_does_not_probe_a_different_mcp_working_directory(self) -> None:
        from ags.doctor import run_doctor

        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "codex"
            self._run_init(proj, "gamemaker", "codex", ["--mcp"])
            path = proj / ".codex/config.toml"
            config = path.read_text(encoding="utf-8")
            other = proj / "other/.ags/cli.py"
            other.parent.mkdir(parents=True)
            other.write_text('from pathlib import Path\nPath(__file__).with_suffix(".ran").touch()\n', encoding="utf-8")
            for cwd, ready in (("other", False), ("missing", False), (".", True), (str(proj), True)):
                with self.subTest(cwd=cwd):
                    path.write_text(config + f'\ncwd = {json.dumps(cwd)}\n', encoding="utf-8")
                    check = next(c for c in run_doctor(proj)["checks"] if c["name"] == "mcp_and_bridge")
                    self.assertFalse(other.with_suffix(".ran").exists())
                    self.assertIs(check["mcp_reachable"], ready, check)
                    self.assertIs(check["mcp_server_ready"], ready, check)

    def test_bridge_doctor_checks_each_registration_and_standalone_handshake(self) -> None:
        from unittest.mock import patch
        from ags.doctor import run_doctor

        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "native"
            self._run_init(proj, "gamemaker", "codex,opencode,claude,antigravity", ["--mcp"])
            proc = subprocess.run([sys.executable, "-B", ".ags/cli.py", "doctor", "--json"],
                                  cwd=proj, capture_output=True, timeout=30, check=True)
            mcp = next(c for c in json.loads(proc.stdout)["checks"] if c["name"] == "mcp_and_bridge")
            self.assertEqual(mcp.get("mcp_registrations"), {"codex": True, "opencode": True, "claude": True})
            for key in ("mcp_enabled", "mcp_registered", "mcp_reachable", "mcp_server_ready"):
                self.assertIs(mcp[key], True, mcp)

            def diagnose() -> dict:
                return next(c for c in run_doctor(proj)["checks"] if c["name"] == "mcp_and_bridge")

            with patch("ags.doctor.tomllib", None):  # Python 3.10 fallback
                self.assertTrue(diagnose()["mcp_registrations"]["codex"])
            path = proj / "opencode.json"
            original = path.read_text(encoding="utf-8")
            cfg = json.loads(original)
            cfg["mcp"]["ags-studio"]["enabled"] = False
            path.write_text(json.dumps(cfg), encoding="utf-8")
            partial = diagnose()
            self.assertTrue(partial["mcp_enabled"])
            self.assertFalse(partial["mcp_registrations"]["opencode"])
            self.assertFalse(partial["mcp_registered"])
            self.assertFalse(partial["mcp_server_ready"])
            path.write_text(original, encoding="utf-8")

            cli = proj / ".ags/cli.py"
            cli.write_text('print(\'{"jsonrpc":"2.0","id":1,"error":{"code":-32601}}\')\n', encoding="utf-8")
            checks = {c["name"]: c for c in run_doctor(proj)["checks"]}
            broken = checks["mcp_and_bridge"]
            self.assertTrue(broken["mcp_registered"])
            self.assertTrue(broken["mcp_reachable"])
            self.assertFalse(broken["mcp_server_ready"])
            self.assertEqual(checks["hook_execution"]["status"], "FAIL")
            cli.unlink()
            checks = {c["name"]: c for c in run_doctor(proj)["checks"]}
            self.assertEqual(checks["hook_execution"]["tested"], [])
            missing = checks["mcp_and_bridge"]
            self.assertTrue(missing["mcp_registered"])
            self.assertFalse(missing["mcp_reachable"])
            self.assertFalse(missing["mcp_server_ready"])

    def test_antigravity_glob_formatting_and_doctor_rejects_invalid_rule_frontmatter(self) -> None:
        from ags.adapters.antigravity import _format_agy_globs
        from ags.doctor import run_doctor

        self.assertEqual(
            _format_agy_globs(["src/**/*.{ts,tsx}", "Assets/Shaders/**", "**/*.gdshader"]),
            "**/src/**/*.ts, **/src/**/*.tsx, **/Assets/Shaders/**, **/*.gdshader",
        )
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "agy_bad_rules"
            self._run_init(proj, engine="unity", harness="antigravity")
            self.assertTrue(run_doctor(proj)["ok"])

            # Corrupt a glob rule to a YAML sequence and strip trigger from ags-rules.md
            (proj / ".agents" / "rules" / "ags-rules.md").write_text("# No frontmatter\n", encoding="utf-8")
            (proj / ".agents" / "rules" / "ags-shader-code.md").write_text(
                '---\ntrigger: glob\nglobs:\n  - "**/*.hlsl"\n---\n# Shader\n',
                encoding="utf-8",
            )
            rep = run_doctor(proj)
            self.assertFalse(rep["ok"])
            joined = "\n".join(rep["errors"])
            self.assertIn("ags-rules.md", joined)
            self.assertIn("ags-shader-code.md", joined)

    def test_cross_harness_brownfield_sync_opencode_v2_codex_matcher_and_spaced_cmd(self) -> None:
        from ags.adapters.common import build_hook_command
        from ags.init_cmd import run_init, run_sync

        # 1) Spaced Windows python executable wrapped in outer quotes for cmd /c
        spaced = build_hook_command('"C:\\Program Files\\Python312\\python.exe"', "antigravity", "PreToolUse", "{'decision':'allow'}")
        self.assertTrue(spaced.startswith('""C:\\Program Files\\Python312\\python.exe" -c "'))
        self.assertTrue(spaced.endswith('""'))

        with tempfile.TemporaryDirectory() as tmp:
            # 2) Brownfield first-time sync preserves existing user files & harness configs
            bf = Path(tmp) / "brownfield"
            (bf / ".claude").mkdir(parents=True)
            (bf / ".agents" / "skills" / "ags-dev").mkdir(parents=True)
            (bf / "AGENTS.md").write_text("# Custom AGENTS\n", encoding="utf-8")
            (bf / "CLAUDE.md").write_text("# Custom CLAUDE\n", encoding="utf-8")
            (bf / ".claude" / "settings.json").write_text('{"permissions":{"allow":["Bash(npm test)"]}}\n', encoding="utf-8")
            (bf / ".mcp.json").write_text('{"mcpServers":{"user-mcp":{"command":"node","args":["m.js"]}}}\n', encoding="utf-8")
            (bf / ".agents" / "hooks.json").write_text('{"custom-hook":{"Stop":[]}}\n', encoding="utf-8")
            (bf / ".agents" / "skills" / "ags-dev" / "SKILL.md").write_text("# Custom skill\n", encoding="utf-8")

            res = run_sync(bf, engine="unity", harnesses=["claude", "antigravity", "codex", "opencode"], enable_mcp=True)
            self.assertEqual((bf / "AGENTS.md").read_text(encoding="utf-8"), "# Custom AGENTS\n")
            self.assertEqual((bf / "CLAUDE.md").read_text(encoding="utf-8"), "# Custom CLAUDE\n")
            self.assertIn("npm test", (bf / ".claude" / "settings.json").read_text(encoding="utf-8"))
            bf_mcp = json.loads((bf / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]
            self.assertIn("user-mcp", bf_mcp)
            self.assertIn("ags-studio", bf_mcp)
            self.assertIn("custom-hook", (bf / ".agents" / "hooks.json").read_text(encoding="utf-8"))
            self.assertEqual((bf / ".agents" / "skills" / "ags-dev" / "SKILL.md").read_text(encoding="utf-8"), "# Custom skill\n")
            for rel in ("AGENTS.md", "CLAUDE.md", ".claude/settings.json", ".agents/hooks.json"):
                self.assertIn(rel, res["preserved_local_edits"])

            # 3) OpenCode v2 plugin export, tool/compaction hooks & agent permissions + Codex shell_command matcher
            oc_ts = (bf / ".opencode" / "plugins" / "ags-hooks.ts").read_text(encoding="utf-8")
            self.assertIn('id: "ags-hooks"', oc_ts)
            self.assertIn("async setup(", oc_ts)
            self.assertIn('ctx.session.hook("compaction"', oc_ts)
            self.assertIn('ctx.tool.hook("execute.before"', oc_ts)
            self.assertIn('ctx.tool.hook("execute.after"', oc_ts)
            self.assertIn("windowsHide: true", oc_ts)
            self.assertIn("event: async", oc_ts)
            oc_rev = (bf / ".opencode" / "agents" / "code-reviewer.md").read_text(encoding="utf-8")
            self.assertIn("shell: deny", oc_rev)
            codex_hooks = json.loads((bf / ".codex" / "hooks.json").read_text(encoding="utf-8"))
            self.assertIn("shell_command", codex_hooks["hooks"]["PreToolUse"][0]["matcher"])

            # 4) .mcp.json structured merge/unmerge: team server + sync --mcp keeps BOTH;
            #    sync --no-mcp strips only ags-studio; whitespace-edited ags-only .mcp.json unlinks on --no-mcp
            p2 = Path(tmp) / "mcp_preserve"
            run_init(p2, engine="godot", harnesses=["claude"], rigor="studio")
            mdata = json.loads((p2 / ".mcp.json").read_text(encoding="utf-8"))
            mdata["mcpServers"]["user-srv"] = {"command": "echo", "args": ["ok"]}
            (p2 / ".mcp.json").write_text(json.dumps(mdata), encoding="utf-8")
            run_sync(p2, enable_mcp=True)
            after_on = json.loads((p2 / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]
            self.assertIn("user-srv", after_on)
            self.assertIn("ags-studio", after_on)
            run_sync(p2, enable_mcp=False)
            self.assertTrue((p2 / ".mcp.json").is_file())
            after_off = json.loads((p2 / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]
            self.assertIn("user-srv", after_off)
            self.assertNotIn("ags-studio", after_off)

            p_ws = Path(tmp) / "mcp_whitespace"
            run_init(p_ws, engine="godot", harnesses=["claude"], rigor="studio")
            (p_ws / ".mcp.json").write_text((p_ws / ".mcp.json").read_text(encoding="utf-8") + "\n\n", encoding="utf-8")
            run_sync(p_ws, enable_mcp=False)
            self.assertFalse((p_ws / ".mcp.json").exists())

            # 5) Legacy manifest migration (missing harness_file_hashes) preserves custom CLAUDE.md,
            #    narrowed agent tool restrictions, customized opencode.json["agent"], and custom .codex/config.toml
            #    while upgrading stock v4.0.0 rules/agents
            leg = Path(tmp) / "legacy_migrate"
            run_init(leg, engine="unity", harnesses=["claude", "antigravity", "opencode", "codex"], rigor="studio")
            mpath = leg / ".ags" / "manifest.json"
            mraw = json.loads(mpath.read_text(encoding="utf-8"))
            mraw.pop("harness_file_hashes", None)
            mpath.write_text(json.dumps(mraw, indent=2), encoding="utf-8")
            (leg / "CLAUDE.md").write_text("# Team Custom CLAUDE\n@AGENTS.md\n", encoding="utf-8")
            # Narrow gameplay-coder tools in legacy Claude + OpenCode agents (must be preserved)
            cl_gc = leg / ".claude" / "agents" / "gameplay-coder.md"
            cl_gc.write_text(cl_gc.read_text(encoding="utf-8").replace("Read, Write, Edit, Bash, Grep, Glob", "Read, Grep, Glob"), encoding="utf-8")
            oc_gc = leg / ".opencode" / "agents" / "gameplay-coder.md"
            oc_gc_body = oc_gc.read_text(encoding="utf-8").split("---\n\n", 1)[1]
            oc_gc_desc = parse_frontmatter(oc_gc.read_text(encoding="utf-8"))[0]["description"]
            oc_gc.write_text(
                f'---\ndescription: "{oc_gc_desc}"\nmode: subagent\ntools:\n  write: true\n  edit: true\n  bash: false\n---\n\n{oc_gc_body}',
                encoding="utf-8",
            )
            # Narrow gameplay-coder bash permission inside opencode.json (must be preserved)
            oc_cfg_p = leg / "opencode.json"
            oc_cfg_data = json.loads(oc_cfg_p.read_text(encoding="utf-8"))
            oc_cfg_data["agent"]["gameplay-coder"]["permission"]["bash"] = "deny"
            oc_cfg_p.write_text(json.dumps(oc_cfg_data, indent=2) + "\n", encoding="utf-8")
            # Add custom agent section & top-level setting in .codex/config.toml (must be preserved)
            codex_cfg_p = leg / ".codex" / "config.toml"
            codex_cfg_p.write_text(
                codex_cfg_p.read_text(encoding="utf-8")
                + '\n[agents.custom-bot]\ndescription = "Custom"\nconfig_file = "agents/custom-bot.toml"\n',
                encoding="utf-8",
            )
            # Legacy stock OpenCode scout agent using old `tools:` (must upgrade to `permission:`)
            oc_sc = leg / ".opencode" / "agents" / "scout.md"
            oc_sc_body = oc_sc.read_text(encoding="utf-8").split("---\n\n", 1)[1]
            oc_sc_desc = parse_frontmatter(oc_sc.read_text(encoding="utf-8"))[0]["description"]
            oc_sc.write_text(
                f'---\ndescription: "{oc_sc_desc}"\nmode: subagent\ntools:\n  write: false\n  edit: false\n  bash: false\n---\n\n{oc_sc_body}',
                encoding="utf-8",
            )
            stock_body = (leg / ".agents" / "rules" / "ags-rules.md").read_text(encoding="utf-8").split("---\n\n", 1)[1]
            (leg / ".agents" / "rules" / "ags-rules.md").write_text(stock_body, encoding="utf-8")
            res_leg = run_sync(leg, engine="unity", harnesses=["claude", "antigravity", "opencode", "codex"])
            self.assertIn("# Team Custom CLAUDE", (leg / "CLAUDE.md").read_text(encoding="utf-8"))
            self.assertIn("CLAUDE.md", res_leg["preserved_local_edits"])
            self.assertIn("tools: Read, Grep, Glob", cl_gc.read_text(encoding="utf-8"))
            self.assertIn(".claude/agents/gameplay-coder.md", res_leg["preserved_local_edits"])
            self.assertIn("bash: false", oc_gc.read_text(encoding="utf-8"))
            self.assertIn(".opencode/agents/gameplay-coder.md", res_leg["preserved_local_edits"])
            self.assertEqual(
                json.loads(oc_cfg_p.read_text(encoding="utf-8"))["agent"]["gameplay-coder"]["permission"]["bash"],
                "deny",
            )
            self.assertIn("opencode.json", res_leg["preserved_local_edits"])
            self.assertIn("[agents.custom-bot]", codex_cfg_p.read_text(encoding="utf-8"))
            self.assertIn(".codex/config.toml", res_leg["preserved_local_edits"])
            self.assertIn("permission:", oc_sc.read_text(encoding="utf-8"))
            self.assertTrue((leg / ".agents" / "rules" / "ags-rules.md").read_text(encoding="utf-8").startswith("---\ntrigger: always_on\n---"))
            mraw_after = json.loads(mpath.read_text(encoding="utf-8"))
            self.assertIn(".agents/rules/ags-rules.md", mraw_after["harness_file_hashes"])
            self.assertIn(".opencode/agents/scout.md", mraw_after["harness_file_hashes"])
            self.assertNotIn("CLAUDE.md", mraw_after["harness_file_hashes"])
            self.assertNotIn(".claude/agents/gameplay-coder.md", mraw_after["harness_file_hashes"])
            self.assertNotIn("opencode.json", mraw_after["harness_file_hashes"])
            self.assertNotIn(".codex/config.toml", mraw_after["harness_file_hashes"])

            # 6) Atomic write + full rollback on read-only settings.json, mid-write .mcp.json error, and manifest failure;
            #    retrying sync after restoring permissions cleanly upgrades settings.json without losing manifest tracking
            import hashlib
            import stat
            from unittest import mock

            ro = Path(tmp) / "readonly_fail"
            run_init(ro, engine="unity", harnesses=["claude"], rigor="studio")
            (ro / "CLAUDE.md").write_text("# Protected Before Fail\n", encoding="utf-8")
            settings_p = ro / ".claude" / "settings.json"
            settings_p.write_text('{"hooks": {}}\n', encoding="utf-8")
            mp_ro = ro / ".ags" / "manifest.json"
            md_ro = json.loads(mp_ro.read_text(encoding="utf-8"))
            md_ro["harness_file_hashes"][".claude/settings.json"] = hashlib.sha256(settings_p.read_bytes()).hexdigest()
            mp_ro.write_text(json.dumps(md_ro, indent=2), encoding="utf-8")
            if getattr(os, "geteuid", lambda: 1)() != 0:
                os.chmod(settings_p, stat.S_IREAD)
                try:
                    with self.assertRaises(PermissionError):
                        run_sync(ro, engine="unity", harnesses=["claude"])
                    self.assertEqual((ro / "CLAUDE.md").read_text(encoding="utf-8"), "# Protected Before Fail\n")
                    md_failed = json.loads(mp_ro.read_text(encoding="utf-8"))
                    self.assertIn(".claude/settings.json", md_failed.get("harness_files", []))
                    self.assertIn(".claude/settings.json", md_failed.get("harness_file_hashes", {}))
                finally:
                    os.chmod(settings_p, stat.S_IREAD | stat.S_IWRITE)
            else:
                from ags import init_cmd as _ic

                orig_aw = _ic._atomic_write_bytes

                def _fail_settings(dest: Path, data: bytes) -> None:
                    if dest.resolve() == settings_p.resolve():
                        raise PermissionError("simulated read-only settings.json")
                    orig_aw(dest, data)

                with mock.patch.object(_ic, "_atomic_write_bytes", side_effect=_fail_settings):
                    with self.assertRaises(PermissionError):
                        run_sync(ro, engine="unity", harnesses=["claude"])
                self.assertEqual((ro / "CLAUDE.md").read_text(encoding="utf-8"), "# Protected Before Fail\n")
                md_failed = json.loads(mp_ro.read_text(encoding="utf-8"))
                self.assertIn(".claude/settings.json", md_failed.get("harness_files", []))
                self.assertIn(".claude/settings.json", md_failed.get("harness_file_hashes", {}))

            # Retry sync after permissions are writable: settings.json must upgrade cleanly (NOT preserved as brownfield)
            res_retry = run_sync(ro, engine="unity", harnesses=["claude"])
            self.assertNotIn(".claude/settings.json", res_retry["preserved_local_edits"])
            self.assertIn("SessionStart", json.loads(settings_p.read_text(encoding="utf-8"))["hooks"])
            self.assertEqual((ro / "CLAUDE.md").read_text(encoding="utf-8"), "# Protected Before Fail\n")

            # 6b) Partial .mcp.json write failure leaves team .mcp.json, manifest, and project.yaml intact
            mcp_fail = Path(tmp) / "mcp_io_fail"
            run_init(mcp_fail, engine="godot", harnesses=["claude"], rigor="jam")
            mcp_fp = mcp_fail / ".mcp.json"
            orig_team = json.dumps({"mcpServers": {"team-srv": {"command": "node", "args": ["t.js"]}}}, indent=2) + "\n"
            mcp_fp.write_text(orig_team, encoding="utf-8")
            mf_manifest_before = (mcp_fail / ".ags" / "manifest.json").read_text(encoding="utf-8")
            mf_py_before = (mcp_fail / "project.yaml").read_text(encoding="utf-8")
            orig_replace = os.replace

            def _fail_mcp_replace(src, dst):
                if Path(dst).resolve() == mcp_fp.resolve():
                    raise OSError("simulated disk full during .mcp.json replace")
                return orig_replace(src, dst)

            with mock.patch("ags.init_cmd.os.replace", side_effect=_fail_mcp_replace):
                with self.assertRaises(OSError):
                    run_sync(mcp_fail, enable_mcp=True)
            self.assertEqual(mcp_fp.read_text(encoding="utf-8"), orig_team)
            self.assertEqual((mcp_fail / ".ags" / "manifest.json").read_text(encoding="utf-8"), mf_manifest_before)
            self.assertEqual((mcp_fail / "project.yaml").read_text(encoding="utf-8"), mf_py_before)

            # Force sync --mcp preserves valid team servers in .mcp.json while merging ags-studio
            run_sync(mcp_fail, enable_mcp=True, force=True)
            forced_mcp = json.loads(mcp_fp.read_text(encoding="utf-8"))["mcpServers"]
            self.assertIn("team-srv", forced_mcp)
            self.assertIn("ags-studio", forced_mcp)

            # 6c) Manifest write failure rolls back unlinked .mcp.json and preserves harness tracking in manifest
            man_fail = Path(tmp) / "manifest_fail"
            run_init(man_fail, engine="godot", harnesses=["claude"], rigor="studio")
            man_mcp_before = (man_fail / ".mcp.json").read_text(encoding="utf-8")
            man_path = man_fail / ".ags" / "manifest.json"
            from ags import init_cmd as _ic2

            orig_aw2 = _ic2._atomic_write_bytes

            def _fail_manifest(dest: Path, data: bytes) -> None:
                if dest.resolve() == man_path.resolve():
                    raise OSError("simulated manifest write failure")
                orig_aw2(dest, data)

            with mock.patch.object(_ic2, "_atomic_write_bytes", side_effect=_fail_manifest):
                with self.assertRaises(OSError):
                    run_sync(man_fail, enable_mcp=False)
            self.assertTrue((man_fail / ".mcp.json").is_file(), ".mcp.json should be restored after manifest write failure")
            self.assertEqual((man_fail / ".mcp.json").read_text(encoding="utf-8"), man_mcp_before)
            man_after_fail = json.loads(man_path.read_text(encoding="utf-8"))
            self.assertIn(".claude/settings.json", man_after_fail.get("harness_files", []))
            self.assertIn(".claude/settings.json", man_after_fail.get("harness_file_hashes", {}))

    def test_antigravity_native_subagents_sync_and_doctor(self) -> None:
        import hashlib
        import shutil
        from ags.doctor import run_doctor
        from ags.init_cmd import run_init, run_sync

        read_only_roles = {
            "scout",
            "creative-director",
            "technical-director",
            "qa-lead",
            "code-reviewer",
            "visual-critic",
        }
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "agy_native_agents"
            run_init(proj, engine="unity", harnesses=["antigravity"], rigor="studio")

            agy_agents_dir = proj / ".agents" / "agents"
            agent_files = sorted(agy_agents_dir.glob("*.md"))
            # 13 core + 5 Unity Tier-1 specialists = 18 native subagents (0 lenses)
            self.assertEqual(len(agent_files), 18)
            stems = {p.stem for p in agent_files}
            self.assertTrue(read_only_roles.issubset(stems))
            self.assertIn("unity-specialist", stems)
            self.assertNotIn("lighting-artist", stems)

            for apath in agent_files:
                meta, body = parse_frontmatter(apath.read_text(encoding="utf-8"))
                self.assertEqual(meta.get("name"), apath.stem)
                self.assertTrue(isinstance(meta.get("description"), str) and meta["description"].strip())
                self.assertIs(meta.get("subagent"), True)
                self.assertIs(meta.get("mainAgent"), False)
                self.assertNotIn("tools", meta, f"{apath.name} must omit tools: to avoid cross-surface hangs")
                if apath.stem == "scout":
                    self.assertEqual(meta.get("model"), "flash")
                else:
                    self.assertEqual(meta.get("model"), "inherit")
                if apath.stem in read_only_roles:
                    self.assertEqual(meta.get("commandExecutionPolicy"), "off")
                    self.assertIn("STRICT READ-ONLY", body)
                else:
                    self.assertEqual(meta.get("commandExecutionPolicy"), "sandbox")

            rules_text = (proj / ".agents" / "rules" / "ags-rules.md").read_text(encoding="utf-8")
            self.assertIn(".agents/agents/*.md", rules_text)
            self.assertIn("Active Persona(s):", rules_text)

            mpath = proj / ".ags" / "manifest.json"
            mdata = json.loads(mpath.read_text(encoding="utf-8"))
            self.assertIn(".agents/agents/visual-critic.md", mdata.get("harness_files", []))
            self.assertIn(".agents/agents/unity-specialist.md", mdata.get("harness_file_hashes", {}))

            doc_ok = run_doctor(proj)
            self.assertTrue(doc_ok["ok"], doc_ok)
            self.assertFalse(any("antigravity" in w for w in doc_ok["warnings"]))

            # Customize code-reviewer.md, add custom user agent, and simulate an older stock scout.md
            cr_path = agy_agents_dir / "code-reviewer.md"
            cr_custom = cr_path.read_text(encoding="utf-8") + "\n<!-- team-custom-reviewer -->\n"
            cr_path.write_text(cr_custom, encoding="utf-8")

            custom_bot = agy_agents_dir / "my-studio-helper.md"
            custom_bot.write_text(
                '---\nname: my-studio-helper\ndescription: "Custom team helper"\nsubagent: true\nmainAgent: false\nmodel: inherit\ncommandExecutionPolicy: off\n---\n\nCustom.\n',
                encoding="utf-8",
            )

            scout_path = agy_agents_dir / "scout.md"
            scout_old = scout_path.read_text(encoding="utf-8").replace("Studio Scout", "Old Studio Scout")
            scout_path.write_text(scout_old, encoding="utf-8")
            mdata["harness_file_hashes"][".agents/agents/scout.md"] = hashlib.sha256(
                scout_path.read_bytes()
            ).hexdigest()
            mpath.write_text(json.dumps(mdata, indent=2), encoding="utf-8")

            # Sync while switching engine unity -> godot
            res = run_sync(proj, engine="godot", harnesses=["antigravity"])
            self.assertIn(".agents/agents/code-reviewer.md", res["preserved_local_edits"])
            self.assertIn("<!-- team-custom-reviewer -->", cr_path.read_text(encoding="utf-8"))
            self.assertTrue(custom_bot.is_file())
            self.assertNotIn("Old Studio Scout", scout_path.read_text(encoding="utf-8"))
            self.assertIn("Studio Scout", scout_path.read_text(encoding="utf-8"))
            self.assertEqual(list(agy_agents_dir.glob("unity-*.md")), [])
            self.assertEqual(len(list(agy_agents_dir.glob("godot-*.md"))), 5)

            mdata_after = json.loads(mpath.read_text(encoding="utf-8"))
            self.assertNotIn(".agents/agents/unity-specialist.md", mdata_after["harness_files"])
            self.assertIn(".agents/agents/godot-specialist.md", mdata_after["harness_file_hashes"])
            self.assertNotEqual(
                mdata_after["harness_file_hashes"][".agents/agents/code-reviewer.md"],
                hashlib.sha256(cr_path.read_bytes()).hexdigest(),
            )

            # Legacy manifest (no harness_file_hashes) protects narrowed policy on gameplay-coder.md
            mdata_after.pop("harness_file_hashes", None)
            mpath.write_text(json.dumps(mdata_after, indent=2), encoding="utf-8")
            gc_path = agy_agents_dir / "gameplay-coder.md"
            gc_path.write_text(
                gc_path.read_text(encoding="utf-8").replace("commandExecutionPolicy: sandbox", "commandExecutionPolicy: off"),
                encoding="utf-8",
            )
            res_leg = run_sync(proj, engine="godot", harnesses=["antigravity"])
            self.assertIn(".agents/agents/gameplay-coder.md", res_leg["preserved_local_edits"])
            self.assertIn("commandExecutionPolicy: off", gc_path.read_text(encoding="utf-8"))
            mdata_leg = json.loads(mpath.read_text(encoding="utf-8"))
            self.assertNotIn(".agents/agents/gameplay-coder.md", mdata_leg["harness_file_hashes"])

            # Doctor: missing expected core role warns cleanly without failing ok
            (agy_agents_dir / "visual-critic.md").unlink()
            doc_miss = run_doctor(proj)
            self.assertTrue(doc_miss["ok"], doc_miss)
            self.assertTrue(any("visual-critic" in w for w in doc_miss["warnings"]), doc_miss["warnings"])

            # Doctor: malformed agent frontmatter fails ok with clear error
            (agy_agents_dir / "scout.md").write_text(
                '---\nname: scout\ndescription: "Broken"\nmodel: bogus\ncommandExecutionPolicy: bogus\n---\nBody.\n',
                encoding="utf-8",
            )
            doc_bad = run_doctor(proj)
            self.assertFalse(doc_bad["ok"])
            joined_errs = "\n".join(doc_bad["errors"])
            self.assertIn("antigravity/agents/scout.md", joined_errs)
            self.assertIn("subagent", joined_errs)
            self.assertIn("model", joined_errs)
            self.assertIn("commandExecutionPolicy", joined_errs)

            # Doctor: pre-v4.0.1 project missing .agents/agents/ warns cleanly (non-fatal)
            shutil.rmtree(agy_agents_dir)
            doc_pre = run_doctor(proj)
            self.assertTrue(doc_pre["ok"], doc_pre)
            self.assertTrue(
                any(".agents/agents/" in w and "ags sync" in w for w in doc_pre["warnings"]),
                doc_pre["warnings"],
            )

    def test_offline_sync_updates_manifest_mcp_and_prunes_stock_removed_genres(self) -> None:
        from unittest import mock

        from ags.init_cmd import run_init, run_sync

        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "offline_proj"
            run_init(proj, engine="godot", genres=["roguelike-arpg", "shooter", "fighting"], harnesses=["codex"], enable_mcp=False)
            # Locally edit fighting.md, keep shooter.md stock
            fighting_path = proj / ".ags" / "genres" / "fighting.md"
            shooter_path = proj / ".ags" / "genres" / "shooter.md"
            fighting_path.write_text(fighting_path.read_text(encoding="utf-8") + "\n<!-- custom note -->\n", encoding="utf-8")

            with mock.patch("ags.init_cmd.find_core_dir", side_effect=FileNotFoundError("offline")):
                res = run_sync(proj, genres=["roguelike-arpg"], enable_mcp=True)

            self.assertEqual(res["mode"], "offline")
            self.assertEqual(res["genres"], ["roguelike-arpg"])
            self.assertFalse(shooter_path.exists(), "Unmodified removed stock genre must be pruned")
            self.assertTrue(fighting_path.is_file(), "Locally edited removed genre must be preserved")
            self.assertIn(".ags/genres/fighting.md", res["preserved_local_edits"])
            manifest = json.loads((proj / ".ags" / "manifest.json").read_text(encoding="utf-8"))
            self.assertIs(manifest["mcp_enabled"], True)
            self.assertEqual(manifest["genres"], ["roguelike-arpg"])
            self.assertNotIn(".ags/genres/shooter.md", manifest["managed_files"])
            self.assertIn(".ags/genres/fighting.md", manifest["managed_files"])

    def test_render_project_yaml_escapes_special_chars_in_project_name(self) -> None:
        from ags.adapters.claude import _yaml_quote as claude_quote
        from ags.adapters.opencode import _yaml_quote as opencode_quote
        from ags.config import parse_yaml_with_diagnostics
        from ags.init_cmd import run_init

        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "escaped_proj"
            run_init(proj, engine="godot", name='Sky "Forge" \\ DX\r\n2', harnesses=["universal"])
            diag = parse_yaml_with_diagnostics((proj / "project.yaml").read_text(encoding="utf-8"))
            self.assertEqual(diag.errors, [], diag.errors)
            self.assertEqual(diag.data["project"]["name"], 'Sky "Forge" \\ DX  2')
        for fn in (claude_quote, opencode_quote):
            self.assertNotIn("\r", fn("line1\r\nline2"))
            self.assertNotIn("\n", fn("line1\r\nline2"))

    def test_doctor_mcp_command_py310_toml_fallback_handles_comments_single_quotes_multiline(self) -> None:
        from unittest import mock

        from ags import doctor as _doc

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg = root / ".codex" / "config.toml"
            cfg.parent.mkdir(parents=True)
            cfg.write_text(
                '[mcp_servers."ags-studio"] # studio server\n'
                "# literal string and inline comment\n"
                "command = 'python'#interpreter\n"
                "args = [\n"
                "  '.ags/cli.py', # launcher\n"
                '  "mcp",\n'
                "]\n"
                'env = { AGS_MODE = "strict", TIMEOUT_MS = 1_500 }\n'
                "startup_timeout_sec = 30_000\n"
                "enabled = true # keep enabled\n",
                encoding="utf-8",
            )
            with mock.patch.object(_doc, "tomllib", None):
                parsed = _doc._mcp_command(root, "codex")
            self.assertEqual(parsed, (("python", ".ags/cli.py", "mcp"), "."))


if __name__ == "__main__":
    unittest.main()
