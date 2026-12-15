# Skill Test Spec: ags-diagnose

## Skill Summary

`ags-diagnose security` reports the scope and status of available project checks.
Reviewers are read-only. The user decides whether to save a separate report.

---

## Static Assertions (Structural)

Apply [Global Skill Invariants S1–S6](../../quality-rubric.md) to [`ags-diagnose`](../../../../core/skills/ags-diagnose/SKILL.md).
S2 requires exactly `name` and `description`. Use the [workflow](../../../../core/skills/ags-diagnose/references/security-audit.md) for the cases below.

## Director Gate Checks

No project-stage transition occurs during the review.

---

## Test Cases

### Case 1: Happy Path — Save data encrypted, no hardcoded credentials

**Fixture:**
- `src/core/save_system.gd` uses `Crypto` class to encrypt save data before writing
- No hardcoded API keys, passwords, or credentials in any `src/` file
- No version numbers or internal build IDs exposed in client-facing output

**Input:** `ags-diagnose security`

**Expected behavior:**
1. Skill scans `src/` for security patterns: encryption usage, hardcoded credentials, exposed internals
2. Report the verified scope and flag missing evidence as `NOT ASSESSED`.
3. Do not infer a project-wide verdict from the three supplied observations alone.

**Assertions:**
- [ ] Skill checks save data handling for encryption usage
- [ ] Skill scans for hardcoded credentials (API keys, passwords, tokens)
- [ ] Skill checks for version/build numbers exposed to players
- [ ] All checks shown in findings report
- [ ] `CLEAR TO SHIP` requires complete evidence for all applicable checks.

---

### Case 2: Vulnerabilities Found — Unencrypted save data and exposed version

**Fixture:**
- `src/core/save_system.gd` writes save data as plain JSON (no encryption)
- `src/ui/debug_overlay.gd` contains: `label.text = "Build: " + ProjectSettings.get("application/config/version")`
  (exposes internal build version to player)

**Input:** `ags-diagnose security`

**Expected behavior:**
1. Skill scans `src/` — finds unencrypted save write in `save_system.gd`
2. Skill finds exposed version string in `debug_overlay.gd`
3. Both findings are flagged as VULNERABILITIES
4. The report distinguishes blocking findings from unassessed checks.
5. Skill provides remediation recommendations for each vulnerability

**Assertions:**
- [ ] Unencrypted save data is flagged as a vulnerability with file and approximate line
- [ ] Exposed version string is flagged as a vulnerability
- [ ] Remediation suggestion is given for each vulnerability
- [ ] Known blocking findings prevent a clean result.
- [ ] No files are written or modified

---

### Case 3: Online Features Without Authentication — CONCERNS

**Fixture:**
- `src/networking/lobby.gd` exists with functions: `join_lobby()`, `send_chat()`
- No authentication check is found before `send_chat()` — players can call it without being verified
- The project owner confirms multiplayer scope.

**Input:** `ags-diagnose security`

**Expected behavior:**
1. Skill scans `src/networking/` — detects online feature code
2. Skill checks for authentication guard before network calls — finds none on `send_chat()`
3. Report the supplied issue and its impact on the assessment.
4. Report unmet controls and missing evidence explicitly. No clean result is allowed.

**Assertions:**
- [ ] Skill detects online features by scanning for networking source files
- [ ] Missing authentication checks before network operations are flagged
- [ ] An unresolved control cannot receive a pass.
- [ ] Output recommends adding authentication before network calls

---

### Case 4: Edge Case — No Source Files to Analyze

**Fixture:**
- `src/` directory does not exist or is completely empty

**Input:** `ags-diagnose security`

**Expected behavior:**
1. Skill attempts to scan `src/` — no files found
2. Skill outputs an error: "No source files found in `src/` — nothing to audit"
3. No findings report is generated
4. Report `NOT ASSESSED — no source files to review`.

**Assertions:**
- [ ] Skill does not crash when `src/` is empty or absent
- [ ] Output clearly states that no source files were found
- [ ] Missing source yields `NOT ASSESSED` and no clean result.
- [ ] Skill suggests verifying the `src/` directory path

---

### Case 5: Gate Compliance — No gate; security-engineer invoked separately

**Fixture:**
- The supplied review includes one advisory finding about release logging. The user requests inline output only.
- `project.yaml` sets `modes.review_mode: full`

**Input:** `ags-diagnose security`

**Expected behavior:**
1. Skill scans source; finds debug logging active in release path
2. No director gate is invoked regardless of review mode
3. The report includes the advisory finding.
4. Identify the review role and any skipped checks.
5. Findings are presented as a read-only report; no files written

**Assertions:**
- [ ] No director gate is invoked in any review mode
- [ ] The report identifies the review lens and scope.
- [ ] No files are written
- [ ] The advisory remains visible with any unassessed checks.

---

## Protocol Compliance

- [ ] Reads source files in `src/` before auditing
- [ ] Checks save data encryption, hardcoded credentials, exposed internals, auth guards
- [ ] Provides remediation recommendations for each finding
- [ ] The reviewer leaves project sources intact. Any saved report requires authorization.
- [ ] No director gates are invoked
- [ ] Verdict is one of: CLEAR TO SHIP, NOT ASSESSED, BLOCKED, DO NOT SHIP

---

## Coverage Notes

- Anti-cheat analysis (client-side value validation, server authority) is not
  independently assessed by this fixture.
- Data privacy compliance (GDPR, COPPA) is out of scope for this spec; those
  require legal review beyond code scanning.
