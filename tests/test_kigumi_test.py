import importlib.machinery
import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
loader = importlib.machinery.SourceFileLoader("kigumi_test", str(ROOT / "plugins/kigumi/bin/kigumi-test"))
spec = importlib.util.spec_from_loader("kigumi_test", loader)
kt = importlib.util.module_from_spec(spec)
loader.exec_module(kt)

RC = '''package driver

var pinnedRCCalls = map[string]int{
	"fixtures":  2,
	"rt_retain": 10,
}

var addedAfterBaseline = map[string]bool{
	"old_one.txtar": true,
	"gone.txtar":    true,
}
'''


class Patterns(unittest.TestCase):
    def test_single_level(self):
        self.assertEqual(kt.level_pattern("TestSemCorpus", "{}.txtar", ["b", "a.x"]), r"^TestSemCorpus$/^(a\.x\.txtar|b\.txtar)$")

    def test_nested_levels(self):
        self.assertEqual(kt.level_pattern("TestCorpusOwnershipBeforeVerifier", "run/{}", ["f"]), "^TestCorpusOwnershipBeforeVerifier$/^run$/^(f)$")

    def test_fixture_ids(self):
        self.assertEqual(kt.fixture_of("testdata/run/types/foo.txtar"), ("run", "foo"))
        self.assertEqual(kt.fixture_of("testdata/oom/alloc/bar.kg"), ("oom", "bar"))
        self.assertIsNone(kt.fixture_of("testdata/golden/hir/scalar.hir"))

    def test_txtar_sections(self):
        s = kt.txtar_sections("-- a.kg --\nx\n-- expect --\ny\n")
        self.assertEqual(s["a.kg"], "x")
        self.assertEqual(s["expect"], "y")


class RCRewrite(unittest.TestCase):
    def test_pins_and_baseline_list(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / kt.RC_FILE
            path.parent.mkdir(parents=True)
            path.write_text(RC)
            changes = [kt.Change("A", "testdata/run/x/new_one.txtar"), kt.Change("D", "testdata/run/x/gone.txtar"),
                       kt.Change("R", "testdata/run/x/renamed.txtar", "testdata/run/x/old_one.txtar")]
            old, added, removed, renamed = kt.rc_update(d, changes, {"fixtures": 3, "rt_retain": 9}, "HEAD")
            text = path.read_text()
            self.assertEqual(old, {"fixtures": 2, "rt_retain": 10})
            self.assertIn('"new_one.txtar"', text)
            self.assertIn('"renamed.txtar"', text)
            self.assertNotIn('"gone.txtar"', text)
            self.assertNotIn('"old_one.txtar"', text)
            self.assertRegex(text, r'"fixtures":\s+3,')
            self.assertRegex(text, r'"rt_retain":\s+9,')


class Annotate(unittest.TestCase):
    def test_adds_marker_on_reported_line(self):
        with tempfile.TemporaryDirectory() as d:
            fx = Path(d) / "testdata/sem/types/probe.txtar"
            fx.parent.mkdir(parents=True)
            fx.write_text("-- app/a.kg --\nfn f() -> Int {\n    \"x\"\n}\n-- expect --\n")
            out = "--- FAIL: TestSemCorpus/probe.txtar (0.1s)\n    annot_test.go:111: app/a.kg:2: unexpected error: expected `Int`, found `String`\n"
            self.assertEqual(kt.annotate(d, ["testdata/sem/types/probe.txtar"], out), 1)
            self.assertIn('"x" //~ ERROR expected `Int`, found `String`', fx.read_text())


if __name__ == "__main__":
    unittest.main()
