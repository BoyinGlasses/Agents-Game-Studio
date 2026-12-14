"""Regression tests for GDScript signal connection checks."""

from __future__ import annotations

import unittest

from ags.validators import scan_gdscript_legacy


class TestGodotSignals(unittest.TestCase):
    def test_godot4_callables_and_flags(self) -> None:
        for code in (
            'connect("pressed", Callable(self, "_on_pressed"))',
            'button.connect("pressed", _on_pressed, CONNECT_ONE_SHOT)',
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

    def test_method_must_be_a_third_argument_of_connect(self) -> None:
        for code in (
            'log(connect("hit", on_hit), "message")',
            'connect("hit", on_hit, 4)',
            'connect("hit", on_hit,)',
            'connect("hit", self, "on_hit"',
            'reconnect("hit", self, "on_hit")',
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
