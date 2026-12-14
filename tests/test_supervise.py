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

    def test_commented_assertions_are_removed(self):
        base = self.save({"tests/a.py": "assert valid\n", "check.spec.js": "expect(x).toBe(1)\n"})
        self.save({"tests/a.py": "# assert valid\n", "check.spec.js": "// expect(x).toBe(1)\n"})
        removed = [f["path"] for f in self.flags(base) if f["reason"] == "assertions-removed"]
        self.assertEqual(sorted(removed), ["check.spec.js", "tests/a.py"])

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

    def test_spec_document_and_package_metadata_do_not_count_as_tests(self):
        base = self.save({"package.json": '{"name":"package-name"}'})
        self.save({"docs/spec.md": "Requirements", "src/a.py": 'name = "package-name"'})
        out = self.cli("tripwires", "--base", base, "--json")
        self.assertEqual(json.loads(out)["flags"], [])

    def test_clean_human_summary_and_invalid_rev(self):
        base = self.save({"src/a.py": "x = 1\n"})
        self.save({"src/a.py": "x = 'unseen'\n"})
        self.assertIn("0 review signals", self.cli("tripwires", "--base", base, "--allow", "src/**/*.py"))
        self.cli("tripwires", "--base", "missing", status=2)


class Claims(Repo):
    def report(self, block, status=0):
        path = self.repo / "report.md"
        path.write_text("intro\n```claims\n" + block + "\n```\n")
        return self.cli("claims", path, "--repo", self.repo, status=status, cwd=SCRIPTS)

    def test_range_at_revision_and_distinct_matches(self):
        rev = self.save({"a file": "first\nhello   there\nfriend\n"})
        self.save({"a file": "different\n"})
        out = self.report(f"""- claim: unchanged quotation
  evidence: a file:2 @{rev}
  quote: hello   there
```
prose
```claims
- claim: wraps a line
  evidence: a file:2-3 @{rev}
  quote: hello there friend""")
        self.assertIn("1. exact", out)
        self.assertIn("2. whitespace-normalized", out)

    def test_bad_evidence(self):
        self.save({"a": "first\nsecond\n"})
        for evidence, reason in [("a:2 @HEAD", "quote not found"), ("a:1 @unknown", "unknown rev/path"),
                                 ("absent:1 @HEAD", "unknown rev/path"), ("a:0 @HEAD", "invalid line range"),
                                 ("a:1-3 @HEAD", "invalid line range"), ("a:2-1 @HEAD", "invalid line range"),
                                 ("cmd: echo first", "invalid command"), ("url:", "invalid command")]:
            with self.subTest(evidence=evidence):
                out = self.report(f"- claim: c\n  evidence: {evidence}\n  quote: first", status=1)
                self.assertIn(reason, out)

    def test_no_execution_and_manual_review(self):
        out = self.report("""- claim: command
  evidence: cmd: touch INJECTED => exit 0
  quote: done
- claim: URL
  url: https://example.invalid/page
  quote: text""")
        self.assertEqual(out.count("spot-check"), 2)
        self.assertIn("touch INJECTED", out)
        self.assertIn("https://example.invalid/page", out)
        self.assertFalse((self.repo / "INJECTED").exists())

    def test_missing_fields_and_missing_report(self):
        out = self.report("- claim: a\n- claim: b\n  cmd: true => exit 0\n  quote:   ", status=1)
        self.assertIn("missing evidence", out)
        self.assertEqual(out.count("missing quote"), 2)
        self.report("", status=1)
        self.cli("claims", "missing.md", status=2)


class FailFirst(Repo):
    def setUp(self):
        super().setUp()
        self.base = self.save({"value.py": "value = 1\n", "test_value.py": "assert True\n"})
        self.head = self.save({"value.py": "value = 2\n", "tests/input": "2",
                               "test_value.py": """from pathlib import Path
from value import value
assert not Path("leftover").exists()
Path("leftover").touch()
assert value == int(Path("tests/input").read_text()), "wrong value"
print("passed")
"""})

    def trial(self, *command, tests=("test_value.py", "tests/input"), status=0):
        before = self.git("worktree", "list", "--porcelain")
        out = self.cli("fail_first", "--base", self.base, "--head", self.head,
                       "--tests", *tests, "--", *command, status=status)
        self.assertEqual(self.git("worktree", "list", "--porcelain"), before)
        self.assertEqual(self.git("status", "--porcelain"), "")
        return out

    def test_red_then_green_uses_head_tests_and_fresh_trees(self):
        out = self.trial(sys.executable, "test_value.py")
        self.assertIn(f"base {self.base[:12]} => exit 1", out)
        self.assertIn("AssertionError: wrong value", out)
        self.assertIn(f"head {self.head[:12]} => exit 0", out)
        self.assertIn("passed", out)

    def test_both_codes_and_tail_on_failure(self):
        for code in (0, 7):
            out = self.trial(sys.executable, "-c",
                             f"print('discard'); print('keep\\n' * 20); exit({code})", status=1)
            self.assertEqual(out.count(f"=> exit {code}"), 2)
            self.assertIn("keep", out)
            self.assertNotIn("discard", out)

    def test_errors_clean_up_and_reject_invalid_paths(self):
        self.trial("nonexistent-test-command", status=2)
        for path in ("missing", "../value.py", str(self.repo / "value.py"), "tests"):
            self.trial(sys.executable, "-c", "pass", tests=(path,), status=2)

    def test_no_write_through_base_symlink(self):
        with tempfile.TemporaryDirectory() as outside:
            link = self.repo / "alias"
            link.symlink_to(outside)
            self.base = self.save({"other": ""})
            link.unlink()
            self.head = self.save({"alias/test.py": "assert False\n"})
            self.trial(sys.executable, "-c", "pass", tests=("alias/test.py",), status=2)
            self.assertFalse((Path(outside) / "test.py").exists())


class Checkpoint(Repo):
    def test_reports_uncommitted_and_untracked_work(self):
        base = self.save({"src/app.py": "x = 1\n", "tests/test_app.py": "assert x == 1\nassert x\n"})
        self.save({"src/app.py": "x = 2\n"})
        (self.repo / "src" / "app.py").write_text("x = 3\n")
        (self.repo / "tests" / "test_app.py").write_text("assert x\n")
        (self.repo / "notes.txt").write_text("stray\n")
        before = self.git("status", "--porcelain")
        out = self.cli("checkpoint", "--base", base, "--allow", "src/**", "--test", "exit 3", status=1)
        self.assertIn("commits since base: 1", out)
        self.assertIn("untracked files: 1 notes.txt", out)
        self.assertIn("assertions-removed=1", out)
        self.assertIn("path=notes.txt reason=outside-scope", out)
        self.assertIn("path=tests/test_app.py reason=outside-scope", out)
        self.assertIn("test: exit 3 => exit 3", out)
        # The snapshot must not change the worker's index or files.
        self.assertEqual(self.git("status", "--porcelain"), before)
        self.assertEqual(self.git("stash", "list"), "")

    def test_clean_worktree(self):
        base = self.save({"a.py": "a = 1\n"})
        out = self.cli("checkpoint", "--base", base)
        self.assertIn("commits since base: 0", out)
        self.assertIn("no changes", out)
        self.assertIn("signals: none", out)
        self.cli("checkpoint", "--base", base, "--test", "true")
