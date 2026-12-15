# kigumi-llm

Skills, hooks, language-server settings and test commands for coding agents that write Kigumi. Claude Code, Codex and omp read the shared core directly; Gemini CLI, Antigravity, Copilot CLI, pi, OpenCode and Crush get adapters.

At session start the agent receives an API index that `kigumi doc` generates from the `///` doc comments in the source. Right after the agent writes a `.kg` file, `kigumi check` runs, and the hook returns the compiler's help together with the import lines and real method names looked up in the index. For the compiler repository itself, `kigumi-test` runs only the tests a diff reaches and rewrites derived files such as the manifest and the RC pins.

## Layout

- `plugins/kigumi/`: the shared core. Skills, the hook (`scripts/kigumi_hook.py`, one script for every harness, output chosen with `--format`), `bin/` commands, the Claude Code and Codex plugin manifests, the omp extension and TTSR rule, `.lsp.json`.
- `harness/<name>/`: adapters for Gemini CLI, Antigravity, Copilot CLI, pi, OpenCode and Crush, mostly symlinks into the core.
- `codex/`, `omp/`: config templates with an `@KIGUMI_LLM@` placeholder for the install path.
- `.githooks/`: this repository's own git hooks. `git-hooks/` is for Kigumi checkouts.
- `scripts/`: the install script and the checks below. `templates/`: AGENTS.md, lane prompt, lane environment and handoff templates for the Kigumi repositories.
- `nix/`, `flake.nix`: the package, home-manager module and dev shells (`ci` holds every tool `scripts/check` uses). `tests/`: unit tests. `.github/`: CI and Dependabot.
- `research/`: the investigation behind this repository. It quotes the user, so it is listed in `.git/info/exclude` and never committed.

## Installing for a user

When a user asks you to install kigumi-llm:

1. Find which harnesses they use: the commands on PATH (`claude`, `codex`, `omp`, `gemini`, `agy`, `copilot`, `pi`, `opencode`, `crush`) and their config directories (`~/.claude`, `~/.codex`, `~/.omp`, `~/.gemini`, `~/.copilot`, `~/.pi`, `~/.config/opencode`, `~/.config/crush`).
2. If their home directory is managed by home-manager in a flake, add the input and module from "Install with Nix" to that flake, enable the harnesses from step 1, and let the user run the switch. Otherwise keep this clone where it is, since the installed links point into it, and follow "Install without Nix".
3. Never overwrite an existing config file. Show the user the exact change or merge and wait for a yes.
4. For Codex, run `kigumi-codex-trust` inside a Kigumi project afterwards.
5. Report what was installed for each harness, and what was left for the user to merge or run.

## Install with Nix

The flake provides `packages`, `overlays.default`, `homeModules.default` and `devShells`.

```nix
{
  inputs.kigumi-llm = {
    url = "github:kigumi-dev/kigumi-llm";
    inputs.nixpkgs.follows = "nixpkgs";
  };
}
```

```nix
{ inputs, ... }:
{
  imports = [ inputs.kigumi-llm.homeModules.default ];

  programs.kigumi-llm = {
    enable = true;
    antigravity.enable = true;
    copilot.enable = true;
    # kigumiBin = "/path/to/kigumi";  # exported as KIGUMI_BIN; default is kigumi on PATH
  };
}
```

`enable` turns on `claude.enable`, `agentsSkills.enable` and `omp.enable` by default. `antigravity`, `gemini`, `copilot`, `pi`, `opencode` and `crush` are off by default; `opencode` and `crush` replace an unmanaged config file.

The Claude Code plugin goes to `~/.claude/skills/kigumi` and loads as a personal plugin. `~/.codex/hooks.json` is shared with other tools, so the module does not write it; it exposes the hooks as the Nix value `config.programs.kigumi-llm.codexHooks` to merge into your own config. Then run `kigumi-codex-trust` once inside a Kigumi project: Codex skips untrusted hooks without a warning.

For a compiler checkout's dev shell, add the package and set `CLAUDE_CODE_PLUGIN_DIRS`. Only Claude Code started from that shell loads the plugin. `nix develop github:kigumi-dev/kigumi-llm#kigumi` gives the same shell.

```nix
devShells.default = pkgs.mkShell {
  packages = [ inputs.kigumi-llm.packages.${system}.default ];
  env.CLAUDE_CODE_PLUGIN_DIRS = inputs.kigumi-llm.packages.${system}.default.claudePlugin;
};
```

## Install without Nix

`scripts/install.sh [--apply] [claude|codex|omp|gemini|antigravity|copilot|pi|opencode|crush|git|all]` prints the steps for each harness. With `--apply` it creates only the links and files that do not exist yet, and prints what to merge into an existing config.

