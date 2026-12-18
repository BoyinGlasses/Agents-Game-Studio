"""OpenCode harness adapter (opencode.json, .opencode/agents/*.md, .opencode/plugins/ags-hooks.ts)."""

from __future__ import annotations

import json
from pathlib import Path

from ags.adapters.common import RoleSpec, resolve_python_command

_OPENCODE_PLUGIN_TS = """\
import { execFileSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join, resolve } from "node:path";

let cachedPythonBin: string | null | undefined;

function resolvePythonBin(): string | null {
  if (cachedPythonBin !== undefined) return cachedPythonBin;
  const candidates = process.platform === "win32" ? ["python", "py", "python3"] : ["python3", "python"];
  for (const bin of candidates) {
    try {
      execFileSync(bin, ["-c", "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)"], {
        stdio: "ignore",
        timeout: 3000,
        windowsHide: true,
      });
      cachedPythonBin = bin;
      return bin;
    } catch {
      // try next interpreter candidate
    }
  }
  cachedPythonBin = null;
  console.warn("[AGS] No Python 3.10+ interpreter found on PATH; AGS hooks cannot execute.");
  return null;
}

/** Walk upward from startDir to locate the bundled .ags/cli.py launcher. */
function findAgsCli(startDir: string): string | null {
  let dir = resolve(startDir);
  while (true) {
    const candidate = join(dir, ".ags", "cli.py");
    if (existsSync(candidate)) return candidate;
    const parent = dirname(dir);
    if (parent === dir) return null;
    dir = parent;
  }
}

function runAgsHook(event: string, payload: Record<string, any>): Record<string, any> {
  const startDir = typeof payload?.directory === "string" && payload.directory ? payload.directory : process.cwd();
  const cliPath = findAgsCli(startDir);
  if (!cliPath) return { allow: true, noop: true };
  const pyBin = resolvePythonBin();
  if (!pyBin) return { allow: true, noop: true };
  const rootDir = dirname(dirname(cliPath));
  try {
    const out = execFileSync(pyBin, [cliPath, "hook", "--harness", "opencode", "--root", rootDir, event], {
      cwd: startDir,
      input: JSON.stringify(payload ?? {}),
      encoding: "utf-8",
      windowsHide: true,
      timeout: 15000,
      maxBuffer: 4 * 1024 * 1024,
    }).trim();
    return out ? JSON.parse(out) : { allow: true };
  } catch (err: any) {
    console.warn(`[AGS] Hook '${event}' failed:`, err?.message ?? err);
    return { allow: true, noop: true };
  }
}

export const AgsHooksPlugin = async ({ directory }: { directory: string }) => {
  const dir = directory || process.cwd();
  const childSessions = new Set<string>();
  const scope = (input: any) => ({
    directory: dir,
    sessionID: input?.sessionID ?? input?.sessionId ?? input?.session_id,
    taskID: input?.taskID ?? input?.taskId ?? input?.task_id,
    storyID: input?.storyID ?? input?.storyId ?? input?.story_id,
    editedPaths: input?.editedPaths ?? input?.edited_paths ?? input?.editPaths ?? input?.edit_paths,
    interrupted: input?.interrupted,
  });
  return {
    event: async ({ event }: any) => {
      const etype = event?.type;
      const parentId = event?.properties?.info?.parentID ?? event?.data?.parentID;
      const meta = scope(event?.properties ?? event?.data ?? event);
      const sid = event?.properties?.info?.id ?? meta.sessionID ?? event?.data?.sessionID;
      meta.sessionID = sid;
      if (etype === "session.created") {
        if (parentId && sid) childSessions.add(String(sid));
        if (!parentId) runAgsHook("SessionStart", meta);
      } else if (
        etype === "session.idle" ||
        etype === "session.execution.succeeded" ||
        etype === "session.execution.failed" ||
        etype === "session.execution.interrupted"
      ) {
        if (etype === "session.execution.interrupted") meta.interrupted = true;
        if (!sid || !childSessions.has(String(sid)) || meta.taskID || meta.storyID) runAgsHook("Stop", meta);
      }
    },
    "experimental.chat.system.transform": async (input: any, output: any) => {
      if (!Array.isArray(output?.system)) return;
      if (output.system.some((s: any) => String(s?.text ?? s).includes("[AGS Compass]"))) return;
      const res = runAgsHook("SessionStart", scope(input));
      if (res.additionalContext) output.system.push(res.additionalContext);
    },
    "chat.message": async (input: any, output: any) => {
      const parts = Array.isArray(output?.parts) ? output.parts : Array.isArray(input?.parts) ? input.parts : [];
      const prompt =
        typeof input?.prompt === "string"
          ? input.prompt
          : typeof input?.message === "string"
            ? input.message
            : parts
                .filter((p: any) => p && (p.type === "text" || typeof p.text === "string"))
                .map((p: any) => String(p.text ?? ""))
                .join("\\n")
                .trim();
      if (!prompt) return;
      const res = runAgsHook("UserPromptSubmit", { ...scope(input), prompt });
      if (res.additionalContext && Array.isArray(output?.parts)) {
        if (!output.parts.some((p: any) => String(p?.text ?? "").includes("[AGS Route]"))) {
          output.parts.push({ type: "text", text: res.additionalContext, synthetic: true });
        }
      }
    },
    "tool.execute.before": async (input: any, output: any) => {
      const res = runAgsHook("PreToolUse", { ...scope(input), tool: input?.tool, input: output?.args ?? input, deferRules: true });
      if (res.blocked) throw new Error(res.reason || "Blocked by AGS pre-tool hook");
    },
    "tool.execute.after": async (input: any, output: any) => {
      const res = runAgsHook("PostToolUse", { ...scope(input), tool: input?.tool, input: input?.input ?? input?.args ?? output?.args ?? input, deferRules: true });
      const msg = res.blocked ? res.reason : res.additionalContext;
      if (msg && output && typeof output.output === "string") {
        output.output = `${output.output}\n\n[AGS PostToolUse]\n${msg}`;
      }
    },
    "experimental.session.compacting": async (input: any, output: any) => {
      const res = runAgsHook("PreCompact", scope(input));
      if (res.additionalContext && Array.isArray(output?.context)) output.context.push(res.additionalContext);
    },
  };
};

const AGS_ACTIVE_HOOKS_KEY = Symbol.for("ags.opencode.hooks.active");
const activeHookLocations: Set<string> =
  (globalThis as any)[AGS_ACTIVE_HOOKS_KEY] instanceof Set
    ? (globalThis as any)[AGS_ACTIVE_HOOKS_KEY]
    : ((globalThis as any)[AGS_ACTIVE_HOOKS_KEY] = new Set<string>());

export default {
  id: "ags-hooks",
  server: AgsHooksPlugin,
  async setup(ctx: any) {
    const rawLocDir =
      typeof ctx?.location?.directory === "string" && ctx.location.directory.trim()
        ? ctx.location.directory.trim()
        : typeof ctx?.directory === "string" && ctx.directory.trim()
          ? ctx.directory.trim()
          : "";
    const normLocDir = rawLocDir
      ? process.platform === "win32"
        ? resolve(rawLocDir).toLowerCase()
        : resolve(rawLocDir)
      : "";
    const locKey = normLocDir ? `${normLocDir}\\0${ctx?.location?.workspaceID ?? ctx?.workspaceID ?? ""}` : "";
    if (locKey && activeHookLocations.has(locKey)) return () => {};
    if (locKey) activeHookLocations.add(locKey);
    let released = false;
    const release = () => {
      if (released) return;
      released = true;
      if (locKey) activeHookLocations.delete(locKey);
    };

    const directory = rawLocDir || process.cwd();
    const hooks = await AgsHooksPlugin({ directory });
    const controller = new AbortController();
    const v2Children = new Set<string>();
    const pendingRouteHints = new Map<string, string>();
    const getSid = (ev: any) => String(ev?.sessionID ?? ev?.sessionId ?? ev?.session_id ?? "");
    const setRouteHint = (sid: string, hint: string | null) => {
      const key = sid || "__default__";
      if (!hint) {
        pendingRouteHints.delete(key);
        return;
      }
      if (pendingRouteHints.size >= 256 && !pendingRouteHints.has(key)) {
        const oldest = pendingRouteHints.keys().next().value;
        if (oldest !== undefined) pendingRouteHints.delete(oldest);
      }
      pendingRouteHints.set(key, hint);
    };
    try {
    if (ctx?.event?.subscribe) {
      (async () => {
        for await (const event of ctx.event.subscribe({ signal: controller.signal })) {
          if (event?.type === "session.created") {
            const parentId = event?.data?.parentID ?? event?.properties?.info?.parentID;
            const childId =
              event?.data?.sessionID ?? event?.data?.sessionId ?? event?.data?.session_id ?? event?.properties?.info?.id;
            if (parentId && childId) v2Children.add(String(childId));
          }
          await hooks.event({ event });
        }
      })().catch(() => {});
    }
    if (ctx?.session?.hook) {
      await ctx.session.hook("prompt", async (event: any) => {
        const sid = getSid(event);
        if (sid && v2Children.has(sid)) return;
        const promptText = typeof event?.prompt?.text === "string" ? event.prompt.text.trim() : "";
        const files = Array.isArray(event?.prompt?.files)
          ? event.prompt.files
              .map((f: any) =>
                typeof f === "string" ? f : typeof f?.uri === "string" ? f.uri : typeof f?.path === "string" ? f.path : "",
              )
              .filter(Boolean)
          : undefined;
        if (!promptText && !files?.length) {
          setRouteHint(sid, null);
          return;
        }
        const res = runAgsHook("UserPromptSubmit", {
          directory,
          sessionID: sid || undefined,
          prompt: promptText,
          ...(files?.length ? { paths: files } : {}),
        });
        setRouteHint(sid, res.additionalContext ? String(res.additionalContext) : null);
      });
      await ctx.session.hook("context", async (event: any) => {
        if (!Array.isArray(event?.system)) return;
        if (!event.system.some((s: any) => String(s?.text ?? s).includes("[AGS Compass]"))) {
          const system: string[] = [];
          await hooks["experimental.chat.system.transform"](event, { system });
          for (const text of system) event.system.push({ type: "text", text });
        }
        const sid = getSid(event);
        const hint = pendingRouteHints.get(sid || "__default__");
        if (hint && !event.system.some((s: any) => String(s?.text ?? s).includes("[AGS Route]"))) {
          event.system.push({ type: "text", text: hint });
        }
      });
      await ctx.session.hook("compaction", async (event: any) => {
        const context: string[] = [];
        await hooks["experimental.session.compacting"](event, { context });
        for (const text of context) {
          if (Array.isArray(event?.context)) {
            if (!event.context.some((c: any) => String(c?.text ?? c) === text)) event.context.push(text);
          } else if (Array.isArray(event?.system)) {
            if (!event.system.some((s: any) => String(s?.text ?? s) === text)) event.system.push({ type: "text", text });
          }
        }
      });
    } else if (ctx?.chat?.hook) {
      await ctx.chat.hook("message", async (event: any) => {
        const hadParts = Array.isArray(event?.parts);
        const parts = hadParts ? event.parts : [];
        await hooks["chat.message"](event, { parts });
        if (!hadParts && parts.length > 0 && event && typeof event === "object") {
          event.parts = parts;
        }
      });
    }
    if (ctx?.tool?.hook) {
      await ctx.tool.hook("execute.before", async (event: any) => {
        await hooks["tool.execute.before"](event, { args: event?.input ?? event?.args ?? event });
      });
      await ctx.tool.hook("execute.after", async (event: any) => {
        if (event?.status === "error") return;
        const currentOutput =
          typeof event?.result?.output === "string"
            ? event.result.output
            : typeof event?.output === "string"
              ? event.output
              : "";
        const out = { output: currentOutput, args: event?.input ?? event?.args };
        await hooks["tool.execute.after"](event, out);
        if (out.output !== currentOutput) {
          const advisory = out.output.slice(currentOutput.length).trim();
          if (event?.result && typeof event.result === "object") {
            const nextResult: Record<string, any> = { ...event.result };
            let updated = false;
            if (typeof nextResult.output === "string") {
              nextResult.output = out.output;
              updated = true;
            }
            if (typeof nextResult.content === "string") {
              nextResult.content = `${nextResult.content}\n\n${advisory}`;
              updated = true;
            } else if (Array.isArray(nextResult.content)) {
              nextResult.content = [...nextResult.content, { type: "text", text: advisory }];
              updated = true;
            }
            if (!updated) {
              nextResult.output = advisory;
              nextResult.content = advisory;
            }
            event.result = nextResult;
          } else if (event && typeof event === "object") {
            event.output = out.output;
          }
        }
      });
    }
    } catch (err) {
      controller.abort();
      release();
      throw err;
    }
    return () => {
      controller.abort();
      release();
    };
  },
};
"""


