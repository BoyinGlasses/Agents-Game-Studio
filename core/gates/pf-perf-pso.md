> Gate definition. The spawning skill passes this file's path to the director role; that role reads it — the parent session should not.

# PF-PERF-PSO — Frame Budget, Memory & PSO/Shader-Stutter Gate

Core role: `technical-director` | Lens role: `performance-analyst` | Model effort: `high` | Domain: CPU/GPU frame time, VRAM/RAM caps, GC zero-alloc hot paths, PSO/shader warmup

**Trigger**: During `ags-diagnose` (`perf` mode) and Polish/Release readiness reviews

**Context to pass**:
- `project.yaml` `performance.*` budgets and `engine`
- Profiler capture report or `.ags/state/perf-receipt.json` (`ags bridge probe`)
- Hot-path source files and shader/VFX specs in scope

**Prompt**:
> "Compare measured CPU, GPU, memory/VRAM, draw-call, and GC-allocation telemetry against `project.yaml` `performance.*` budgets (`16.67ms` @ 60fps; `8.3–11.1ms` stereo for `vr-spatial`). Are PSO / shader-compilation caches pre-warmed so first-use combat/VFX never stutters? Are hot loops free of per-frame heap allocations and unbatched overdraw? Treat placeholder or synthetic numbers as unmeasured (`NOT ASSESSED`). Return `APPROVE`, `CONCERNS [near-budget warnings]`, `REJECT [budget breach or unmitigated PSO hitch]`, or `NOT ASSESSED [no real profiler capture]`."

**Verdicts**: APPROVE / CONCERNS / REJECT / NOT ASSESSED *(precedence: `REJECT > CONCERNS > NOT ASSESSED > APPROVE`)*

**Special Handling**:
- Strictly read-only: start line 1 with `PF-PERF-PSO: <VERDICT>`.
- Never emit `APPROVE` without real measured timing data; unmeasured profiles MUST return `NOT ASSESSED`.
