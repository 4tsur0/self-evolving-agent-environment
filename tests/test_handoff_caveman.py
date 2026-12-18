import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from evals.runner import handoff_matrix as hm
from evals.runner import handoff_summary as hs


class HandoffPipeline(unittest.TestCase):
    def run_stub(self, *extra):
        with tempfile.TemporaryDirectory() as temp:
            with mock.patch.dict(os.environ, {"MATRIX_OUT": temp}):
                hm.main(["--backend", "stub", "--reps", "2", "--cases", "fix-port,retry-trace", *extra])
            rows = [json.loads(x) for x in (Path(temp) / "handoff.jsonl").read_text().splitlines()]
            worker_has_task = (Path(temp) / "runs/fix-port/r1-plain/work/task.md").exists()
        return rows, worker_has_task

    def test_stub_matrix_passes_and_alternates(self):
        rows, worker_has_task = self.run_stub()
        self.assertFalse(worker_has_task)
        self.assertEqual(len(rows), 8)
        self.assertTrue(all(hs.passed(r) for r in rows))
        self.assertEqual([r["arm"] for r in rows[:2]], ["plain", "caveman"])
        self.assertEqual([r["arm"] for r in rows[4:6]], ["caveman", "plain"])
        self.assertTrue(all(r["facts_kept"] == 1.0 for r in rows))
        self.assertIn("8試行", hs.summarize(rows))

    def test_rework_round_is_capped_at_one(self):
        rows, _ = self.run_stub("--stub-rework")
        self.assertTrue(all(r["rework"] for r in rows))
        self.assertEqual([c["role"] for c in rows[0]["calls"]], ["brief", "work", "review", "rework"])

    def test_fresh_scratch_and_click_cases_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / "runs").mkdir()
            with mock.patch.dict(os.environ, {"MATRIX_OUT": temp}), self.assertRaises(SystemExit):
                hm.main(["--backend", "stub"])
        with tempfile.TemporaryDirectory() as temp:
            with mock.patch.dict(os.environ, {"MATRIX_OUT": temp}), self.assertRaises(SystemExit):
                hm.main(["--backend", "stub", "--cases", "docs-forward"])


class Parsing(unittest.TestCase):
    def test_codex_json_usage(self):
        log = "\n".join([json.dumps({"type": "turn.started"}),
                         json.dumps({"type": "turn.completed", "usage": {
                             "input_tokens": 100, "cached_input_tokens": 40, "output_tokens": 7}})])
        self.assertEqual(hm.usage_from_codex(log),
                         {"input": 100, "cached_input": 40, "output": 7, "total": 107})

    def test_codex_plain_fallback(self):
        self.assertEqual(hm.usage_from_codex("x\ntokens used\n12,345\n")["total"], 12345)
        self.assertIsNone(hm.usage_from_codex("nothing")["total"])

    def test_claude_usage(self):
        raw = json.dumps({"result": "ok", "total_cost_usd": 0.01, "usage": {
            "input_tokens": 10, "cache_creation_input_tokens": 5,
            "cache_read_input_tokens": 50, "output_tokens": 3}})
        text, usage = hm.usage_from_claude(raw)
        self.assertEqual((text, usage["input"], usage["cached_input"], usage["total"]), ("ok", 15, 50, 18))

    def test_facts_kept(self):
        kept, missing = hm.facts_kept("fix-port", "Edit port.py: 8080 for None, bool -> ValueError, max 65535")
        self.assertEqual(missing, ["ASCII"])
        self.assertAlmostEqual(kept, 6 / 7, places=3)


class Stats(unittest.TestCase):
    def test_sign_test(self):
        self.assertAlmostEqual(hs.sign_test(10, 0), 2 / 1024)
        self.assertEqual(hs.sign_test(3, 3), 1.0)
        self.assertIsNone(hs.sign_test(0, 0))

    def test_fisher(self):
        self.assertEqual(hs.fisher(15, 0, 15, 0), 1.0)
        self.assertAlmostEqual(hs.fisher(15, 0, 10, 5), 0.0421, places=3)


if __name__ == "__main__":
    unittest.main()
