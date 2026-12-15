#!/bin/sh
# Show (default) or apply the steps that wire kigumi-llm into each agent harness without Nix.
# usage: scripts/install.sh [--apply] [claude|codex|omp|gemini|antigravity|copilot|pi|opencode|crush|git|all]
# --apply only creates links and files that do not exist yet; an existing config is printed for a manual merge.
set -eu
repo="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
plugin="$repo/plugins/kigumi"
apply=0
[ "${1:-}" = "--apply" ] && { apply=1; shift; }
target="${1:-all}"

want() { [ "$target" = all ] || [ "$target" = "$1" ]; }
step() { if [ "$apply" = 1 ]; then echo "+ $*"; sh -c "$*"; else echo "  $*"; fi; }
render() { sed "s#@KIGUMI_LLM@#$repo#g" "$1"; }
link() {
  if [ -e "$2" ] || [ -L "$2" ]; then echo "  (exists, left as is) $2"; else step "mkdir -p '$(dirname "$2")' && ln -s '$1' '$2'"; fi
}
link_skills() { for s in "$plugin"/skills/*/; do link "${s%/}" "$1/$(basename "$s")"; done; }
write_new() {
  if [ -e "$1" ]; then
    echo "  (exists, merge by hand) $1:"
    sed 's/^/      /'
  elif [ "$apply" = 1 ]; then
    mkdir -p "$(dirname "$1")"; cat > "$1"; echo "+ wrote $1"
  else
    echo "  write $1"; cat > /dev/null
  fi
}

if want claude; then
  echo "Claude Code: the plugin under ~/.claude/skills (skills, hooks, LSP, bin/ on PATH)"
  link "$plugin" "$HOME/.claude/skills/kigumi"
fi
if want codex; then
  echo "Codex: skills under ~/.agents/skills, hooks in ~/.codex/hooks.json, then trust them"
  link_skills "$HOME/.agents/skills"
  render "$repo/codex/hooks.json.in" | write_new "$HOME/.codex/hooks.json"
  echo "  then, inside a Kigumi project: $plugin/bin/kigumi-codex-trust"
fi
if want omp; then
  echo "omp: skills, the TTSR rule, the check extension and the language server under ~/.omp/agent"
  link_skills "$HOME/.omp/agent/skills"
  link "$plugin/rules/kigumi-foreign-syntax.md" "$HOME/.omp/agent/rules/kigumi-foreign-syntax.md"
  link "$plugin/omp/kigumi.ts" "$HOME/.omp/agent/extensions/kigumi.ts"
  render "$repo/omp/lsp.json.in" | write_new "$HOME/.omp/agent/lsp.json"
fi
if want gemini; then
  echo "Gemini CLI: extension (skills and AfterTool hook)"
  step "gemini extensions link '$repo/harness/gemini'"
fi
if want antigravity; then
  echo "Antigravity: plugin (skills, rules, PostToolUse hook)"
  link "$repo/harness/antigravity" "$HOME/.gemini/config/plugins/kigumi"
fi
if want copilot; then
  echo "Copilot CLI: skills under ~/.agents/skills and a postToolUse hook"
  link_skills "$HOME/.agents/skills"
  printf '{"version": 1, "hooks": {"postToolUse": [{"type": "command", "bash": "%s post-edit --format copilot", "timeoutSec": 120}]}}\n' \
    "$plugin/scripts/kigumi_hook.py" | write_new "$HOME/.copilot/hooks/kigumi.json"
fi
if want pi; then
  echo "pi: extension and skills"
  link "$repo/harness/pi/kigumi.ts" "$HOME/.pi/agent/extensions/kigumi.ts"
  link_skills "$HOME/.agents/skills"
fi
if want opencode; then
  echo "OpenCode: skills from ~/.agents/skills, the language server in opencode.json"
  render "$repo/harness/opencode/opencode.json.in" | write_new "${XDG_CONFIG_HOME:-$HOME/.config}/opencode/opencode.json"
fi
if want crush; then
  echo "Crush: skills from ~/.agents/skills, the language server and the check hook in crush.json"
  render "$repo/harness/crush/crush.json.in" | write_new "${XDG_CONFIG_HOME:-$HOME/.config}/crush/crush.json"
fi
if want git; then
  echo "git hooks for a Kigumi checkout (run inside it):"
  echo "  git config core.hooksPath '$repo/git-hooks'"
fi
[ "$apply" = 1 ] || echo "(dry run; pass --apply to run the steps above)"
