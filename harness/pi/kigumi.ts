// @ts-nocheck
// pi extension: append the Kigumi check result to edit/write/bash tool results that touched .kg files.
import { spawnSync } from "node:child_process";
import { realpathSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const hook = path.join(path.dirname(realpathSync(fileURLToPath(import.meta.url))), "scripts", "kigumi_hook.py");

export default function (pi) {
  pi.on("tool_result", async (event, ctx) => {
    if (process.env.KIGUMI_LLM_HOOK === "off" || event.isError) return;
    const result = spawnSync(hook, ["post-edit", "--format", "claude"], {
      input: JSON.stringify({ cwd: ctx?.cwd ?? process.cwd(), tool_name: event.toolName, tool_input: event.input }),
      encoding: "utf8",
      timeout: 120_000,
    });
    let text;
    try {
      text = JSON.parse(result.stdout).hookSpecificOutput?.additionalContext;
    } catch {
      return;
    }
    if (!text) return;
    const content = Array.isArray(event.content) ? event.content : [];
    return { content: [...content, { type: "text", text }] };
  });
}
