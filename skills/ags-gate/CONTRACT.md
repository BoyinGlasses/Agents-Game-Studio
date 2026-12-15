# ags-gate — Phase Gate Contract

## Role in Pipeline
Validates phase-transition readiness across the 7 game development stages (`Concept` -> `Systems Design` -> `Technical Setup` -> `Pre-Production` -> `Production` -> `Polish` -> `Release`), returning an advisory `PASS` / `CONCERNS` / `NOT ASSESSED` / `FAIL` verdict and updating `project.stage` in `project.yaml` only upon `PASS` and explicit user confirmation (syncing `production/stage.txt` ONLY if that legacy mirror already exists on disk).

## Inputs
- `project.yaml` (`project.stage`, `modes.workflow`, `modes.qa.level`, `modes.review_mode`, `modes.team.size`, `workflow_overrides.*`, `performance.*`, `testing.strict.*`) + `project.local.yaml` + legacy `production/stage.txt`
- `docs/consistency-failures.md` (optional domain scrutiny context)
- `docs/engine-reference/<engine>/VERSION.md` and `deprecated-apis.md`
- Check stage artifacts with `python .ags/cli.py check artifacts --phase <source-phase>`, `python .ags/cli.py check gdd` and `python .ags/cli.py check adr-graph`.
- Read `simulations` from `python .ags/cli.py preflight ags-gate` for the union of `required_simulations` in active genre cartridges. `by_engine` identifies each latest run by `run_id`, `engine`, `seed`, `input_hash` and `source_spec`. Inspect its metrics in `.ags/state/simulations/<engine>/<run_id>/receipt.json`. `.ags/state/sim-receipt.json` and `sim_receipt` describe only the last run across all engines.

## Preconditions
- Target phase is one of `systems-design`, `technical-setup`, `pre-production`, `production`, `polish`, `release` (or detected and user-confirmed).
- `ags-gate` honors `workflow`, `qa.level`, `testing.strict`, `performance.enforce`, `team.size`, and `review_mode`, and is **exempt from `modes.automation`** (never auto-run or auto-advanced).
- **Smoke-check floor & performance independence**: `qa.level: minimal` never waives the build-health smoke report, and `workflow: minimal` never suppresses `performance.enforce`.
- **Zero-artifact `NOT ASSESSED` guard**: If reductions leave 0 required artifacts, return `NOT ASSESSED` — never `PASS`.
- At Systems Design and Polish with `standard` or `full` rigor, check every required simulation and any additional numeric or graph specs. Only current, non-sample `PASS` runs satisfy requirements. Preflight rechecks file inputs and overrides against their hashes. Inline CLI and MCP inputs use the archived parameters.
- Report `simulations.unmet` and `unresolved_genres`. Missing, invalid, stale or sample runs yield `NOT ASSESSED`. Preserve `FAIL` and `CONCERNS` ahead of `NOT ASSESSED`. Never substitute an older pass. With no genre requirements, assess applicable specs individually.
- **Unmatched `system_overrides` check**: Every key in `workflow_overrides.system_overrides` must resolve to `design/gdd/<key>.md`; unmatched keys emit `CONCERNS`.
- **Vertical Slice rule**: A skipped Vertical Slice downgrades to `CONCERNS`; a built Vertical Slice with any `NO` validation item is an automatic `FAIL` regardless of workflow tier.

## Outputs & Immutability
- **Read-only on project docs/code**: Never creates missing GDDs, ADRs, tests, or source files to manufacture a `PASS`.
- **Optional report write**: `production/gate-checks/gate-[phase]-[date].md` (written only after user confirmation), containing artifact checklist, quality checks, Blockers, Recommendations, Director Panel summary, Verdict, and Chain-of-Verification note.
- **Stage advance write**: Updates `project.stage` in `project.yaml` (and syncs `production/stage.txt` ONLY if that legacy v1 file already exists on disk — never newly creating `stage.txt` in v2/v3 projects) ONLY when verdict is `PASS` and user explicitly confirms advancement. Never writes stage on `FAIL`, `CONCERNS`, or `NOT ASSESSED` unless user explicitly overrides with documented risk.

## Downstream
- `systems-design` PASS -> `ags-architect` (blueprint before ADRs), `ags-settings`
- `technical-setup` PASS -> `ags-architect` (control manifest), `ags-ideate` (vertical slice), `ags-plan`
- `pre-production` PASS -> `ags-dev`, `ags-plan`
- `production` PASS -> `ags-diagnose`, `ags-qa`
- `polish` PASS -> `ags-release`
