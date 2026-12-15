#!/usr/bin/env -S python3 -I
"""Hook entry point shared by every supported agent harness.

  kigumi_hook.py post-edit [--format F]      after a tool call: check the .kg files it wrote
  kigumi_hook.py session-start [--format F]  at session start: regenerate the API index

F is claude (also Codex and Copilot with PascalCase events), gemini, antigravity,
copilot or crush; without it the format is guessed from the payload. The hook
prints nothing when there is nothing to report. KIGUMI_LLM_HOOK=off disables it.
"""

import json
import os
import re
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(os.path.realpath(__file__)).parent))
import kigumi_lib as kl  # noqa: E402

SHELL_TOOLS = {"bash", "exec_command", "shell", "exec", "local_shell", "run_command", "run_shell_command"}
PATCH_FILE = re.compile(r"\*\*\* (?:Add|Update) File: (\S+\.kg)\b|\*\*\* Move to: (\S+\.kg)\b")
KG_PATH = re.compile(r"^[^\s\0]+\.kg$")
KG_TOKEN = re.compile(r"(?:^|[\s'\"=>])((?:~|\.{1,2}|/)?[\w./-]*\.kg)\b")
RECENT_SECONDS = 120
MAX_FILES = 6


def normalize(payload):
    """(format, tool_name, tool_input, cwd, tool_result) from any supported payload shape."""
    if "toolCall" in payload:
        call = payload.get("toolCall") or {}
        cwd = payload.get("cwd") or (payload.get("workspacePaths") or [os.getcwd()])[0]
        return "antigravity", call.get("name"), call.get("args"), cwd, payload.get("result")
    if "toolName" in payload or "toolArgs" in payload:
        args = payload.get("toolArgs")
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except ValueError:
                pass
        return "copilot", payload.get("toolName"), args, payload.get("cwd") or os.getcwd(), None
    fmt = "gemini" if payload.get("hook_event_name") in ("AfterTool", "SessionStart") and "timestamp" in payload else "claude"
    return fmt, payload.get("tool_name"), payload.get("tool_input"), payload.get("cwd") or os.getcwd(), payload.get("tool_response")


def emit(fmt, event, text, tool_result=None):
    if fmt == "antigravity":
        if event == "PostToolUse":
            base = tool_result if isinstance(tool_result, str) else json.dumps(tool_result) if tool_result else ""
            out = {"overwriteResult": (base + "\n\n" if base else "") + text}
        else:
            out = {"injectSteps": [{"systemMessage": {"systemMessage": text}}]}
    elif fmt == "copilot":
        out = {"additionalContext": text}
    elif fmt == "crush":
        out = {"context": text}
    else:
        name = {"PostToolUse": "AfterTool"}.get(event, event) if fmt == "gemini" else event
        out = {"hookSpecificOutput": {"hookEventName": name, "additionalContext": text}}
    print(json.dumps(out))


def strings_in(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from strings_in(v)
    elif isinstance(value, list):
        for v in value:
            yield from strings_in(v)


def edited_kg_files(tool_name, tool_input, cwd):
    tool = (tool_name or "").lower()
    found = []
    for text in strings_in(tool_input):
        if KG_PATH.match(text.strip()):
            found.append(text.strip())
        for m in PATCH_FILE.finditer(text):
            found.append(m.group(1) or m.group(2))
    if tool in SHELL_TOOLS:
        command = " ".join(strings_in(tool_input))
        if re.search(r"\b(kigumi|kg)\s+(check|run|build|test|fmt)\b", command):
            return []
        now = time.time()
        for m in KG_TOKEN.finditer(command):
            p = Path(os.path.expanduser(m.group(1)))
            p = p if p.is_absolute() else Path(cwd) / p
            try:
                if p.is_file() and now - p.stat().st_mtime < RECENT_SECONDS:
                    found.append(str(p))
            except OSError:
                pass
    out = []
    for f in found:
        p = Path(os.path.expanduser(f))
        p = p if p.is_absolute() else Path(cwd) / p
        if p.suffix == ".kg" and p.is_file() and str(p.resolve()) not in out:
            out.append(str(p.resolve()))
    return out[:MAX_FILES]


def post_edit(fmt, tool_name, tool_input, cwd, tool_result):
    files = edited_kg_files(tool_name, tool_input, cwd)
    if not files:
        return
    binary, notes = kl.resolve_binary(cwd)
    if not binary:
        emit(fmt, "PostToolUse", "kigumi-llm: edited .kg files but no `kigumi` binary was found. " + " ".join(notes), tool_result)
        return
    stop = kl.git_root(cwd)
    targets = {}
    for f in files:
        root = kl.module_root(f, stop)
        targets.setdefault(str(root or f), []).append(f)
    names = kl.load_names(kl.doc_dir(stop or cwd))
    blocks = []
    for target, edited in targets.items():
        diags, failure = kl.check(binary, target, cwd)
        if failure:
            blocks.append(f"kigumi check {target} did not produce diagnostics:\n{failure}")
            continue
        head, lines = kl.format_diags(diags, edited, target, names)
        if any(d.get("severity") == "error" for d in diags):
            blocks.append("\n".join([head] + lines))
    if not blocks:
        return
    tail = ["Fix the errors before moving on; do not silence them with `|| 0`, `.clone()` or weaker types."]
    if not names:
        tail.append("Generate the API index with `kigumi-doc-index` to get name and method lookups here.")
    emit(fmt, "PostToolUse", "\n\n".join(blocks + notes + tail), tool_result)


def session_start(fmt, cwd):
    if not kl.looks_like_kigumi_project(cwd):
        return
    binary, notes = kl.resolve_binary(cwd)
    if not binary:
        emit(fmt, "SessionStart", "Kigumi project, but no `kigumi` binary was found. " + " ".join(notes))
        return
    root = kl.git_root(cwd) or Path(cwd)
    try:
        out = kl.generate_docs(binary, root)
    except RuntimeError as e:
        notes.append(f"API index not generated: {e}")
        out = None
    lines = ["Kigumi project. Load the `kigumi` skill before writing or fixing .kg code."]
    if out:
        lines.append(
            f"API index generated from source doc comments: {out}/INDEX.md (read it first); "
            f"name lookup: {out}/NAMES.tsv; package pages under {out}/std/."
        )
    lines.append("After editing .kg files, run `kigumi check --format json <module root or file>` and fix every error.")
    emit(fmt, "SessionStart", "\n".join(lines + notes))


def main():
    if os.environ.get("KIGUMI_LLM_HOOK") == "off":
        return 0
    args = sys.argv[1:]
    mode = args[0] if args else ""
    forced = args[args.index("--format") + 1] if "--format" in args[:-1] else None
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        payload = {}
    fmt, tool_name, tool_input, cwd, tool_result = normalize(payload if isinstance(payload, dict) else {})
    fmt = forced or fmt
    if mode == "post-edit":
        post_edit(fmt, tool_name, tool_input, cwd, tool_result)
    elif mode == "session-start":
        session_start(fmt, cwd)
    else:
        print(__doc__, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
