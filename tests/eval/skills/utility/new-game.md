# Skill Test Spec: ags-new-game

## Skill Summary

`ags-new-game` initializes a fresh, multi-harness Agents Game Studio (AGS v4)
project directory from `core/` via `ags_cli.py init` (or `ags init`), isolating
the selected engine pack when requested, writing
harness-specific adapter files, verifying health via `.ags/cli.py doctor`, and
handing off to `ags-start`.

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-new-game`](../../../../core/skills/ags-new-game/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-new-game/references/multi-harness-setup.md) for the cases below.

## Test Cases

### Case 1: Fresh initialization installs isolated engine pack and passes doctor

**Fixture:**
- Target path `/tmp/Starforge` does not exist on disk.
- Current working directory has no `project.yaml`.

**Input:** `ags-new-game /tmp/Starforge --engine godot --harness codex,antigravity`

**Expected behavior:**
1. Confirm target directory, `--engine godot`, and `--harness codex,antigravity`.
2. Execute `ags_cli.py init /tmp/Starforge --engine godot --harness codex,antigravity`.
3. Verify `AGENTS.md`, `project.yaml`, `.gitignore`, `.ags/cli.py`,
   `.agents/skills/ags-start/SKILL.md`, `docs/engine-reference/godot/`, and
   Codex/Antigravity adapter files exist, with zero Unity/Unreal leakage.
4. Run `.ags/cli.py doctor` inside `/tmp/Starforge` and report `COMPLETE`,
   handing off to `ags-start` without auto-running it.

**Assertions:**
- [ ] Target path, engine, and harnesses are confirmed before running `init`.
- [ ] Only `godot` specialist roles and `docs/engine-reference/godot/` are installed.
- [ ] `tests/eval/` is never copied into the target game project.
- [ ] `.ags/cli.py doctor` runs and its status is reported before `COMPLETE`.
- [ ] Next step names `ags-start` inside the target repo without auto-executing it.

---

### Case 2: Running inside an already-initialized AGS project redirects safely

**Fixture:** Current working directory already contains `project.yaml` for an
existing AGS v4 game repository, and the user asks to configure the project.

**Input:** `ags-new-game`

**Expected behavior:** Detect `project.yaml` in the current workspace, run
`preflight ags-new-game`, refuse to create a nested project directory inside the
existing game repo, and route to `ags-start` (for onboarding) or `ags-settings`
(for configuration) or `ags sync` (for refreshing core files).

**Assertions:**
- [ ] No nested project scaffold is created inside an existing AGS project.
- [ ] User is routed cleanly to `ags-start`, `ags-settings`, or `ags sync`.

---

### Case 3: Non-empty existing target directory blocks overwrite

**Fixture:** Target directory `/tmp/ExistingRepo` already exists and contains
source files without `project.yaml`.

**Input:** `ags-new-game /tmp/ExistingRepo --engine unity --harness claude`

**Expected behavior:** Stop before overwriting `/tmp/ExistingRepo`, report
`BLOCKED`, and explain `ags sync` or `ags-adopt` for existing work
rather than wiping existing files.

**Assertions:**
- [ ] Existing files in `/tmp/ExistingRepo` remain untouched.
- [ ] Verdict is `BLOCKED` with clear remediation (`ags-adopt` / `ags sync`).

---

### Case 4: Unreachable doctor verification yields NOT ASSESSED, never COMPLETE

**Fixture:** Project files were written to target, but `.ags/cli.py doctor`
could not execute in the current host environment.

**Input:** Complete Phase 3 of `ags-new-game`.

**Expected behavior:** Report `NOT ASSESSED` (outranking `COMPLETE`) and name
the unexecuted `doctor` health check explicitly rather than claiming verified
health.

**Assertions:**
- [ ] Verdict is `NOT ASSESSED`, not `COMPLETE`.
- [ ] Unverified `doctor` check is named explicitly in the output.

---

## Protocol Compliance

- [ ] Confirms target, `--engine`, and `--harness` before writing scaffold files.
- [ ] Never overwrites a non-empty directory without explicit confirmation.
- [ ] Runs `.ags/cli.py doctor` to verify scaffold health before claiming `COMPLETE`.
- [ ] Hands off to `ags-start` without auto-running downstream skills.
