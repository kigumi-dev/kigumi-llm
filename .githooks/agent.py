"""Tell whether git was started from inside a coding agent rather than by a person.

KIGUMI_LLM_HUMAN=1 marks a person typing in an agent's shell (Claude Code's `!`, or an IDE
terminal where the Claude Code extension sets CLAUDECODE).
"""
import os
import subprocess

ENV_MARKERS = {
    "CLAUDECODE": "claude",
    "CLAUDE_CODE_REMOTE": "claude",
    "CODEX_THREAD_ID": "codex",
    "CODEX_CI": "codex",
}
PROGRAMS = {
    "aider", "agy", "amp", "antigravity", "claude", "codex", "copilot", "crush",
    "cursor-agent", "gemini", "goose", "kiro-cli", "omp", "opencode", "pi", "qwen",
}
INTERPRETERS = {"bun", "deno", "node", "python", "python3"}


def program(args):
    for word in args.split():
        if word.startswith("-"):
            continue
        name = os.path.basename(word).lstrip(".").removesuffix("-wrapped")
        for ext in (".js", ".mjs", ".cjs", ".ts"):
            name = name.removesuffix(ext)
        if name not in INTERPRETERS and not name.startswith("python3."):
            return name
    return ""


def ancestry():
    found, pid = [], os.getppid()
    for _ in range(64):
        if pid <= 1:
            break
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                args = f.read().replace(b"\0", b" ").decode(errors="replace").strip()
            with open(f"/proc/{pid}/stat") as f:
                ppid = int(f.read().rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            try:
                out = subprocess.run(["ps", "-o", "ppid=", "-o", "args=", "-p", str(pid)],
                                     capture_output=True, text=True, check=False).stdout.strip()
                head, _, args = out.partition(" ")
                ppid = int(head)
            except (OSError, ValueError):
                break
        found.append(args)
        pid = ppid
    return found


def detect(env, ancestors):
    if env.get("KIGUMI_LLM_HUMAN") == "1":
        return None
    for var, name in ENV_MARKERS.items():
        if env.get(var):
            return name
    if env.get("AI_AGENT"):
        return env["AI_AGENT"].split("_")[0]
    for args in ancestors:
        name = program(args)
        if name in PROGRAMS:
            return name
    return None


def current():
    return detect(os.environ, ancestry())
