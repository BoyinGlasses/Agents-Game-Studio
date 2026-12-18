---
paths:
  - "export_presets.cfg"
  - "**/*.Build.cs"
  - "**/*.Target.cs"
  - "ProjectSettings/**"
  - "src/mods/**"
  - "**/*modding*/**"
---

# Build Pipelines, Platform Certification & Modding Sandbox Rules

- **Deterministic headless builds & secrets**: Never commit signing keys,keystore passwords, or Steam/Epic tokens into `export_presets.cfg`, `ProjectSettings`, or `DefaultEngine.ini` — inject secrets via CI environment variables.
- **PSO / shader warmup & cert lifecycle**: Pre-compile or bundle PSO/shader caches before gameplay starts; handle OS focus loss, controller disconnect, user sign-out, and console suspend/resume (`TRC`/`XR`/`Lotcheck`/`VRC`) without audio hang or save corruption.
- **Sandboxed modding & UGC**: Load user mods through a read-only virtual filesystem (`VFS`) overlay; execute mod scripts strictly inside memory- and instruction-capped sandboxes (restricted Lua environment stripping `os`/`io`/`debug`, or Wasmtime/WASM) — never `dlopen`/arbitrary native assemblies without explicit user warning.
