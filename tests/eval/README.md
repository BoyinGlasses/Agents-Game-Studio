# AGS v3 Skill & Agent Eval Framework

Quality assurance suite for the **Agents Game Studio (AGS v3)** framework.
Tests the studio skills, contracts, genre cartridges, and role/lens definitions themselves — **not** any game built with AGS v3.

> **Framework-only test suite:** Unlike CCGS v1, `tests/eval/` stays in the AGS v3 framework
> repository and is **NOT copied into user game projects** during `ags init`.
> Driven by `ags-skill-ops` (`static`, `spec`, `category`, `audit`, `improve`) and `tests/test_cohesion.py`.

---

## Layout

```text
tests/eval/
├── README.md              <- this overview
├── AGENTS.md              <- eval execution guide for agents
├── catalog.yaml           <- registry mapping 24 ags-* skills + 81 roles (12 core + 33 engine + 36 lenses)
├── quality-rubric.md      <- AGS v3 structural, harness, and category pass/fail rubric
├── skills/                <- behavioral spec files (24 canonical skills + preserved sub-mode specs)
├── agents/                <- role behavioral specs (core, directors, leads, specialists, engine, operations, qa)
├── templates/             <- spec templates (skill-test-spec.md, agent-test-spec.md)
└── results/               <- optional run outputs (gitignored)
```

---

## Key AGS v3 Evaluation Standards

1. **<= 220-line `SKILL.md` & <= 80-line `CONTRACT.md` budgets:** Every `core/skills/ags-*/SKILL.md` stays `<= 220` lines and all 10 stateful `CONTRACT.md` files stay `<= 80` lines; detailed sub-mode workflows live in `references/*.md`.
2. **Closed-loop structural headings:** Every `SKILL.md` defines `## Contract`, `## Preflight` (`python .ags/cli.py preflight <skill>`), `## Phases`, and `## Gate & Verdict`.
3. **Story Checkpoint Harness:** `ags-dev` and `ags-verify` enforce two human checkpoints (story approval before coding; evidence/play acceptance before `Status: Complete`) instead of per-file write-approval prompts.
4. **Honest `NOT ASSESSED` ranking:** Verdict precedence is `FAIL / BLOCKED > NOT ASSESSED > PASS`. Missing artifacts, skipped modes, or unexecuted verification never collapse silently into `PASS`.
5. **Read-only reviewer sandboxes:** `scout`, `creative-director`, `technical-director`, `qa-lead`, and `code-reviewer` enforce `sandbox_mode: read-only`.
6. **Zero harness leakage:** Zero legacy tool names or host-specific tokens (no host-only file/search tool names, legacy prompt tools, legacy shell config helpers, legacy agent directory paths, legacy skill prefixes, or per-file write-approval prompts).