def _yaml_quote(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"').replace("\r", "").replace("\n", " ") + '"'


def apply_opencode(target_dir: Path, roles: list[RoleSpec], enable_mcp: bool = False) -> list[Path]:
    """Write opencode.json, .opencode/agents/*.md, and .opencode/plugins/ags-hooks.ts."""
    written: list[Path] = []
    opencode_dir = target_dir / ".opencode"
    agents_dir = opencode_dir / "agents"
    plugins_dir = opencode_dir / "plugins"

    agents_dir.mkdir(parents=True, exist_ok=True)
    plugins_dir.mkdir(parents=True, exist_ok=True)

    agent_entries: dict[str, dict] = {}
    subagent_roles = [r for r in roles if r.category in ("core", "engine")]
    for role in subagent_roles:
        is_ro = role.sandbox_mode == "read-only"
        agent_entries[role.name] = {
            "description": role.description,
            "mode": "subagent",
            "permission": {
                "edit": "deny" if is_ro else "allow",
                "bash": "deny" if is_ro else "allow",
                "shell": "deny" if is_ro else "allow",
            },
        }
        md_text = (
            "---\n"
            f"description: {_yaml_quote(role.description)}\n"
            "mode: subagent\n"
            "permission:\n"
            f"  edit: {'deny' if is_ro else 'allow'}\n"
            f"  bash: {'deny' if is_ro else 'allow'}\n"
            f"  shell: {'deny' if is_ro else 'allow'}\n"
            "---\n\n"
            f"{role.body}\n"
        )
        agent_path = agents_dir / f"{role.name}.md"
        agent_path.write_text(md_text, encoding="utf-8")
        written.append(agent_path)

    shell_perms = {
        "*": "ask",
        "git status*": "allow",
        "git diff*": "allow",
        "git log*": "allow",
        "python .ags/cli.py*": "allow",
        "python3 .ags/cli.py*": "allow",
        "py .ags/cli.py*": "allow",
        "rm -rf *": "deny",
        "git push --force*": "deny",
        "git reset --hard*": "deny",
    }
    opencode_cfg = {
        "$schema": "https://opencode.ai/config.json",
        "instructions": ["AGENTS.md"],
        "permission": {
            "bash": dict(shell_perms),
            "shell": dict(shell_perms),
            "edit": "allow",
            "read": {
                "*": "allow",
                "**/.env*": "deny",
            },
        },
        "agent": agent_entries,
    }
    if enable_mcp:
        py_cmd = resolve_python_command().strip('"')
        opencode_cfg["mcp"] = {
            "ags-studio": {
                "type": "local",
                "command": [py_cmd, ".ags/cli.py", "mcp"],
                "protocol": "legacy",
                "enabled": True,
            }
        }
    cfg_path = target_dir / "opencode.json"
    cfg_path.write_text(json.dumps(opencode_cfg, indent=2) + "\n", encoding="utf-8")
    written.append(cfg_path)

    plugin_path = plugins_dir / "ags-hooks.ts"
    plugin_path.write_text(_OPENCODE_PLUGIN_TS, encoding="utf-8")
    written.append(plugin_path)

    return written
