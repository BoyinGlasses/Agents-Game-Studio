"""Regression tests for flow and block project.yaml migrations."""

import tempfile
import unittest
from pathlib import Path

from ags import __version__
from ags.config import load_yaml
from ags.studio_checks import migrate_v2_config, migrate_v3_config


class TestFlowMigration(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "project.yaml"

    def _preview_and_apply(self, original: str, migrate=migrate_v3_config) -> dict:
        self.path.write_bytes(original.encode())
        rc, preview = migrate(root=self.path.parent, dry_run=True)
        self.assertEqual(rc, 0, preview)
        self.assertEqual(self.path.read_bytes(), original.encode())
        expected = preview.split("\n", 1)[1].encode()
        for _ in range(2):
            rc, out = migrate(root=self.path.parent)
            self.assertEqual(rc, 0, out)
            self.assertEqual(self.path.read_bytes(), expected)
        result = load_yaml(self.path)
        self.assertEqual(result.errors, [])
        return result.data

    def _assert_refused(self, original: str, migrate) -> None:
        for dry_run in (True, False):
            with self.subTest(migrate=migrate.__name__, dry_run=dry_run, original=original):
                self.path.write_bytes(original.encode())
                rc, out = migrate(root=self.path.parent, dry_run=dry_run)
                self.assertNotEqual(rc, 0, out)
                self.assertEqual(self.path.read_bytes(), original.encode())

    def test_v3_adds_readable_creative_defaults(self) -> None:
        data = self._preview_and_apply("{schema_version: 2, framework: {version: 3.0.0}}")
        self.assertEqual(data["schema_version"], 3)
        self.assertEqual(data["framework"], {"version": __version__})
        self.assertEqual(data["creative"]["style_bible"], "design/art/style-bible.yaml")
        self.assertIn("concept", data["creative"]["allow_placeholders_in_stages"])
        self.assertNotIn("dimension", data["creative"])
        self.assertIn(b'# dimension: "2d"', self.path.read_bytes())

    def test_only_direct_fields_change_with_quotes_nested_maps_and_comments(self) -> None:
        prefix = "\ufeff# schema_version: 2\r\n"
        project = 'project: {schema_version: 2, name: "v3, # demo", tags: [a, {version: 3.0.0}]}'
        framework = '"framework": {tools: {version: 3.0.0}, "version": '
        data = self._preview_and_apply(
            prefix + "  {" + project + ", " + framework + "'3.0.0'}, "
            '"\'schema_version\'": 2, '
            '"schema_version": "2", engine: {version: 3.0.0}, creative: {dimension: 3d}}  # keep\r\n'
            "# version: 3.0.0\r\n"
        )
        self.assertEqual(data["'schema_version'"], 2)
        self.assertEqual(data["framework"], {"tools": {"version": "3.0.0"}, "version": __version__})
        self.assertEqual(data["creative"], {"dimension": "3d"})
        text = self.path.read_bytes().decode()
        self.assertTrue(text.startswith(prefix))
        self.assertIn(project, text)
        self.assertIn(framework + f"'{__version__}'", text)
        self.assertIn('"schema_version": "3"', text)
        self.assertIn("engine: {version: 3.0.0}", text)
        self.assertTrue(text.endswith("  # keep\r\n# version: 3.0.0\r\n"))
        self.assertNotIn("\n", text.replace("\r\n", ""))

    def test_v1_upgrades_include_platform_genres_and_network(self) -> None:
        original = (
            '\ufeff{"schema_version":1,"platform":{"cert_tier":"steam","online":true},'
            '"engine":{"version":"2.0.0"}}'
        )
        for migrate, target in ((migrate_v2_config, 2), (migrate_v3_config, 3)):
            with self.subTest(target=target):
                data = self._preview_and_apply(original, migrate)
                self.assertEqual(data["schema_version"], target)
                self.assertNotIn("framework", data)
                self.assertEqual(data["engine"], {"version": "2.0.0"})
                self.assertEqual(data["platform"]["cert_targets"], ["steam"])
                self.assertEqual(data["genres"], [])
                self.assertEqual(data["network"], {"topology": "dedicated-server"})
                self.assertEqual("creative" in data, target == 3)
                self.assertTrue(self.path.read_bytes().startswith(b"\xef\xbb\xbf"))

    def test_current_flow_root_stays_byte_identical(self) -> None:
        original = '\ufeff{schema_version: 3, framework: {version: "4.0.0"}}  # local\r\n'
        self._preview_and_apply(original)
        self.assertEqual(self.path.read_bytes(), original.encode())

    def test_refuses_indentless_sequence_before_creative_settings(self) -> None:
        tail = "genres:\n- shooter\ncreative:\n  dimension: 3d\n  style_bible: custom.yaml\n"
        self._assert_refused("schema_version: 1\n" + tail, migrate_v2_config)
        self._assert_refused("schema_version: 2\n" + tail, migrate_v3_config)

    def test_indented_sequence_keeps_custom_creative_settings(self) -> None:
        tail = "genres:\n  - shooter\ncreative:\n  dimension: 3d\n  style_bible: custom.yaml\n"
        self._preview_and_apply("schema_version: 2\n" + tail)
        self.assertEqual(self.path.read_bytes(), ("schema_version: 3\n" + tail).encode())

    def test_quoted_markers_and_comments_are_not_yaml_references(self) -> None:
        data = self._preview_and_apply(
            'schema_version: 2\nframework: {version: "&v 3.0.0"}  # &v\nengine: {version: "*v"}\n'
        )
        self.assertEqual(data["framework"]["version"], __version__)
        self.assertEqual(data["engine"]["version"], "*v")

    def test_refuses_unsafe_framework_versions(self) -> None:
        for migrate, source in ((migrate_v2_config, 1), (migrate_v3_config, 2)):
            schema = f"schema_version: {source}"
            for original in (
                schema + "\nframework:\n  version: &v 3.0.0\nengine:\n  version: *v\n",
                "{" + schema + ", framework: {version: &v 3.0.0}, engine: {version: *v}}",
                schema + "\nengine: {version: &v 3.0.0}\nframework: {version: *v}\n",
                schema + "\nframework: {version: !!str 3.0.0}\n",
                schema + "\nframework: &fw {version: 3.0.0}\nsaved: *fw\n",
                schema + "\nframework: {version: [3.0.0]}\n",
                schema + "\nframework:\n  version: {major: 3}\n",
            ):
                self._assert_refused(original, migrate)

    def test_refuses_malformed_or_mixed_roots_without_writing(self) -> None:
        for original in (b"{schema_version: 2, framework: {version: 3.0.0}", b"{schema_version: 2}\nengine: {}\n"):
            with self.subTest(original=original):
                self.path.write_bytes(original)
                rc, out = migrate_v3_config(root=self.path.parent)
                self.assertNotEqual(rc, 0, out)
                self.assertEqual(self.path.read_bytes(), original)
