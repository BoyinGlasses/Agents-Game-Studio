"""Regression tests for GDScript signal connection checks."""

from __future__ import annotations

import unittest

from ags.validators import scan_gdscript_legacy


class TestGodotSignals(unittest.TestCase):
    def test_godot4_callables_and_flags(self) -> None:
        for code in (
            'connect("pressed", Callable(self, "_on_pressed"))',
            'button.connect("pressed", _on_pressed, CONNECT_ONE_SHOT)',
            'node.connect(signal_name, Callable(self, METHOD).bind(get_id(a, b), id), flags,)',
            'node.connect("hit", Callable(self, "_on_%s" % id), (CONNECT_DEFERRED | CONNECT_ONE_SHOT))',
            'node.connect("hit", on_hit, flags_by_name["hit"])',
            'node.connect("hit", on_hit, get_flags("hit", (id + 1) % 2))',
            'node.connect("hit", on_hit, ("%s" % id).to_int())',
            'node.connect("hit", on_hit, "1".to_int() + flags)',
            'node.connect("hit", on_hit, "{0}".format([id]).to_int())',
            'node.connect("hit", Callable(self, "_ON_HIT".to_lower()), " 1 ".strip_edges().to_int())',
            'connect("hit", Callable(self, "x_on_hit".substr(1, 7)), \\\n    "01".right(1).to_int())',
            'node.connect("hit", on_hit, CONNECT_ONE_SHOT, \\\n)',
            'node.connect("hit", on_hit, "flags".substr(1, 2).length())',
            'node.connect("hit", on_hit, "one,two".get_slice_count(","))',
            'node.connect("hit", on_hit, flags + int("%s" % id))',
            'node.connect("hit", on_hit, CONNECT_ONE_SHOT if prefix + "_" + suffix == name else 0)',
            'log(connect("hit", on_hit, flags), [id])',
            'button.connect("pressed", _on_pressed.bind(1, 2), Object.CONNECT_ONE_SHOT)',
            r'''node.connect('hit', Callable(get_node("UI, #1"), "on_hit").bind({"key": [1, "a\", )"]}), CONNECT_ONE_SHOT)''',
            'node.connect("hit", Callable(self, "on_hit").bind(\n'
            '    Vector2(1, 2), # ), "fake_method"\n'
            '    "x, y"), CONNECT_DEFERRED | CONNECT_ONE_SHOT,\n)',
            'button.pressed.connect(Callable(self, "_on_pressed"), CONNECT_ONE_SHOT)',
        ):
            with self.subTest(code=code):
                self.assertEqual(scan_gdscript_legacy("menu.gd", code), [])

    def test_legacy_target_and_method_report_call_start(self) -> None:
        code = (
            'func _ready():\n'
            '    connect("hit", self, "_on_hit")\n'
            '    button.connect(\n'
            "        'pressed', # signal\n"
            '        find_child("UI, #1", true, false),\n'
            "        '_on_pressed', [1, 2], CONNECT_ONESHOT\n"
            '    )\n'
        )
        self.assertEqual(scan_gdscript_legacy("menu.gd", code, prefix="GODOT: "), [
            "GODOT: menu.gd:2: legacy Godot 3 3-arg string connect()",
            "GODOT: menu.gd:3: legacy Godot 3 3-arg string connect()",
        ])

    def test_legacy_line_continuations_preserve_call_lines(self) -> None:
        code = (
            'connect("hit", self, \\\n'
            '    "_on_hit")\n'
            'node.connect \\\r\n'
            '    (\\\r\n'
            '    "hit", self, "_on_%s" \\\r\n'
            '    % name)\r\n'
            'connect("miss", self, "_on_miss")\n'
            'connect("hit", self, "_on_\\\r\n'
            'hit")\r\n'
            'connect("end", self, "_on_end")\n'
        )
        self.assertEqual(scan_gdscript_legacy("menu.gd", code), [
            "menu.gd:1: legacy Godot 3 3-arg string connect()",
            "menu.gd:3: legacy Godot 3 3-arg string connect()",
            "menu.gd:7: legacy Godot 3 3-arg string connect()",
            "menu.gd:8: legacy Godot 3 3-arg string connect()",
            "menu.gd:10: legacy Godot 3 3-arg string connect()",
        ])

    def test_legacy_string_method_expressions(self) -> None:
        for code in (
            'node.connect("hit", self, ("_on_hit"))',
            'node.connect("hit", self, "_on_%s" % id)',
            "connect(('hit'), self, (( '_on_hit' )))",
            'node.connect("hit", self, (("_on_%s") % [get_id(a, b)]),)',
            'node.connect("hit", self, "_on_" + str(id))',
            'node.connect("hit", self, prefix + ("_hit"))',
            'node.connect("hit", self, "_on_{id}".format({"id": id}))',
            'node.connect("hit", self, ("_ON_HIT ").strip_edges().to_lower())',
            'node.connect("hit", self, "_on_X".replace("X", str(id)))',
            'connect("hit", self, "x_on_hit".substr(1, 7))',
            'node.connect("hit", self, ("_ON_HIT#".trim_suffix("#")).to_lower())',
            'node.connect("xhit".right(3), self, "_".join(["", "on", get_name(a, b)]))',
            'node.connect("hit", self, String(method).get_slice(":", 1).strip_edges())',
            'node.connect("hit", self, String.chr(95) + method)',
            'node.connect("hit", self, str("_on_", id))',
            'node.connect("hit", self, String(method))',
            'node.connect("hit", self, "_on_hit" if enabled else ("_on_miss"))',
        ):
            with self.subTest(code=code):
                self.assertEqual(scan_gdscript_legacy("menu.gd", code), [
                    "menu.gd:1: legacy Godot 3 3-arg string connect()",
                ])

    def test_legacy_binds_with_nonliteral_signal_or_method(self) -> None:
        for code in (
            'connect("hit", self, METHOD, [id])',
            'node.connect(signal_name, self, "_on_hit", binds)',
            'log(node.connect(signal_name, find_child("UI", true), METHOD, [Vector2(1, 2), id], flags), id)',
        ):
            with self.subTest(code=code):
                self.assertEqual(scan_gdscript_legacy("menu.gd", code), [
                    "menu.gd:1: legacy Godot 3 3-arg string connect()",
                ])

    def test_method_must_be_a_third_argument_of_connect(self) -> None:
        for code in (
            'log(connect("hit", on_hit), "message")',
            'connect("hit", on_hit, 4)',
            'connect("hit", self, METHOD)',
            'connect("hit", on_hit,)',
            'connect("hit", self, "on_hit"',
            'connect("hit", self, ])',
            'connect("hit", self, "_on_" +)',
            'connect("hit", self, "_on_%s" %)',
            'connect("hit", on_hit, "_on_%s" % id == name)',
            'connect("hit", on_hit, "_on_" + suffix in names)',
            'connect("hit", self, METHOD, [id], flags, extra)',
            'reconnect("hit", self, "on_hit")',
            'reconnect("hit", self, METHOD, [id])',
            'func connect(a, b, c, d): pass',
            'signal connect(a, b, c, d)',
        ):
            with self.subTest(code=code):
                self.assertEqual(scan_gdscript_legacy("menu.gd", code), [])

    def test_comments_and_string_contents_are_ignored(self) -> None:
        code = r'''# connect("fake", self, "ignored")
var single = 'connect("fake", self, "ignored")'
var double = "\"connect('fake', self, 'ignored')\""
var example = """
    \""" is an escaped delimiter
    connect("fake", self, "ignored")
"""
connect("real", self, "on_real") # connect("fake", self, "ignored")
'''
        self.assertEqual(scan_gdscript_legacy("menu.gd", code), [
            "menu.gd:8: legacy Godot 3 3-arg string connect()",
        ])


if __name__ == "__main__":
    unittest.main()
