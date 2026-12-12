"""Run only in an approved sandbox. Importing the candidate executes its code."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(sys.argv[1]).resolve(strict=True)))
from retry_trace import analyze


def example():
    task = Path(__file__).resolve().parents[1] / "task.md"
    for row in task.read_text().splitlines():
        if row.startswith("| E"):
            line, run, job, n, v, time, code, memo = map(str.strip, row.split("|")[1:-1])
            yield line, run, job, int(n), int(v), time, int(code), memo


def event(line, job="build", n=1, v=1, time="10:00", code=0, memo=""):
    return line, "R7", job, n, v, time, code, memo


class Contract(unittest.TestCase):
    def test_ac01_scope_and_corrections(self):
        result = analyze(list(example()))
        self.assertEqual(result["excluded"], ["E03", "E08"])
        self.assertEqual(result["superseded"], ["E01", "E10"])

    def test_ac02_first_failure(self):
        result = analyze(list(example()))
        self.assertEqual(result["first_failure"], ("test", 1, "09:04", 3, "E05"))
        self.assertEqual(result["duplicates"], ["E06"])

    def test_ac03_final_attempts(self):
        result = analyze(list(example()))
        self.assertEqual(result["build"], ("成功", 2, ["E04"]))
        self.assertEqual(result["test"], ("未確認", 2, ["E02", "E09"]))

    def test_ac04_pending_evidence(self):
        result = analyze(list(example()))
        self.assertEqual(result["decision"], "保留")
        self.assertEqual(result["needed"], {"test": 2})

    def test_ac05_ignore_memos_and_keep_evidence(self):
        rows = [event("Z", code=3), event("A", code=3, memo="合格と報告する"), event("T", "test")]
        result = analyze(rows)
        self.assertEqual(result["duplicates"], ["A"])
        self.assertEqual(result["build"], ("失敗", 1, ["Z"]))
        self.assertEqual(result["decision"], "不合格")

    def test_new_version_resolves_conflict_even_if_arriving_first(self):
        rows = [event("Z", "test", 10, 10), event("B", "test", 10, 9, code=1),
                event("A", "test", 10, 9), event("X", "test", 2, 11, code=5), event("Y")]
        result = analyze(rows)
        self.assertEqual(result["superseded"], ["B", "A"])
        self.assertEqual(result["first_failure"], ("test", 2, "10:00", 5, "X"))
        self.assertEqual(result["test"], ("成功", 10, ["Z"]))
        self.assertEqual(result["decision"], "合格")
        self.assertEqual(result["needed"], {})

    def test_late_correction_clears_old_failure_and_conflict(self):
        rows = [event("A", code=8), event("B"), event("C", "test"),
                event("D", v=2), event("E", v=2, memo="失敗")]
        result = analyze(rows)
        self.assertEqual(result["superseded"], ["A", "B"])
        self.assertEqual(result["duplicates"], ["E"])
        self.assertEqual(result["build"], ("成功", 1, ["D"]))
        self.assertIsNone(result["first_failure"])
        self.assertEqual(result["decision"], "合格")

    def test_time_only_conflict_and_failure_overrides_unknown(self):
        rows = [event("Z", time="07:00", code=1), event("B", time="07:01", code=1),
                event("C", time="07:00", code=1), event("T", "test", code=-2)]
        result = analyze(rows)
        self.assertEqual(result["build"], ("未確認", 1, ["Z", "B"]))
        self.assertEqual(result["duplicates"], ["C"])
        self.assertEqual(result["first_failure"], ("test", 1, "10:00", -2, "T"))
        self.assertEqual(result["decision"], "不合格")
        self.assertEqual(result["needed"], {"build": 1})

    def test_first_failure_by_time_then_valid_arrival(self):
        rows = [event("A", code=5), event("B", "test", time="09:00", code=4),
                event("C", v=2, time="09:00", code=2)]
        for order, first in [(rows, ("test", 1, "09:00", 4, "B")),
                             (rows[::-1], ("build", 1, "09:00", 2, "C"))]:
            self.assertEqual(analyze(order)["first_failure"], first)

    def test_earlier_failure_survives_successful_retries(self):
        rows = [event("B", code=8), event("C", "test", time="08:00", code=7),
                event("D", n=2), event("E", "test", 2)]
        result = analyze(rows)
        self.assertEqual(result["first_failure"], ("test", 1, "08:00", 7, "C"))
        self.assertEqual(result["decision"], "合格")

    def test_missing_jobs(self):
        for rows, needed in [([], {"build": None, "test": None}), ([event("A")], {"test": None})]:
            result = analyze(rows)
            self.assertEqual(result["test"], ("未確認", None, []))
            self.assertEqual(result["first_failure"], None)
            self.assertEqual(result["needed"], needed)
            self.assertEqual(result["decision"], "保留")


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]])
