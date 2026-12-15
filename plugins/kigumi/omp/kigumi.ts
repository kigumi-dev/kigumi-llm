// @ts-nocheck
// omp extension: regenerate the Kigumi API index at session start and check .kg files after edits.
// The work is done by scripts/kigumi_hook.py, the same script the Claude Code and Codex hooks call.
import { spawn, spawnSync } from "node:child_process";
import { realpathSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(realpathSync(fileURLToPath(import.meta.url)));
const hook = path.join(here, "..", "scripts", "kigumi_hook.py");
const WATCHED = new Set(["edit", "write", "bash"]);

function runHook(mode, payload) {
  const result = spawnSync(hook, [mode], {
    input: JSON.stringify(payload),
    encoding: "utf8",
    timeout: 120_000,
  });
  if (result.status !== 0 || !result.stdout.trim()) return undefined;
  try {
    return JSON.parse(result.stdout).hookSpecificOutput?.additionalContext;
  } catch {
    return undefined;
  }
}

export default function (pi) {
  pi.on("session_start", async (_event, ctx) => {
    if (process.env.KIGUMI_LLM_HOOK === "off") return;
    const child = spawn(hook, ["session-start"], { stdio: ["pipe", "ignore", "ignore"], detached: false });
    child.stdin.end(JSON.stringify({ cwd: ctx?.cwd ?? process.cwd() }));
  });

  pi.on("tool_result", async (event, ctx) => {
    if (event.isError || !WATCHED.has(event.toolName)) return;
    const additionalContext = runHook("post-edit", {
      cwd: ctx?.cwd ?? process.cwd(),
      tool_name: event.toolName,
      tool_input: event.input,
    });
    return additionalContext ? { additionalContext } : undefined;
  });
}
