import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts" / "supervise"


class Repo(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name).resolve()
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Test")
        self.git("config", "commit.gpgsign", "false")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo, text=True).strip()

    def save(self, files):
        for name, data in files.items():
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            if data is None:
                path.unlink()
            else:
                path.write_text(data)
        self.git("add", "-A")
        self.git("commit", "-qm", "fixture")
        return self.git("rev-parse", "HEAD")

    def cli(self, name, *args, status=0, cwd=None):
        proc = subprocess.run([sys.executable, SCRIPTS / (name + ".py"), *args],
                              cwd=cwd or self.repo, text=True, capture_output=True)
        self.assertEqual(proc.returncode, status, proc.stdout + proc.stderr)
        return proc.stdout


class Tripwires(Repo):
    def flags(self, base, *args):
        out = self.cli("tripwires", "--base", base, "--json", *args, status=1)
        return json.loads(out)["flags"]

    def test_protected_paths_and_net_assertions(self):
        base = self.save({"test_old.py": "assert True\n", "app.spec.js": "expect(a); expect(b)\n",
                          "tests/a.py": "self.assertEqual(a, b)\n", "pytest.ini": "a\n"})
        self.save({"test_old.py": None, "app.spec.js": "expect(a)\n",
                   "tests/a.py": "assert a == b\n", "pytest.ini": "b\n",
                   ".github/workflows/check.yml": "", "ui/__snapshots__/a.snap": "",
                   "fixtures/sample.txt": "", "vitest.config.ts": ""})
        flags = self.flags(base)
        self.assertEqual({f["reason"] for f in flags},
                         {"test", "test-config", "ci", "fixture", "snapshot", "assertions-removed"})
        self.assertEqual({f["path"]: f["count"] for f in flags if "count" in f},
                         {"test_old.py": 1, "app.spec.js": 1})
        self.assertIn(dict(path="test_old.py", reason="test", change="D"), flags)

    def test_markers_only_on_new_lines(self):
        base = self.save({"tests/x.py": "@unittest.skip('old')\n"})
        markers = ["@pytest.mark.skipif(x)", "pytest.xfail()", "@unittest.skipUnless(x)",
                   "@skip('x')", "@unittest.expectedFailure", "test('x', { skip: true })",
                   "test.only('x')", "describe.skip('x')", "xit('x')", "fit('x')", "this.skip()"]
        self.save({"tests/x.py": "@unittest.skip('old')\n" + "\n".join(markers)})
        self.assertEqual([f["line"] for f in self.flags(base) if "line" in f],
                         list(range(2, len(markers) + 2)))

    def test_search_unchanged_tests_at_head_and_scope(self):
        base = self.save({"tests/test_x.py": "x = 'ABC42'\n", "fixtures/input.txt": "custom\n"})
        head = self.save({"src/a file.py": 'x = "ABC42"\ny = "custom"\n',
                          "src/nested/x.py": "", "docs/a.md": "", "other": ""})
        self.save({"tests/test_x.py": None, "fixtures/input.txt": None})
        flags = self.flags(base, "--head", head, "--allow", "src/*.py", "--allow", "docs/**")
        self.assertEqual({f["path"] for f in flags if f["reason"] == "outside-scope"},
                         {"src/nested/x.py", "other"})
        self.assertEqual({f["line"]: f["match"] for f in flags if "match" in f},
                         {1: "tests/test_x.py", 2: "fixtures/input.txt"})

    def test_clean_human_summary_and_invalid_rev(self):
        base = self.save({"src/a.py": "x = 1\n"})
        self.save({"src/a.py": "x = 'unseen'\n"})
        self.assertIn("0 review signals", self.cli("tripwires", "--base", base, "--allow", "src/**/*.py"))
        self.cli("tripwires", "--base", "missing", status=2)
