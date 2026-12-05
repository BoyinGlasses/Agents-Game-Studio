# Multi-Harness Project Setup Reference

## Generated Core Layout (All Harnesses)

Every initialized game project receives the shared AGS v3 core:

- `AGENTS.md` — master cross-harness studio routing and workflow rules (`<110` lines)
- `project.yaml` — single source of truth (`schema_version: 2`) for project stage, rigor, engine, genres, network topology, cert targets, and QA settings
- `.gitignore` & `.gitattributes` — excludes `project.local.yaml`, ephemeral session/build caches, and configures safe binary / optional `--lfs` rules
- `.agents/skills/<ags-*>/` — all 24 portable studio skills (`SKILL.md`, `references/`, and 10 `CONTRACT.md` pipeline specs)
- `.ags/cli.py` & `.ags/manifest.json` — standalone zero-dependency Python 3.10+ CLI (`preflight`, `verify`, `check`, `simulate`, `mcp`, `bridge`, `doctor`, `hook`, `sync`) + non-destructive hash manifest
- `.ags/roles/*.md` — 12 core roles + selected engine pack specialists (`5` Tier-1 or `3` Tier-2) + 36 composable domain lenses
- `.ags/genres/*.md` — mounted genre cartridges matching `genres: [...]`
- `.ags/gates/*.md` — 35 director & lead review gate definitions + `INDEX.md`
- `.ags/templates/*.md` — 42 studio document templates
- `.ags/rules/*.md` — 20 hybrid path/domain engineering, design, and skill rules
- `.ags/workflow-catalog.yaml` — phase/step artifact catalog used by `check artifacts`
- `docs/engine-reference/<engine>/` — version-pinned reference files for the chosen engine pack only (`godot`, `unity`, `unreal`, `web`, `bevy`, `love2d`, `defold`, `gamemaker`, `custom`, `roblox`, or `uefn`)

## Harness Adapter Files

| `--harness` value | Files generated | Notes |
|---|---|---|
| `codex` | `.codex/config.toml`, `.codex/agents/*.toml`, `.codex/hooks.json` | Enables `multi_agent = true`; on first project open, approve/trust project hooks when prompted |
| `antigravity` | `.agents/hooks.json`, `.agents/rules/ags-rules.md` | Object-keyed camelCase lifecycle hooks + workspace rules |
| `opencode` | `opencode.json`, `.opencode/agents/*.md`, `.opencode/plugins/ags-hooks.ts` | Agent permission modes + TypeScript hook plugin bridging to `.ags/cli.py hook` |
| `claude` | Root instruction shim importing `@AGENTS.md` + harness agent and hook settings | Generated automatically by the `claude` adapter |
| `universal` | Core layout only (`.agents/skills/` + `AGENTS.md` + `.ags/`) | Minimal portable layout for any AGENTS.md / Agent-Skills compatible client |

## Updating an Existing Project (`sync`)

To refresh `.agents/skills/`, `.ags/`, genre cartridges, or harness adapters inside an existing AGS v2/v3 project non-destructively (preserving custom user files and local edits):

```bash
python <repo>/ags_cli.py sync <target> --harness <harness-list>
```

For migrating legacy v1 projects, open the project and run `ags-adopt` (which wraps `python .ags/cli.py check migrate-v1`).