## Harnesses

| Harness | What it gets | Verified |
|---|---|---|
| Claude Code | skills, PostToolUse and SessionStart hooks, `kigumi lsp`, `bin/` on PATH | hooks, skills and LSP diagnostics through `--plugin-dir`, `CLAUDE_CODE_PLUGIN_DIRS` and `~/.claude/skills/` |
| Codex | skills, PostToolUse and SessionStart hooks | the hook runs after apply_patch and its output reaches the model; plugin install from the local marketplace (plugins cannot carry hooks) |
| omp | skills, TTSR rule, extension, `lsp.json` | extension hook, skills, TTSR rule, LSP diagnostics |
| OpenCode | skills from `~/.agents/skills`, LSP in `opencode.json` | skill discovery, LSP diagnostics |
| Gemini CLI | extension with skills and an AfterTool hook | `gemini extensions validate`, link, skill discovery; the model could not be called (personal sign-in ended) |
| Antigravity | plugin with skills, rule and PostToolUse hook | `agy plugin validate --strict`; not signed in on the test machine |
| Copilot CLI | skills, postToolUse hook | hook input and output in unit tests; GitHub sign-in failed on the test machine |
| pi | extension, skills | project install; not run (no provider credentials) |
| Crush | skills, LSP and hook in `crush.json` | config checked against Crush's JSON schema only |

Amp, Goose and Kiro CLI (3.7.1 or later) also read `~/.agents/skills`, so `agentsSkills.enable` gives them the skills, without hooks or LSP.

The omp and Crush language servers start only when the working directory has `mod.kg` or a `.kg` file at its top (`std` in the compiler repository).

## Commands

| Command | What it does |
|---|---|
| `kigumi-doc-index` | runs `kigumi doc` on std and the module and writes `INDEX.md` and `NAMES.tsv` |
| `kigumi-check-brief FILE...` | short `kigumi check` output with help and index lookups |
| `kigumi-resolve [--build]` | prints which `kigumi` is used; in a compiler checkout, builds HEAD into the cache |
| `kigumi-test select\|run\|regen` | picks and runs the tests a diff reaches, rewrites derived files |
| `kigumi-codex-trust` | trusts the kigumi hooks that Codex sees in this directory |
| `kigumi-lane-test` | `go test` wrapper that fails when `-run` matches nothing |
| `kigumi-lint-comments` | checks comments on added lines (called from `git-hooks/pre-commit`) |

`kigumi-test` runs inside the compiler repository:

```sh
kigumi-test select              # go test commands for the diff against HEAD
kigumi-test run                 # run them; print only failures and zero-match patterns
kigumi-test regen --dry-run     # derived files that would be rewritten, and in what order
kigumi-test regen --annotate    # expectations, //~ annotations, manifest and RC pins for added fixtures
```

`run` covers the changed packages and their reverse dependencies, the subtests of changed fixtures, and the fixtures that import a changed std package; a compiler change also adds a fixed sample of the corpus. `TestManifestFresh` and `TestRCCallCounts` mean something only over the whole corpus, so `run` names them under `PARTIAL` when they are needed (`--with-heavy` runs them). `regen` touches only fixtures the diff added or changed, and never commits.

## Working on this repository

Run `scripts/check` before every commit. `nix develop .#ci --command scripts/check` gives it every tool at the version CI uses; without Nix it uses the tools on PATH and skips the missing ones (under `CI=true` a missing tool fails). Name groups to run part of it, for example `scripts/check docs skills`. The flake sees only files git tracks, so `git add` new files before the `nix` group.

| Group | What it checks |
|---|---|
| `tests` | the unit tests in `tests/`, the syntax of every Python script |
| `docs` | markdownlint-cli2 (`.markdownlint-cli2.jsonc`), typos, relative links with lychee `--offline`, `.editorconfig` |
| `scripts` | shellcheck on the sh scripts (found by shebang), ruff (`ruff.toml`), `node --check` on the two TypeScript extensions |
| `skills` | the Agent Skills spec through `skills-ref` (`agentskills validate`), SKILL.md under 500 lines, the skill list in `nix/home-module.nix`, tracked symlinks |
| `harness` | `claude plugin validate --strict` (only the warning about `bin/` is accepted, because Claude Code puts `bin/` on PATH), `gemini extensions validate`, `agy plugin validate --strict`, the Codex rules through `codex execpolicy check`, the JSON Schemas from SchemaStore, opencode.ai and charm.land (templates rendered first), JSON syntax, one version across the manifests and `nix/package.nix` |
| `workflows` | actionlint, zizmor, the Dependabot schema |
| `commits` | every commit message in history against `.githooks/commit-msg --history` |
| `nix` | `nix flake check`, nixfmt |
| `examples` | `scripts/verify-examples` against a kigumi compiler from `KIGUMI_BIN` or `kigumi-resolve`; not in the default set |

