from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from evals.runner import limit, workspace

CASES = Path(__file__).resolve().parents[1] / "evals/cases"


class GenericCases(unittest.TestCase):
    def test_oracles(self):
        cases = sorted(p.parent for p in CASES.glob("*/case.json")
                       if p.parent.name not in {"coding-regression", "retry-trace"})
        self.assertGreaterEqual(len(cases), 10)
        for case in cases:
            for folder, expected in (("starter", 1), ("oracle/reference", 0)):
                with self.subTest(case=case.name, folder=folder):
                    run = subprocess.run([sys.executable, "-IB", str(case / "oracle/check.py"),
                                          str(case / folder)], capture_output=True, text=True)
                    self.assertEqual(run.returncode, expected, run.stderr)

    def test_scope(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            case = CASES / "shell-severity"
            workspace.prepare(case, out, out)
            work = out / "work"
            (work / "answer.json").write_text("{}")
            self.assertEqual(workspace.changes(case, out), [])
            (work / "logs/a.log").unlink()
            (work / ".extra").touch()
            self.assertEqual(workspace.changes(case, out), [".extra", "logs/a.log"])

    def test_timeout(self):
        with tempfile.TemporaryDirectory() as temp:
            marker = Path(temp) / "timeout"
            self.assertEqual(limit.run([sys.executable, "-c", "import time; time.sleep(3)"],
                                       marker, 0.05), 124)
            self.assertTrue(marker.exists())

    def test_ranking(self):
        from evals.runner.generic_summary import winner
        self.assertEqual(winner({}), "—")
        self.assertEqual(winner({"astra-low": (100, 1), "sol62-low": (110, 2)}), "sol62-low")
        self.assertEqual(winner({"astra-low": (100, 9), "sol62-low": (111, 2)}), "astra-low")
        self.assertEqual(winner({"sol62-low": (100, 9), "terra61": (105, 2)}), "terra61")

    def test_scope_and_timeout_gate(self):
        from evals.runner.generic_matrix import passed
        row = dict(rc="0", timeout="0", oracle="PASS", extra="", reconnects="1")
        self.assertTrue(passed(row))
        for key, value in (("rc", "1"), ("timeout", "1"), ("oracle", "FAIL"), ("extra", "x")):
            self.assertFalse(passed({**row, key: value}))

    def test_reconnect_counts_for_tokens_but_not_time(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from evals.runner.generic_summary import summarize
        lines = [
            f"astra-low-{i}\tgpt-6.3-astra\tlow\tminimal\trc=0\tsecs={secs}\ttokens={tokens}"
            f"\toracle=PASS\textra=\tcase=docs-forward\treconnects={rec}\ttimeout=0"
            for i, (secs, tokens, rec) in enumerate([(10, 100, 0), (99, 300, 1), (20, 200, 0)], 1)
        ]
        output = StringIO()
        with redirect_stdout(output):
            summarize(lines)
        self.assertIn("3/3 · 200.0 · 15", output.getvalue())
        with self.assertRaises(ValueError):
            summarize(lines + [lines[-1]])
