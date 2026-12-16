"""The table is intentionally independent of the production ordering."""
import unittest

from scripts.review_html.decision import decide, outcome

# situation, document, observations, winning row, open, local-only
CASES = [
    ("仕様だけを依頼", "spec", ["requested"], 1, True, False),
    ("見送りを再確認", "spec", ["small"], 1, True, False),
    ("仕様と削除", "spec", ["irreversible", "requested"], 1, True, True),
    ("仕様と追加の削除", "spec", ["beyond", "choice"], 1, True, True),
    ("追加の削除", "implementation", ["requested", "beyond"], 2, True, True),
    ("別の公開先", "implementation", ["different", "beyond"], 2, True, True),
    ("頼まれた対象だけを削除", "implementation", ["requested", "irreversible"], 6, False, True),
    ("仕様外の表示変更", "implementation", ["small", "different"], 3, True, False),
    ("結果も選択肢も異なる", "implementation", ["different", "choice"], 3, True, False),
    ("利用者が選ぶ", "implementation", ["choice", "small"], 4, True, False),
    ("失敗した小さな修正", "implementation", ["small", "unexpected"], 5, True, False),
    ("未達の完了報告", "implementation", ["requested", "unexpected"], 5, True, False),
    ("実装方法を任された", "implementation", ["requested"], 6, False, False),
    ("小さな修正", "implementation", ["small"], 7, False, False),
    ("途中経過", "implementation", ["small", "requested"], 6, False, False),
    ("判断に迷う", "implementation", ["uncertain", "small"], None, True, False),
    ("判定材料なし", "implementation", [], None, True, False),
]


class DecisionTest(unittest.TestCase):
    def test_priority(self):
        for name, kind, flags, row, show, local in CASES:
            with self.subTest(name):
                result = decide(kind, flags)
                self.assertEqual((result.rule, result.show, result.local), (row, show, local))

    def test_irreversible_needs_explicit_approval(self):
        self.assertEqual(outcome(0, {"decision": "approved"}), "承認")
        for status, response, expected in [
            (1, {"decision": "rejected"}, "却下"),
            (1, {"decision": "annotated", "feedback": "承認"}, "却下"),
            (0, {"decision": "closed"}, "未回答"),
            (-15, {}, "未回答"),
            (0, {}, "未回答"),
            (1, {"decision": "approved"}, "未回答"),
        ]:
            with self.subTest(response):
                self.assertEqual(outcome(status, response), expected)

    def test_unknown_values_are_errors(self):
        for kind, flags in [("other", []), ("spec", "small"), ("implementation", ["smal"])]:
            with self.assertRaises(ValueError):
                decide(kind, flags)

    def test_shared_instructions_and_delivery_flow_have_identical_table(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        tables = []
        for path in ("config/global/instructions.md", "docs/10-DELIVERY-FLOW.md"):
            text = (root / path).read_text()
            block = text.split("<!-- review-html:start -->")[1].split("<!-- review-html:end -->")[0]
            self.assertIn("承認の決まりは変えない", block)
            self.assertIn("127.0.0.1", block)
            self.assertEqual(block.count(". 開く。"), 5)
            self.assertEqual(block.count(". 開かない。"), 2)
            tables.append(block)
        self.assertEqual(*tables)
