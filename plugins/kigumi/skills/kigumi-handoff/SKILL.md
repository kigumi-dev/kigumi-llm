---
name: kigumi-handoff
description: Write or pick up a handoff between agents (Claude, Codex, omp) on the Kigumi repositories. Use when ending a long session, when a usage limit is near, or when told to continue someone else's work.
---

# Handoff

Agents on these repositories used to start by reading whole conversation logs to find out where work stopped, and still missed staged lanes and took over rulings nobody had made. A handoff file replaces that.

## Writing one

Write `handoff/<YYYY-MM-DD>-<agent>.md` in the place the repository's AGENTS.md names (default: the private docs directory), at most 100 lines, using `templates/handoff.md` from kigumi-llm:

1. Base: branch, HEAD hash, commits not pushed, whether the tree is dirty and what is staged.
2. Lanes: name, worktree or remote directory, base commit, state (running / reported / reviewed / merged as `<sha>`), next step. Put any lane that is finished but not merged first.
3. Rulings: id, question, recommended option, `decided-by` (the user's message date and one quoted line), commit that implemented it. A ruling with an empty `decided-by` is not decided; do not implement it.
4. Do not: actions that were refused or caused trouble in this session.
5. Leftovers: running processes, temporary and remote directories (with the agent that owns them), cache sizes.
6. Verification: the last full test, sanitizer and RC runs, with date and result.
7. Next three steps.

## Picking one up

1. Read the newest handoff, then compare it with `git log`, `git status` and the worktree list. Report every mismatch before changing anything.
2. Treat lanes and directories you did not create as someone else's until the handoff says otherwise.
3. Do not re-run work the handoff marks as verified unless the base moved.
