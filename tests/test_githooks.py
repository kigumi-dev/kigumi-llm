import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOKS = ROOT / ".githooks"
sys.path.insert(0, str(HOOKS))
import agent

PERSON = {"KIGUMI_LLM_HUMAN": "1"}
CLAUDE = {"CLAUDECODE": "1"}


class Detect(unittest.TestCase):
    def test_env_markers(self):
        self.assertEqual(agent.detect({"CLAUDECODE": "1"}, []), "claude")
        self.assertEqual(agent.detect({"CODEX_THREAD_ID": "x"}, []), "codex")
        self.assertEqual(agent.detect({"AI_AGENT": "claude-code_2-1-303_agent"}, []), "claude-code")

    def test_ancestry(self):
        self.assertEqual(agent.detect({}, ["/bin/bash -c x", "omp"]), "omp")
        self.assertEqual(agent.detect({}, ["zsh", ".claude-wrapped"]), "claude")
        self.assertEqual(agent.detect({}, ["sh", "node /usr/local/bin/pi --continue"]), "pi")
        self.assertEqual(agent.detect({}, ["/nix/store/x-codex/bin/codex exec"]), "codex")

    def test_person(self):
        self.assertIsNone(agent.detect({}, ["/usr/bin/fish", "tmux new-session", "sshd: user"]))
        self.assertIsNone(agent.detect({"KIGUMI_LLM_HUMAN": "1", "CLAUDECODE": "1"}, ["claude"]))


class Hooks(unittest.TestCase):
    def run_hook(self, name, env, message=None, *flags):
        base = {k: v for k, v in os.environ.items()
                if k not in agent.ENV_MARKERS and k not in ("AI_AGENT", "KIGUMI_LLM_HUMAN")}
        args = [sys.executable, "-I", str(HOOKS / name), *flags]
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
            f.write(message or "")
        try:
            return subprocess.run([*args, f.name], env={**base, **env}, capture_output=True, text=True, check=False)
        finally:
            os.unlink(f.name)

    def assert_commit(self, message, env, ok, needle=None):
        r = self.run_hook("commit-msg", env, message)
        self.assertEqual(r.returncode == 0, ok, r.stderr)
        if needle:
            self.assertIn(needle, r.stderr)

    def test_person_subject_only(self):
        self.assert_commit("docs: reword the README\n", PERSON, True)

    def test_agent_needs_assisted_by(self):
        self.assert_commit("docs: reword the README\n", CLAUDE, False, "Assisted-by")
        self.assert_commit("docs: reword the README\n\nAssisted-by: Claude:claude-opus-5-5\n", CLAUDE, True)

    def test_forbidden_trailers(self):
        self.assert_commit("fix: x\n\nCo-Authored-By: Claude <noreply@anthropic.com>\n", PERSON, False, "Co-Authored-By")
        self.assert_commit("fix: x\n\nAssisted-by: Claude:claude-opus-5-5\nClaude-Session: https://claude.ai/code/session_01\n",
                           CLAUDE, False, "Claude-Session")
        self.assert_commit("fix: x\n\nAssisted-by: Claude <noreply@anthropic.com>\n", PERSON, False, "no email")

    def test_subject_and_body_rules(self):
        self.assert_commit("fix(hook): x\n", PERSON, False, "no scope")
        self.assert_commit("Fix the hook\n", PERSON, False, "type: lowercase")
        self.assert_commit("fix: Hook\n", PERSON, False, "type: lowercase")
        self.assert_commit("fix: x\n\nThis explains why.\n", PERSON, False, "no prose body")
        self.assert_commit("fix: x\nAssisted-by: Claude:claude-opus-5-5\n", CLAUDE, False, "blank line")
        self.assert_commit('Revert "fix: x"\n\nAssisted-by: Codex:gpt-6.1-sol\n', CLAUDE, True)

    def test_history_skips_the_agent_rule_only(self):
        self.assertEqual(self.run_hook("commit-msg", CLAUDE, "docs: x\n", "--history").returncode, 0)
        r = self.run_hook("commit-msg", CLAUDE, "docs: x\n\nCo-Authored-By: A <a@b.c>\n", "--history")
        self.assertIn("Co-Authored-By", r.stderr)

    def test_pre_push(self):
        self.assertEqual(self.run_hook("pre-push", CLAUDE).returncode, 1)
        self.assertEqual(self.run_hook("pre-push", PERSON).returncode, 0)


if __name__ == "__main__":
    unittest.main()
