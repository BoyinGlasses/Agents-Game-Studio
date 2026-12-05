---
paths:
  - "src/input/**"
  - "Assets/Scripts/Input/**"
  - "Source/*/Input/**"
  - "**/*.inputactions"
  - "**/*input*/**"
---

# Input Actions, Rebinding & Controller Rules

- **Action-map indirection**: Query semantic actions (`jump`, `parry`, `ui_confirm`), NEVER raw physical keycodes (`KEY_SPACE`, `KeyCode.E`) in gameplay or UI scripts.
- **Seamless device hot-swap**: Support simultaneous Keyboard/Mouse, Gamepad (Xbox/DualSense/Switch glyphs), and Steam Deck / touch inputs, switching prompt glyphs instantaneously without requiring a settings restart.
- **Analog hygiene & accessibility**: Implement radial inner/outer stick **deadzones** (preventing drift), raw unsmoothed mouse/gyro delta, full control rebinding serialized to local user settings, and **hold-to-toggle** alternatives (`sprint`, `aim`, `crouch`).
- **Haptics**: Route rumble/trigger haptics through a global intensity scalar (`0%–100%`) and silence all vibration immediately on pause, focus loss, or disconnect.
