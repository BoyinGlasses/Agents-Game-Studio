"""Unit tests for ags.config pure-Python YAML parser, resolver, and preflight."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ags.config import (
    ALWAYS_ASK_DEFAULT,
    find_project_root,
    load_yaml,
    parse_frontmatter,
    parse_yaml,
    parse_yaml_with_diagnostics,
    preflight,
    resolve_code_root,
    resolve_config,
    session_state_enabled,
    validate_local_scope,
)


class TestYamlParser(unittest.TestCase):
    """Test pure-Python YAML subset parsing and edge cases."""

    def test_nested_maps_lists_quotes_comments_and_nulls(self) -> None:
        raw = (
            "\ufeff# header comment\r\n"
            "schema_version: 1\r\n"
            "modes:\r\n"
            "  rigor: standard  # inline comment\r\n"
            "  review_mode: \"\"\r\n"
            "  workflow: null\r\n"
            "  automation: ~\r\n"
            "  automation_always_ask: [scope_changes, \"a, b\", 'x#y']\r\n"
            "engine:\r\n"
            "  name: \"Godot\"\r\n"
            "  version: '4.3'\r\n"
            "tags:\r\n"
            "  - core\r\n"
            "  - \"combat #v2\"\r\n"
        )
        data = parse_yaml(raw)
        self.assertEqual(data["schema_version"], 1)
        self.assertEqual(data["modes"]["rigor"], "standard")
        self.assertIsNone(data["modes"]["review_mode"])
        self.assertIsNone(data["modes"]["workflow"])
        self.assertIsNone(data["modes"]["automation"])
        self.assertEqual(
            data["modes"]["automation_always_ask"],
            ["scope_changes", "a, b", "x#y"],
        )
        self.assertEqual(data["engine"]["name"], "Godot")
        self.assertEqual(data["engine"]["version"], "4.3")
        self.assertEqual(data["tags"], ["core", "combat #v2"])

    def test_root_flow_mapping_ignores_trailing_spaces_and_comments(self) -> None:
        mapping = """{schema_version: 3, project: {name: "Game #1", tags: ['build #2']}}"""
        for suffix in ("  ", "  # local", "  # local }"):
            with self.subTest(suffix=suffix):
                diag = parse_yaml_with_diagnostics(mapping + suffix + "\n")
                self.assertEqual(diag.errors, [])
                self.assertEqual(diag.data, {"schema_version": 3, "project": {"name": "Game #1", "tags": ["build #2"]}})

    def test_commented_root_flow_mapping_reports_duplicates_and_unparsed_lines(self) -> None:
        raw = '{engine: {name: Web, "name": Godot}}  # local\n# comment\nmodes: {}\n'
        diag = parse_yaml_with_diagnostics(raw)
        self.assertIn("duplicate YAML key 'name' in inline mapping", diag.errors)
        self.assertIn("line 3: unparsed YAML after inline collection", diag.errors)

    def test_malformed_root_flow_mapping_keeps_syntax_errors(self) -> None:
        for raw, error in (
            ("{schema_version: 3, engine: {name: Godot}  # missing brace", "unclosed '{'"),
            ('{project: {name: "Game #1}}  # local', "unclosed quote"),
            ("{genres: [shooter}  # local", "mismatched '}'"),
        ):
            with self.subTest(raw=raw):
                diag = parse_yaml_with_diagnostics(raw)
                self.assertIn(error, diag.errors[0])
                self.assertEqual(diag.data, {})

    def test_tab_indentation_captured_in_diagnostics(self) -> None:
        raw = "modes:\n\tworkflow: full\n"
        diag = parse_yaml_with_diagnostics(raw)
        self.assertEqual(diag.tab_lines, [2])
        self.assertTrue(any("TAB" in err for err in diag.errors))
        self.assertNotIn("workflow", diag.data.get("modes") or {})

    def test_inconsistent_block_indentation_has_line_diagnostics(self) -> None:
        for text, line in (
            ("key: [one]\n  other: two", 2),
            ("parent:\n    key: one\n  other: two", 3),
            ("items:\n  - one\n    - two", 3),
            ("items:\n  - name: one\n      value: two", 3),
        ):
            with self.subTest(text=text):
                errors = parse_yaml_with_diagnostics(text).errors
                self.assertRegex("; ".join(errors), rf"line {line}: .*indent")
        valid = "items:\n  -   name: one\n      values:\n        - two\n  - name: three\n    values: [four]"
        parsed = parse_yaml_with_diagnostics(valid)
        self.assertEqual(parsed.errors, [])
        self.assertEqual(parsed.data["items"], [{"name": "one", "values": ["two"]}, {"name": "three", "values": ["four"]}])

    def test_frontmatter_and_multiline_block_scalars(self) -> None:
        md = (
            "---\n"
            "name: ags-dev\n"
            "description: |\n"
            "  Line one.\n"
            "  Line two.\n"
            "---\n"
            "# Body\n"
        )
        meta, body = parse_frontmatter(md)
        self.assertEqual(meta["name"], "ags-dev")
        self.assertEqual(meta["description"], "Line one.\nLine two.")
        self.assertEqual(body, "# Body")

    def test_trailing_zero_versions_and_literal_block_blank_hash_lines(self) -> None:
        raw = (
            "engine:\n"
            "  name: Godot\n"
            "  version: 4.10\n"
            "  minor: 6.0\n"
            "  budget_ms: 16.67\n"
            "notes: |\n"
            "  First line\n"
            "\n"
            "  # Heading inside block\n"
            "  Second line\n"
            "next_key: ok\n"
        )
        data = parse_yaml(raw)
        self.assertEqual(data["engine"]["version"], "4.10")
        self.assertEqual(data["engine"]["minor"], "6.0")
        self.assertEqual(data["engine"]["budget_ms"], 16.67)
        self.assertEqual(data["notes"], "First line\n\n# Heading inside block\nSecond line")
        self.assertEqual(data["next_key"], "ok")

    def test_malformed_yaml_quoted_colons_and_chomping_indicators(self) -> None:
        valid = (
            '"http:port": 8080\n'
            "keep_block: |+\n"
            "  kept line\n"
            "indented_block: |-2\n"
            "  trimmed line\n"
        )
        ok_diag = parse_yaml_with_diagnostics(valid)
        self.assertEqual(ok_diag.errors, [])
        self.assertEqual(ok_diag.data["http:port"], 8080)
        self.assertEqual(ok_diag.data["keep_block"], "kept line\n")
        self.assertEqual(ok_diag.data["indented_block"], "trimmed line")

        broken_map = "modes:\n  :::invalid_no_key\n"
        self.assertTrue(parse_yaml_with_diagnostics(broken_map).errors)

        unclosed_list = "items: [one, two\n"
        self.assertTrue(parse_yaml_with_diagnostics(unclosed_list).errors)

        unclosed_quote = 'name: "unterminated\n'
        self.assertTrue(parse_yaml_with_diagnostics(unclosed_quote).errors)

    def test_v3_trailing_zero_float_vs_version_and_malformed_mapping_line(self) -> None:
        raw = (
            "schema_version: 2\n"
            "engine:\n"
            "  version: 6.10\n"
            "performance:\n"
            "  frame_budget_ms: 16.50\n"
            "  scale: 2.0\n"
        )
        data = parse_yaml(raw)
        self.assertEqual(data["schema_version"], 2)
        self.assertEqual(data["engine"]["version"], "6.10")
        self.assertIsInstance(data["performance"]["frame_budget_ms"], float)
        self.assertEqual(data["performance"]["frame_budget_ms"], 16.5)
        self.assertIsInstance(data["performance"]["scale"], float)
        self.assertEqual(data["performance"]["scale"], 2.0)

        dangling = "modes:\n  dangling bare words without colon\n"
        diag = parse_yaml_with_diagnostics(dangling)
        self.assertTrue(diag.errors, "Expected error for malformed mapping line without colon")

        diag_complex = parse_yaml_with_diagnostics(
            "summary: >-\n"
            "  Fast tactical\n"
            "  fighter.\n\n"
            "genres: [fighting]\n"
            "cert_targets: [steam, ps5]\n"
            "items:\n"
            '  - { name: "sword", cost: 10, "slot:id": [hero\'s_blade] }\n'
            "steps:\n"
            "  - prompt: |\n"
            "      line one\n"
            "      line two\n"
            "    mode: fast\n"
        )
        self.assertEqual(diag_complex.errors, [])
        self.assertEqual(diag_complex.data["summary"], "Fast tactical fighter.")
        self.assertEqual(diag_complex.data["genres"], ["fighting"])
        self.assertEqual(diag_complex.data["items"][0]["name"], "sword")
        self.assertEqual(diag_complex.data["items"][0]["cost"], 10)
        self.assertEqual(diag_complex.data["items"][0]["slot:id"], ["hero's_blade"])
        self.assertEqual(diag_complex.data["steps"][0]["prompt"], "line one\nline two")
        self.assertEqual(diag_complex.data["steps"][0]["mode"], "fast")


class TestConfigResolution(unittest.TestCase):
    """Test resolution precedence, rigor expansion, overrides, and null handling."""

    def test_unconfigured_defaults_use_minimal_rigor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg = resolve_config(root)
            self.assertFalse(cfg["project_configured"])
            vals = cfg["values"]
            srcs = cfg["sources"]
            self.assertEqual(vals["rigor"], "minimal")
            self.assertEqual(srcs["rigor"], "default")
            self.assertEqual(vals["automation"], "collaborative")
            self.assertEqual(srcs["automation"], "default")
            self.assertEqual(vals["performance.enforce"], "warn")
            self.assertEqual(vals["workflow"], "minimal")
            self.assertEqual(srcs["workflow"], "rigor:minimal")
            self.assertEqual(vals["docs.density"], "terse")
            self.assertEqual(vals["qa.level"], "minimal")
            self.assertEqual(vals["story_granularity"], "coarse")
            self.assertEqual(vals["review_mode"], "solo")
            self.assertEqual(vals["team.size"], "individual")
            self.assertEqual(vals["automation_always_ask"], ALWAYS_ASK_DEFAULT)
            self.assertTrue(any("project.yaml absent" in n for n in cfg["notes"]))

    def test_rigor_aliases_expand_all_six_fronted_knobs(self) -> None:
        cases = {
            "jam": ("minimal", "minimal", "terse", "minimal", "coarse", "solo", "individual"),
            "indie": ("standard", "standard", "balanced", "standard", "balanced", "lean", "individual"),
            "studio": ("full", "full", "thorough", "full", "fine", "full", "studio"),
        }
        with tempfile.TemporaryDirectory() as tmp:
            for alias, expected in cases.items():
                proj = Path(tmp) / alias
                proj.mkdir()
                (proj / "project.yaml").write_text(
                    f"modes:\n  rigor: {alias}\n",
                    encoding="utf-8",
                )
                cfg = resolve_config(proj)
                vals = cfg["values"]
                srcs = cfg["sources"]
                norm = expected[0]
                self.assertEqual(vals["rigor"], norm)
                self.assertEqual(vals["workflow"], expected[1])
                self.assertEqual(vals["docs.density"], expected[2])
                self.assertEqual(vals["qa.level"], expected[3])
                self.assertEqual(vals["story_granularity"], expected[4])
                self.assertEqual(vals["review_mode"], expected[5])
                self.assertEqual(vals["team.size"], expected[6])
                self.assertEqual(srcs["workflow"], f"rigor:{norm}")

    def test_precedence_local_over_yaml_over_rigor_and_null_fallthrough(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "production").mkdir()
            (root / "production" / "review-mode.txt").write_text("lean\n", encoding="utf-8")
            (root / "project.yaml").write_text(
                "schema_version: 1\n"
                "modes:\n"
                "  rigor: full\n"
                "  workflow: \"\"\n"
                "  review_mode: null\n"
                "docs:\n"
                "  density: terse\n"
                "testing:\n"
                "  strict:\n"
                "    logic: true\n"
                "    integration: true\n"
                "workflow_overrides:\n"
                "  system_overrides:\n"
                "    combat: minimal\n"
                "    inventory: studio\n",
                encoding="utf-8",
            )
            (root / "project.local.yaml").write_text(
                "schema_version: 1\n"
                "modes:\n"
                "  review_mode: solo\n"
                "  automation: guided\n"
                "  rigor: minimal\n"
                "testing:\n"
                "  strict:\n"
                "    logic: false\n",
                encoding="utf-8",
            )

            cfg = resolve_config(root, system="combat")
            vals = cfg["values"]
            srcs = cfg["sources"]

            # project.local.yaml wins for whitelisted settings.
            self.assertEqual(vals["review_mode"], "solo")
            self.assertEqual(srcs["review_mode"], "project.local.yaml")
            self.assertEqual(vals["automation"], "guided")
            self.assertEqual(srcs["automation"], "project.local.yaml")

            # Non-whitelisted modes.rigor in local is ignored and flagged.
            self.assertEqual(vals["rigor"], "full")
            self.assertEqual(srcs["rigor"], "project.yaml")
            self.assertIn("modes.rigor", validate_local_scope(load_yaml(root / "project.local.yaml").data))
            self.assertTrue(any("not locally overridable" in n and "modes.rigor" in n for n in cfg["notes"]))

            # Explicit docs.density in project.yaml beats rigor:full expansion.
            self.assertEqual(vals["docs.density"], "terse")
            self.assertEqual(srcs["docs.density"], "project.yaml")

            # Empty "" modes.workflow falls through to rigor:full.
            self.assertEqual(vals["workflow"], "full")
            self.assertEqual(srcs["workflow"], "rigor:full")

            # system_overrides beats project workflow for targeted system.
            self.assertEqual(cfg["system_overrides"], {"combat": "minimal", "inventory": "full"})
            self.assertEqual(cfg["effective_workflow"], "minimal")
            self.assertEqual(cfg["effective_workflow_source"], "system_overrides")

            # Deep merge on testing.strict.*
            self.assertEqual(cfg["testing_strict"]["logic"], "false")
            self.assertEqual(cfg["testing_strict"]["integration"], "true")
            self.assertIsNone(cfg["testing_strict"]["visual"])

    def test_local_null_falls_back_to_base_and_invalid_enum_falls_through(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text(
                "modes:\n"
                "  automation: autonomous\n"
                "  workflow: bogus_tier\n",
                encoding="utf-8",
            )
            (root / "project.local.yaml").write_text(
                "modes:\n"
                "  automation: null\n"
                "features:\n"
                "  session_state: off\n",
                encoding="utf-8",
            )
            cfg = resolve_config(root)
            self.assertEqual(cfg["values"]["automation"], "autonomous")
            self.assertEqual(cfg["sources"]["automation"], "project.yaml")
            self.assertEqual(cfg["values"]["workflow"], "minimal")
            self.assertEqual(cfg["sources"]["workflow"], "rigor:minimal")
            self.assertTrue(any("modes.workflow" in n and "ignored" in n for n in cfg["notes"]))
            self.assertFalse(session_state_enabled(root))

    def test_code_root_resolution_and_preflight_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text(
                "engine:\n"
                "  name: Unity\n"
                "  version: '6000.0'\n"
                "modes:\n"
                "  rigor: standard\n"
                "workflow_overrides:\n"
                "  system_overrides:\n"
                "    ai: full\n",
                encoding="utf-8",
            )
            (root / "production" / "session-state").mkdir(parents=True)
            (root / "production" / "session-state" / "active.md").write_text("line1\nline2\n", encoding="utf-8")
            (root / ".ags" / "state").mkdir(parents=True)
            (root / ".ags" / "state" / "receipt.json").write_text(
                '{"verdict": "PASS", "tree_hash": "abc123", "timestamp": "2026-11-24T00:00:00Z"}',
                encoding="utf-8",
            )

            self.assertEqual(resolve_code_root(root), ("Assets", "engine.name"))
            pf = preflight("ags-gdd", target="ai", root=root)
            self.assertEqual(pf["skill"], "ags-gdd")
            self.assertEqual(pf["system"], "ai")
            self.assertEqual(pf["effective_workflow"], "full")
            self.assertEqual(pf["effective_workflow_source"], "system_overrides")
            self.assertEqual(pf["engine"]["code_root"], "Assets")
            self.assertTrue(pf["session_state"]["enabled"])
            self.assertEqual(pf["session_state"]["lines"], 2)
            self.assertTrue(pf["receipt"]["exists"])
            self.assertEqual(pf["receipt"]["verdict"], "PASS")
            self.assertIn("accessibility.target", pf["reserved_keys"])
            for heavy_key in ("enums", "locally_overridable", "genre_choices", "cert_target_choices"):
                self.assertNotIn(heavy_key, pf)
            pf_full = preflight("ags-gdd", target="ai", root=root, full=True)
            self.assertIn("modes.review_mode", pf_full["locally_overridable"])
            self.assertIn("modes.rigor", pf_full["enums"])

    def test_sync_preserves_multiline_genres_and_following_mappings(self) -> None:
        from ags.init_cmd import run_sync

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "project.yaml"
            following = "project:\n  name: My Game\nnetwork:\n  topology: offline\n"
            path.write_text("genres:\n  - fighting\n  - shooter\n  - rhythm\n" + following, encoding="utf-8")

            run_sync(root)
            first = path.read_bytes()
            self.assertEqual(path.read_text(encoding="utf-8"), "genres:\n  - fighting\n  - shooter\n  - rhythm\n" + following)
            result = run_sync(root)
            self.assertEqual(result["genres"], ["fighting", "shooter", "rhythm"])
            self.assertEqual(path.read_bytes(), first)
            self.assertEqual(load_yaml(path).data["project"]["name"], "My Game")
            self.assertEqual(load_yaml(path).data["network"]["topology"], "offline")

    def test_sync_replaces_whole_genre_list_and_keeps_next_mapping(self) -> None:
        from ags.init_cmd import run_sync

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "project.yaml"
            path.write_text("genres:\n  - fighting\n  - rhythm\nmodes:\n  rigor: studio\n", encoding="utf-8")
            run_sync(root, genres="shooter")
            data = load_yaml(path).data
            self.assertEqual(data["genres"], ["shooter"])
            self.assertEqual(data.get("modes"), {"rigor": "studio"})
            self.assertNotIn("- rhythm", path.read_text(encoding="utf-8"))

    def test_sync_engine_none_persists_across_plain_sync(self) -> None:
        from ags.init_cmd import run_init, run_sync

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_init(root, engine="godot")
            run_sync(root, engine="none")
            self.assertEqual(load_yaml(root / "project.yaml").data["engine"]["name"], "none")
            before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
            self.assertEqual(run_sync(root)["engine"], "none")
            self.assertFalse((root / ".ags" / "roles" / "godot-specialist.md").exists())
            self.assertEqual({p: p.read_bytes() for p in root.rglob("*") if p.is_file()}, before)

    def test_sync_preserves_commented_root_flow_mapping(self) -> None:
        from ags.init_cmd import run_init

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "game"
            run_init(root, engine="none")
            path = root / "project.yaml"
            original = (
                b'{schema_version: 3, framework: {version: "4.0.1"}, project: {name: "Game #1"}, '
                b'engine: {name: Godot, version: "4.3"}}  # local\r\n'
            )
            for mode, cli, cwd in (
                ("core", ["-m", "ags"], Path(__file__).resolve().parents[1]),
                ("offline", ["-I", ".ags/cli.py"], root),
            ):
                with self.subTest(mode=mode):
                    path.write_bytes(original)
                    for flags in (["--engine", "none"], []):
                        result = subprocess.run(
                            [sys.executable, "-B", *cli, "sync", str(root), *flags], cwd=cwd,
                            env=dict(os.environ, HOME=tmp, USERPROFILE=tmp), capture_output=True, timeout=60,
                        )
                        self.assertEqual(result.returncode, 0, result.stderr)
                        report = json.loads(result.stdout)
                        self.assertEqual(report["mode"], mode)
                        self.assertEqual(report["engine"], "none")
                        self.assertEqual(path.read_bytes(), original.replace(b"Godot", b"none"))

    def test_sync_clears_legacy_genres_without_remounting_them(self) -> None:
        from ags.init_cmd import run_sync

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "project.yaml"
            path.write_text("project:\n  genres:\n    - rhythm\n  name: Studio\n", encoding="utf-8")
            run_sync(root, genres=[])
            self.assertEqual(run_sync(root)["genres"], [])
            self.assertEqual(load_yaml(path).data["project"], {"genres": [], "name": "Studio"})

    def test_sync_changes_only_direct_engine_and_mcp_fields(self) -> None:
        from ags.init_cmd import run_sync

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "project.yaml"
            original = (
                b"\xef\xbb\xbfengine: # keep\n    tools:\n        name: Plugin\n    version: '4.0'\n"
                b"    name: Godot  # old engine\nmcp:\n  server:\n    enabled: true\n"
                b"project:\n  name: Studio\n  tags:\n    - demo\n"
            )
            path.write_bytes(original)
            run_sync(root, engine="none", enable_mcp=False)
            data = load_yaml(path).data
            self.assertEqual(data["engine"], {"name": "none", "version": "4.0", "tools": {"name": "Plugin"}})
            self.assertEqual(data["mcp"], {"enabled": False, "server": {"enabled": True}})
            self.assertEqual(data["project"], {"name": "Studio", "tags": ["demo"]})
            self.assertTrue(path.read_bytes().startswith(b"\xef\xbb\xbfengine: # keep\n"))
            self.assertIn(b"name: none  # old engine\n", path.read_bytes())
            first = path.read_bytes()
            run_sync(root)
            self.assertEqual(path.read_bytes(), first)

    def test_sync_engine_none_updates_inline_and_null_sections(self) -> None:
        from ags.init_cmd import run_sync

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "project.yaml"
            for text in (
                "engine: null\nproject: {name: Studio}\n",
                "{engine: {name: Godot}, project: {name: Studio}}\n",
                "engine:\n  name: |\n    Godot\nproject: {name: Studio}\n",
            ):
                with self.subTest(text=text):
                    path.write_text(text, encoding="utf-8")
                    run_sync(root, engine="none")
                    self.assertEqual(load_yaml(path).data, {"engine": {"name": "none"}, "project": {"name": "Studio"}})
                    self.assertNotIn("Godot", path.read_text(encoding="utf-8"))

    def test_v3_genres_aliases_cert_targets_network_bridge_and_nested_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text(
                "schema_version: 2\n"
                "engine:\n"
                "  name: Roblox\n"
                "  version: '2026'\n"
                "genres: [fps, metroidvania, gacha, shooter]\n"
                "cert_targets: [steam_deck, ps5]\n"
                "network:\n"
                "  topology: dedicated_server\n"
                "bridge:\n"
                "  enabled: false\n"
                "  port: 6077\n",
                encoding="utf-8",
            )
            (root / "project.local.yaml").write_text(
                "bridge:\n"
                "  enabled: true\n"
                "  port: 7099\n",
                encoding="utf-8",
            )
            nested = root / "src" / "gameplay" / "deep" / "subdir"
            nested.mkdir(parents=True)

            self.assertEqual(find_project_root(nested), root.resolve())
            self.assertEqual(resolve_code_root(nested), ("src", "engine.name"))

            pf = preflight("ags-simulate", root=nested)
            self.assertEqual(pf["schema_version"], 2)
            self.assertEqual(pf["genres"], ["shooter", "roguelike-arpg", "mobile-idle-gacha"])
            self.assertEqual(pf["cert_targets"], ["steam_deck", "ps5_trc"])
            self.assertEqual(pf["values"]["network.topology"], "dedicated-server")
            self.assertEqual(pf["bridge"]["port"], 7099)
            self.assertEqual(pf["bridge"]["host"], "127.0.0.1")

    def test_gate_uses_only_active_cartridges_and_deduplicates_required_simulations(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            genres = root / ".ags/genres"
            genres.mkdir(parents=True)
            (root / "project.yaml").write_text("project:\n  genres: [fps, fighter, shooter]\n", encoding="utf-8")
            (genres / "shooter.md").write_text(
                "---\nslug: shooter\nrequired_simulations: [odds, combat-ttk]\n---\n", encoding="utf-8",
            )
            (genres / "puzzle-imsim.md").write_text("---\nrequired_simulations: [throughput]\n---\n", encoding="utf-8")
            summary = preflight("ags-gate", root=root)["simulations"]
            self.assertEqual(summary["required_simulations"], ["odds", "combat-ttk"])
            self.assertEqual(summary["missing"], ["odds", "combat-ttk"])
            self.assertEqual(summary["verdict"], "NOT_ASSESSED")

    def test_gate_rejects_partially_parsed_simulation_requirements(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text("genres: [shooter]\n", encoding="utf-8")
            cartridge = root / ".ags/genres/shooter.md"
            cartridge.parent.mkdir(parents=True)
            for fields in (
                "required_simulations:\n  - combat-ttk\n\t- economy",
                "required_simulations: [combat-ttk]\n- economy",
                "  required_simulations: [combat-ttk]",
                "required_simulations: [economy]\nrequired_simulations: [combat-ttk]",
            ):
                with self.subTest(fields=fields):
                    cartridge.write_text(f"---\nslug: shooter\n{fields}\n---\n", encoding="utf-8")
                    summary = preflight("ags-gate", root=root)["simulations"]
                    self.assertEqual(summary["unresolved_genres"], ["shooter"])
                    self.assertEqual(summary["verdict"], "NOT_ASSESSED")

    def test_gate_cannot_pass_unresolved_cartridges_or_a_lone_legacy_receipt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = root / ".ags/state"
            state.mkdir(parents=True)
            (root / "project.yaml").write_text("genres: [fighting]\n", encoding="utf-8")
            latest = state / "sim-receipt.json"
            latest.write_text('{"engine":"combat-ttk","verdict":"PASS","seed":0,"input_hash":"old"}', encoding="utf-8")
            legacy = preflight("ags-gate", root=root)["sim_receipt"]
            self.assertEqual(legacy["verdict"], "INVALID")
            self.assertEqual((legacy["engine"], legacy["seed"], legacy["input_hash"]), ("combat-ttk", 0, "old"))
            for invalid in ('{"engine":"combat-ttk","verdict":"PASS"}', '[]', '{'):
                with self.subTest(invalid=invalid):
                    latest.write_text(invalid, encoding="utf-8")
                    pf = preflight("ags-gate", root=root)
                    self.assertEqual(pf["sim_receipt"]["verdict"], "INVALID")
                    self.assertEqual(pf["simulations"]["unmet"], ["combat-ttk"])
                    self.assertEqual(pf["simulations"]["verdict"], "NOT_ASSESSED")
            cartridge = root / ".ags/genres/fighting.md"
            cartridge.parent.mkdir()
            cartridge.write_text("---\nrequired_simulations: [unknown]\n---\n", encoding="utf-8")
            summary = preflight("ags-gate", root=root)["simulations"]
            self.assertEqual(summary["unresolved_genres"], ["fighting"])
            self.assertEqual(summary["verdict"], "NOT_ASSESSED")

    def test_v4_schema_v3_creative_enums_strict_visual_gate_and_preflight(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text(
                "schema_version: 3\n"
                "project:\n"
                "  stage: Production\n"
                "modes:\n"
                "  rigor: full\n"
                "creative:\n"
                "  dimension: 3d\n"
                "  strict_visual_gate: invalid_val\n"
                "testing:\n"
                "  strict:\n"
                "    asset: true\n"
                "    audio: true\n",
                encoding="utf-8",
            )
            cfg = resolve_config(root)
            self.assertEqual(cfg["schema_version"], 3)
            self.assertFalse(any("schema_version" in n for n in cfg["notes"]), cfg["notes"])
            self.assertEqual(cfg["creative"]["dimension"], "3d")
            self.assertEqual(cfg["testing_strict"]["asset"], "true")
            self.assertEqual(cfg["testing_strict"]["audio"], "true")
            self.assertTrue(cfg["creative"]["strict_visual_gate_effective"])
            self.assertTrue(any("creative.strict_visual_gate" in n for n in cfg["notes"]))

            # Local override strict_visual_gate: false disables blocking even in Production+full
            (root / "project.local.yaml").write_text("creative:\n  strict_visual_gate: false\n", encoding="utf-8")
            cfg_off = resolve_config(root)
            self.assertFalse(cfg_off["creative"]["strict_visual_gate_effective"])

            # Explicit true overrides Concept + minimal
            (root / "project.yaml").write_text(
                "schema_version: 3\nproject:\n  stage: Concept\nmodes:\n  rigor: minimal\n",
                encoding="utf-8",
            )
            (root / "project.local.yaml").unlink()
            self.assertFalse(resolve_config(root)["creative"]["strict_visual_gate_effective"])

            (root / "project.local.yaml").write_text("creative:\n  strict_visual_gate: true\n", encoding="utf-8")
            self.assertTrue(resolve_config(root)["creative"]["strict_visual_gate_effective"])

            # testing.strict.asset=true activates strict_visual_gate even when omitted in Concept+minimal
            (root / "project.local.yaml").write_text("testing:\n  strict:\n    asset: true\n", encoding="utf-8")
            self.assertTrue(resolve_config(root)["creative"]["strict_visual_gate_effective"])

            # Preflight includes full creative summary block
            pf = preflight("ags-art-ux", root=root)
            self.assertIn("creative", pf)
            self.assertFalse(pf["creative"]["style_bible_exists"])
            self.assertEqual(pf["creative"]["media_receipt_status"], "NONE")
            self.assertIn("workshop_tools", pf["creative"])
            self.assertNotIn("locally_overridable", pf)
            pf_settings = preflight("ags-settings", root=root)
            self.assertIn("creative.strict_visual_gate", pf_settings["locally_overridable"])
            self.assertIn("testing.strict.asset", pf_settings["locally_overridable"])
            self.assertIn("testing.strict.audio", pf_settings["locally_overridable"])

    def test_preflight_exposes_run_id_and_rejects_non_dict_receipts(self) -> None:
        from ags.doctor import run_doctor
        from ags.hooks import hook_session_start

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text("schema_version: 3\n", encoding="utf-8")
            state = root / ".ags" / "state"
            state.mkdir(parents=True)

            # Valid receipt exposes run_id
            (state / "receipt.json").write_text(
                '{"verdict":"PASS","verification_tier":"FULL","tree_hash":"abcdef123456","run_id":"run-xyz","timestamp":"2026-12-15T00:00:00Z"}\n',
                encoding="utf-8",
            )
            pf = preflight("ags-verify", root=root)
            self.assertEqual(pf["receipt"]["run_id"], "run-xyz")

            # Non-object JSON values never crash with AttributeError
            for bad in ("[]", "null", '"bad"', "123"):
                with self.subTest(bad=bad):
                    (state / "receipt.json").write_text(bad, encoding="utf-8")
                    (state / "media-receipt.json").write_text(bad, encoding="utf-8")
                    pf_bad = preflight("ags-verify", root=root)
                    self.assertEqual(pf_bad["receipt"]["verdict"], "INVALID")
                    self.assertIsNone(pf_bad["receipt"]["run_id"])
                    self.assertEqual(pf_bad["creative"]["media_receipt_status"], "INVALID")
                    hs = hook_session_start(root)
                    self.assertIn("Verify Receipt: INVALID", hs.message)
                    doc = run_doctor(root)
                    cw = next(c for c in doc["checks"] if c["name"] == "creative_workshop")
                    self.assertEqual(cw["media_receipt_status"], "INVALID")

    def test_yaml_scalar_syntax_handles_doubled_single_quote_escapes(self) -> None:
        from ags.config import parse_yaml_with_diagnostics

        ok = parse_yaml_with_diagnostics("title: 'it''s fine'\nsingle: ''''\n")
        self.assertEqual(ok.errors, [], ok.errors)
        self.assertEqual(ok.data["title"], "it's fine")
        self.assertEqual(ok.data["single"], "'")

        bad = parse_yaml_with_diagnostics("title: 'it''s unclosed\n")
        self.assertTrue(any("unclosed quote" in e for e in bad.errors), bad.errors)
        bad3 = parse_yaml_with_diagnostics("title: '''\n")
        self.assertTrue(any("unclosed quote" in e for e in bad3.errors), bad3.errors)

    def test_preflight_story_ignores_commented_and_fenced_metadata(self) -> None:
        from ags.config import _preflight_story

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            story = root / "production" / "stories" / "story-ui.md"
            story.parent.mkdir(parents=True)
            story.write_text(
                "<!--\nType: Audio\nHandoff Class: Technical\n-->\n"
                "```md\nType: Logic\nHandoff Class: Technical\n```\n"
                "- **Type**: UI\n"
                "- **Handoff Class**: Player-facing\n",
                encoding="utf-8",
            )
            stype, handoff = _preflight_story(root, "ags-verify", "production/stories/story-ui.md")
            self.assertEqual((stype, handoff), ("ui", "player-facing"))

    def test_resolve_code_root_ignores_local_engine_name_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text("schema_version: 3\nengine:\n  name: Godot\n", encoding="utf-8")
            (root / "project.local.yaml").write_text("engine:\n  name: Unity\n", encoding="utf-8")
            self.assertEqual(resolve_code_root(root), ("src", "engine.name"))
            self.assertEqual(resolve_config(root)["engine"]["code_root"], "src")

            # Even when project.yaml omits engine.name, project.local.yaml cannot set code_root.
            (root / "project.yaml").write_text("schema_version: 3\n", encoding="utf-8")
            (root / "project.local.yaml").write_text("engine:\n  name: Unreal\n", encoding="utf-8")
            self.assertEqual(resolve_code_root(root), ("", "unset"))
            self.assertEqual(
                resolve_code_root(root, base_data={}, local_data={"engine": {"name": "Unity"}}),
                ("", "unset"),
            )

    def test_preflight_workshop_probe_skips_media_workshop_import(self) -> None:
        import sys

        saved = {k: sys.modules.pop(k) for k in ("ags.media_workshop", "ags._media_codecs") if k in sys.modules}
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "project.yaml").write_text("schema_version: 3\n", encoding="utf-8")
                pf = preflight("ags-vfx", root=root)
                self.assertNotIn("ags.media_workshop", sys.modules)
                self.assertNotIn("ags._media_codecs", sys.modules)
                tools = pf["creative"]["workshop_tools"]
                self.assertEqual(set(tools.keys()), {"pillow", "imagemagick", "ffmpeg", "blender"})
                for val in tools.values():
                    self.assertIsInstance(val, bool)
        finally:
            sys.modules.update(saved)

    def test_preflight_static_choice_tables_gated_to_settings_or_full(self) -> None:
        import json

        heavy_keys = ("enums", "locally_overridable", "genre_choices", "cert_target_choices")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project.yaml").write_text("schema_version: 3\nengine:\n  name: Unity\n", encoding="utf-8")
            pf_slim = preflight("ags-dev", root=root)
            for k in heavy_keys:
                self.assertNotIn(k, pf_slim)

            pf_full = preflight("ags-dev", root=root, full=True)
            for k in heavy_keys:
                self.assertIn(k, pf_full)
            self.assertGreater(len(json.dumps(pf_full, indent=2)) - len(json.dumps(pf_slim, indent=2)), 2500)

            for alias in ("ags-settings", "settings"):
                pf_set = preflight(alias, root=root)
                for k in heavy_keys:
                    self.assertIn(k, pf_set, alias)


if __name__ == "__main__":
    unittest.main()
