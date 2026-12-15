# Agent rules (Kigumi)

Proposed replacement for the repository's AGENTS.md: one short file that Claude Code, Codex and omp all read natively. The two points marked DECIDE contradict each other in today's rule files and need a ruling before this is adopted.

## Before you start

- Load the `kigumi` skill before writing .kg code and `kigumi-compiler` before changing internal/, std/ or testdata/.
- The API docs are generated from `///` doc comments (`kigumi-doc-index`). Read INDEX.md instead of guessing names.
- Check `git status` and the newest handoff file; treat worktrees, lanes and remote directories you did not create as someone else's.

## External writes need explicit, per-action permission

`git push` (including tags), `gh pr|issue|release` writes, comments, reviews, forks and edits of PR or issue text. Show the exact target, diff, commit message and full body first. "Prepare a PR" or "continue" is not permission.

- DECIDE: master pushes. Memory says they were allowed from 2026-11-08; this file says they need permission.

## Commits

- DECIDE: whether agents may commit without asking (Codex rules allow `git commit`; this file and the global rules say ask).
- One English line, `type: subject` with type from fix add test feat refactor chore style ci perf docs; no scope, no body, no AI attribution. The `commit-msg` hook in kigumi-llm checks this.
- One topic per commit. The subject describes the whole diff; check it against `git diff --cached --stat`.
- `docs/`, `docs-new/`, `README.md` and `mod.local.kg` are private and never committed.

## Code

- Implementation comments default to none; when needed, one line stating a non-obvious fact or why another approach was not taken. No document numbers, dates, review ids or work logs.
- Every pub declaration gets a `///` doc comment; those comments are what agents read.
- Files around 200 lines are a guideline, not a test.
- Diagnostics get a `help` line with the correct form and never cite private documents.

## Tests

- Lanes run `kigumi-test run` (the tests the diff reaches) or filtered tests by hand (`kigumi-lane-test`). No `./...`, `-race`, sanitizers or RC checker outside master verification.
- Derived files (manifest, expectations, RC pins, goldens) are rewritten by `kigumi-test regen`, never by hand and never with `UPDATE=1 ./...`.
- Wait for completion notifications; no sleep loops.
- A claim in a report or commit message needs a test that shows it, on both the VM and native backends for run fixtures.

## Decisions

- Do not choose between open design options yourself. Write them as `proposed` with options, trade-offs and what other languages do, and stop.
- A ruling counts only with `decided-by: user (<date>, "<quoted line>")`.

## Ending a session

- Write a handoff (skill `kigumi-handoff`) and remove only what you created.
