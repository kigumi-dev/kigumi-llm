import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / "plugins/kigumi/scripts/kigumi_hook.py"
STUB = ROOT / "tests/stub/kigumi"


class HookFormats(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        (self.dir / "app").mkdir()
        self.kg = self.dir / "app" / "main.kg"
        self.kg.write_text("fn main() {\n  let n = 3\n  print n.toString()\n}\n")
        self.env = dict(os.environ, KIGUMI_BIN=str(STUB), XDG_CACHE_HOME=str(self.dir / "cache"))

    def tearDown(self):
        self.tmp.cleanup()

    def run_hook(self, payload, *args):
        p = subprocess.run([str(HOOK), "post-edit", *args], input=json.dumps(payload), capture_output=True, text=True, env=self.env, check=False)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout) if p.stdout.strip() else None

    def test_claude_write(self):
        out = self.run_hook({"cwd": str(self.dir), "tool_name": "Write", "tool_input": {"file_path": str(self.kg), "content": "x"}})
        ctx = out["hookSpecificOutput"]
        self.assertEqual(ctx["hookEventName"], "PostToolUse")
        self.assertIn("E510", ctx["additionalContext"])
        self.assertIn("help:", ctx["additionalContext"])

    def test_codex_apply_patch(self):
        patch = "*** Begin Patch\n*** Add File: app/main.kg\n+fn main() {\n*** End Patch"
        out = self.run_hook({"cwd": str(self.dir), "tool_name": "apply_patch", "tool_input": {"command": patch}})
        self.assertIn("E510", out["hookSpecificOutput"]["additionalContext"])

    def test_shell_heredoc_recent_file(self):
        out = self.run_hook({"cwd": str(self.dir), "tool_name": "Bash", "tool_input": {"command": "cat > app/main.kg <<EOF\n...\nEOF"}})
        self.assertIsNotNone(out)

    def test_shell_running_kigumi_is_ignored(self):
        self.assertIsNone(self.run_hook({"cwd": str(self.dir), "tool_name": "Bash", "tool_input": {"command": "kigumi check app/main.kg"}}))

    def test_other_files_are_ignored(self):
        other = self.dir / "README.md"
        other.write_text("x")
        self.assertIsNone(self.run_hook({"cwd": str(self.dir), "tool_name": "Write", "tool_input": {"file_path": str(other)}}))

    def test_gemini_after_tool(self):
        out = self.run_hook({"cwd": str(self.dir), "hook_event_name": "AfterTool", "timestamp": "2026-12-14T00:00:00Z",
                             "tool_name": "write_file", "tool_input": {"file_path": str(self.kg)}}, "--format", "gemini")
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "AfterTool")

    def test_antigravity_overwrites_result(self):
        out = self.run_hook({"toolCall": {"name": "write_to_file", "args": {"TargetFile": str(self.kg)}}, "result": "wrote file",
                             "hookEventName": "PostToolUse", "workspacePaths": [str(self.dir)]})
        self.assertTrue(out["overwriteResult"].startswith("wrote file\n\n"))
        self.assertIn("E510", out["overwriteResult"])

    def test_copilot_camel_case(self):
        out = self.run_hook({"cwd": str(self.dir), "toolName": "edit", "toolArgs": json.dumps({"path": str(self.kg)})})
        self.assertIn("E510", out["additionalContext"])

    def test_crush_context(self):
        out = self.run_hook({"cwd": str(self.dir), "tool_name": "edit", "tool_input": {"file_path": str(self.kg)}}, "--format", "crush")
        self.assertIn("E510", out["context"])

    def test_disabled(self):
        self.env["KIGUMI_LLM_HOOK"] = "off"
        self.assertIsNone(self.run_hook({"cwd": str(self.dir), "tool_name": "Write", "tool_input": {"file_path": str(self.kg)}}))


if __name__ == "__main__":
    unittest.main()