The harness validators run with a temporary `HOME`, so they never read or write your own agent config.

CI (`.github/workflows/ci.yml`) runs the default groups in the `ci` dev shell on every push to main, every pull request and every Monday. A second job builds kigumi-dev/kigumi main and runs `examples`, so a language change that breaks a skill example shows up within a week. Actions are pinned to commit SHAs, and Dependabot proposes updates only after a 7-day cooldown.

- Every claim about Kigumi in a skill needs an example under `plugins/kigumi/skills/kigumi/examples/` or a check you ran. After editing skills, run `scripts/check skills examples`.
- After editing `plugins/kigumi/rules/`, run `scripts/verify-ttsr ~/Git/kigumi/std ~/Git/kigumi/examples ~/Git/exp`; it must report 0 false positives on correct code. CI does not run it, since it needs omp and the three checkouts.
- Scripts use Python 3 stdlib or POSIX sh only. Hooks stay silent when there is nothing to report and never write to a project directory.
- Never push or tag. Commits are allowed; follow the rules below.

## Commits

One commit is one logical change, following Git's SubmittingPatches ("make separate commits for logically separate changes") and the kernel's "Separate your changes":

- It can be described in one line, reviewed on its own and reverted on its own. If the subject needs "and" to join unrelated things, split the commit.
- It leaves the repository working: `python3 -m unittest discover -s tests` passes at every commit, so `git bisect` never lands on a broken tree.
- A change carries its own tests, examples and the documentation that describes it. Lock files and generated data go with the change that needs them.
- Moves and renames, formatting, and behaviour changes are separate commits. A fix found on the way goes in its own commit.
- Order commits so each one only depends on earlier ones (library before the plugins that call it, plugins before the packaging that ships them).

The subject is one English line in the Kigumi style: `type: subject` with type from fix, add, test, feat, refactor, chore, style, ci, perf, docs; lowercase subject in the imperative that names what the whole diff does; no scope and no prose body.

Unlike the Kigumi repositories, this one records on purpose that an LLM wrote a commit. The agent ends the message with one `Assisted-by: AGENT:MODEL` trailer in the format of the Linux kernel's AI coding assistants guide, for example `Assisted-by: Claude:claude-opus-5-5`. GitHub does not parse this trailer, so it adds no co-author and links no account. Never write `Co-Authored-By:` (GitHub shows it as a co-author), `Claude-Session:` or any session URL, and never put an email address in the trailer. `git commit --trailer "Assisted-by: Claude:claude-opus-5-5"` adds the trailer.

## Git hooks

`.githooks/` checks the rules above without Nix. (`git-hooks/` is for Kigumi checkouts, whose rules reject any AI attribution; it is not used here.) Git does not enable hooks on clone, so `core.hooksPath` has to be set once per clone. Claude Code sets it at session start through `.claude/settings.json`. With any other agent, run `git config --local core.hooksPath` before the first commit, and if it prints nothing, run `git config core.hooksPath .githooks`.

- `commit-msg` checks the subject form, rejects a prose body, `Co-Authored-By:`, `Claude-Session:`, session URLs and email addresses, and requires an `Assisted-by:` trailer when the commit is made from inside a coding agent.
- `pre-push` refuses any push started from inside a coding agent. Only the user pushes.
- `agent.py` decides whether git runs inside an agent. It looks first at the variables a harness sets in its tool shell (`CLAUDECODE`, `CLAUDE_CODE_REMOTE`, `CODEX_THREAD_ID`, `CODEX_CI`, `AI_AGENT`), then at the command lines of the parent processes (`claude`, `codex`, `omp`, `pi`, `gemini`, `agy`, `copilot`, `opencode`, `crush`, `amp`, `goose`, `kiro-cli`, `cursor-agent`, `aider`, `qwen`). This was checked inside Claude Code, Codex and omp; omp sets no marker variable and is found through its process.
- The Claude Code IDE extension also sets `CLAUDECODE` in its terminals. A person committing or pushing there, or through Claude Code's `!`, sets `KIGUMI_LLM_HUMAN=1`. Agents never set it and never pass `--no-verify`.

`.claude/settings.json` also turns off Claude Code's own attribution (`attribution.commit` and `attribution.pr` empty, `sessionUrl` false), so the harness stops adding `Co-Authored-By:` and `Claude-Session:`, and it denies `git push` and `git tag`. Do not override these in `.claude/settings.local.json`.
