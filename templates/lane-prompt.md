# Lane {KEY}: {one-line title}

You implement one change in the Kigumi compiler. Work only in the git worktree {WORKTREE} (detached at {BASE}). Load the `kigumi-compiler` skill and follow it; the repository's AGENTS.md wins over it. Load the `kigumi` skill before writing .kg code.

## Task

{finding text, repro, expected behaviour}

## Environment

    source {KIGUMI_LLM}/templates/lane-env.sh   # PATH for zig, GOFLAGS=-p=2, GOMAXPROCS=4, caches under {SCRATCH}
Probe programs go in their own directories under {SCRATCH}/probe/ and are deleted at the end.

## Required steps

1. Reproduce on {BASE} and paste the output into the report. If it does not reproduce, stop and report.
2. Implement. Add a fixture that fails on {BASE} and passes now, on the VM and native backends.
3. Run only `{KIGUMI_LLM}/scripts/lane-test.sh ./internal/<pkg> -run '<pattern>'` for the packages you touched.
4. Do not commit. Leave the change in the worktree.

## Report ({REPORT_PATH})

Sections: cause, design, changes, commands run and their results, tested commit, open issues, and a proposed one-line commit subject (`fix: ...`). Finish with a summary of at most 10 lines.
