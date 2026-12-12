from pathlib import Path
import subprocess
import sys
import unittest


CASES = Path(__file__).resolve().parents[1] / "evals" / "cases"


class EvalCases(unittest.TestCase):
    def test_oracle_discriminates(self):
        for name in ("coding-regression", "retry-trace"):
            case = CASES / name
            for folder, expected in (("starter", 1), ("oracle/reference", 0)):
                with self.subTest(case=name, folder=folder):
                    run = subprocess.run(
                        [sys.executable, "-IB", str(case / "oracle/check.py"), str(case / folder)],
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                    )
                    self.assertEqual(run.returncode, expected, run.stdout)
                    self.assertRegex(run.stdout, r"Ran [1-9]\d* tests")
                    if expected:
                        self.assertRegex(run.stdout, r"FAILED \(failures=[1-9]\d*(, errors=\d+)?\)")
                    else:
                        self.assertTrue(run.stdout.rstrip().endswith("OK"), run.stdout)
