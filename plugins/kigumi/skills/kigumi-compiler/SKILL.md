---
name: kigumi-compiler
description: "Work on the Kigumi compiler repository itself (Go module `kigumi`): lanes, fixtures, tests, diagnostics, reports. Use when changing internal/, std/ or testdata/ in that repository."
---

# Working in the Kigumi compiler repository

Read the repository's `AGENTS.md` first; it wins over this skill. This skill collects the rules that were broken most often in 2026-09 to 2026-12, with the reason each exists.

## Where you may write

- Work in your own git worktree. Do not touch another worktree, the main checkout, `docs/`, `docs-new/` or `README.md` (they are private and excluded from git, so worktrees do not have them).
- No `git commit`, `stash`, `reset`, `checkout`, `clean`, `tag` or `push` unless the task says so for that exact command. Leave the change staged or unstaged and report.
- Remove only directories and processes you created. Other agents run lanes and remote test directories in parallel; a cleanup that kills or deletes theirs has happened before.

## Tests: run little, wait for notifications

Measured over 4,000 subagents: about 400 hours went to sleep-and-poll loops and about 290 hours to `go test`, while the compiler itself took under 30 hours.

- Let `kigumi-test` pick the tests. `kigumi-test select` prints the `go test` commands that cover your diff against HEAD (changed packages and their reverse dependencies, the changed fixtures by their exact subtest names, fixtures reached through changed std packages, a sample of the corpus for compiler changes); `kigumi-test run` runs them through `go test -json`, prints only failures with their output, and fails when a `-run` pattern matched nothing. It ends with `PARTIAL` and the whole-corpus checks it left out.
- When you run go test by hand: filtered only (`go test ./internal/<pkg> -run '<pattern>' -timeout 10m`, `-parallel` at most 4), never the whole driver package or `./...` inside a lane. A `-run` pattern that matches nothing passes silently; `kigumi-lane-test` (scripts/lane-test.sh) fails on it.
- Do not hand-edit derived files. `kigumi-test regen` rewrites, for the fixtures your diff added or changed only and in the right order: the manifest (a full run, only when fixtures were added, moved, removed or changed their `stage:` header), the sem / parser / fmt / mir expectations, the RC pins and `addedAfterBaseline`, and the goldens whose generators you touched. `--annotate` writes `//~` markers for the diagnostics of a new sem fixture. Review the diff it prints; it never commits. Never run `UPDATE=1` over `./...`, and never filter `TestManifestFresh` with `-run` (a filtered run writes empty entries for every fixture it skipped).
- No `-race`, sanitizers or the RC checker inside a lane.
- `-count=1` only when you changed a non-Go input (testdata, std). Otherwise let the test cache work.
- Give every `go test` an explicit tool timeout (the Bash default of two minutes killed about 290 runs that were then started again) or run it in the background and wait for the completion notification. Do not write `sleep`/`pgrep` loops.
- Heavy suites (`TestManifestFresh`, `TestRCCallCounts`, the native corpus) belong on master verification or the shared remote test machine, not in a local loop.

## Fixtures and backends

- Fixtures live in `testdata/<kind>/<group>/<name>.txtar` (`testdata/README.md` lists kinds and groups). A fixture is one oracle; a new run fixture must fail on the base commit before your change.
- Every run fixture is executed by the MIR VM and by the native backend. Check both; "works on VM" is not done.
- New run fixtures belong in `addedAfterBaseline` in `internal/toolchain/driver/rc_call_count_test.go`; `kigumi-test regen` adds, removes and renames those keys and re-pins the totals. Do not edit `baselineRCCalls`.

## Writing Kigumi in std, examples and fixtures

Use the `kigumi` skill and the generated API index. In this repository the binary on PATH is often older than HEAD; `kigumi-resolve` tells you, and `kigumi-resolve --build` builds the checkout into the cache.

## Diagnostics

- A new or changed diagnostic gets a `help` line that shows the correct code to write.
- Messages must not cite private documents (`(v2.6 C1)`, section numbers, ledger ids). Users and agents cannot read them.
- When you rename or remove a language name or std API, grep std, examples, testdata, diagnostic texts and the kigumi-llm skill for the old name in the same change. After `Unit` became `Void`, the `main` diagnostic kept recommending `Unit!` for a day and agents followed it.

## Comments

- `///` doc comments on pub declarations are the source of the generated API docs that agents read. Write one for every pub declaration you add, and keep it true.
- Implementation comments default to none. When one is needed, it states a non-obvious fact or why another approach was not taken, in one line. No document numbers, dates, review ids, lane names or work logs.

## Report

End with a report that has: cause, design, changes, every command you ran with its result, the HEAD or binary commit you tested against, and what is still open. Do not call something done without the command output that shows it. Partial work is reported as partial.
