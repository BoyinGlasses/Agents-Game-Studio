"""Harness, engine, and genre constants for Agents Game Studio v3."""

from __future__ import annotations

ENGINE_CHOICES: tuple[str, ...] = (
    "godot",
    "unity",
    "unreal",
    "web",
    "bevy",
    "love2d",
    "defold",
    "gamemaker",
    "custom",
    "roblox",
    "uefn",
    "none",
)

ENGINE_PACK_MAP: dict[str, str] = {
    "godot": "godot",
    "unity": "unity",
    "unreal": "unreal",
    "web": "web",
    "bevy": "bevy",
    "love2d": "love2d-defold",
    "defold": "love2d-defold",
    "love2d-defold": "love2d-defold",
    "gamemaker": "gamemaker",
    "custom": "custom",
    "roblox": "ugc",
    "uefn": "ugc",
    "ugc": "ugc",
    "none": "none",
}

HARNESS_CHOICES: tuple[str, ...] = ("codex", "antigravity", "opencode", "claude", "universal")

__all__ = ["ENGINE_CHOICES", "ENGINE_PACK_MAP", "HARNESS_CHOICES"]
