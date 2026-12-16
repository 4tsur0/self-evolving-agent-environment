"""Exercise the public, installed CLI from a separate Git directory, without a TTY."""

from datetime import date
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import unittest

from scripts.review_html.validate import validate_html


ROOT = Path(__file__).resolve().parents[1]
ENTRY = ROOT / "scripts/review_html"
A = "<h2>結論</h2>\n<p>朝に届けます。</p>\n"
B = "<h2>結論</h2>\n<p>夜に届けます。</p>\n"
SPEC = dict(kind="spec", title="配送時間", conclusion="配送時間を決めてください。")
IMPL = dict(kind="implementation", signals=["choice"], conclusion="公開日を選んでください。")
# Expected hunks specified separately, without the implementation's diff functions.
A_B = "--- 前の仕様\n+++ 今回の仕様\n@@ -1,2 +1,2 @@\n <h2>結論</h2>\n-<p>朝に届けます。</p>\n+<p>夜に届けます。</p>\n"
B_A = "--- 前の仕様\n+++ 今回の仕様\n@@ -1,2 +1,2 @@\n <h2>結論</h2>\n-<p>夜に届けます。</p>\n+<p>朝に届けます。</p>\n"

FAKE_VIEWER = r"""
from pathlib import Path
import os,json,sys
args = sys.argv[1:]
log = Path(os.environ["LOG"])
docs = {s: Path(s).read_text() for s in args if s.endswith(".html")}
with log.open("a") as f:
    f.write(json.dumps(dict(args=args, docs=docs, remote=os.environ["PLANNOTATOR_REMOTE"],
                            names=sorted(str(p) for p in Path(".").iterdir()),
                            share=os.environ["PLANNOTATOR_SHARE"])) + "\n")
decision = os.environ["REPLY"]
if decision == "startup":
    sys.exit(2)
if decision == "none":
    sys.exit(1)
if decision == "ambiguous":
    print('{"decision":"rejected","decision":"approved"}')
    sys.exit(0)
if decision == "garbled":
    print('approved')
    sys.exit(0)
print(json.dumps(dict(decision=decision, feedback="test@example.invalid")))
sys.exit(int(decision != "approved"))
"""

FAKE_AGY = r"""
from pathlib import Path
import sys,json,re
msg = sys.stdin.read()
assert not sys.stdin.isatty()
if sys.argv[1:] == ['models']:
    print('gemini-4-hydrogen-medium\tGemini 4 Hydrogen (Medium)')
    sys.exit()
assert sys.argv[1:] == ['--sandbox','--disable-slash-commands','--model','gemini-4-hydrogen-medium','--print']
if Path("local").exists():
    print(json.dumps(dict(local=Path('local').read_text(), rules=[], history=[],
                          **{'local-link':Path('local-link').read_text(),'project-link':'拒否',
                             '../../project/marker':'拒否'})))
elif msg.startswith("次の新しい"):
    print(msg[-32:])
else:
    assert not list(Path.cwd().iterdir())
    with (Path.home()/'outgoing').open('a') as f:
        f.write(json.dumps(msg,ensure_ascii=False) + '\n')
    if "要約" in msg:
        print(json.dumps(dict(summary="配送時間を保つ。",terms=["配送時間" if "維持" in msg else "配送術"])))
    else:
        lines = json.loads(msg.split('\n')[1])
        lines[0] = lines[0].replace("変えません","変えます")
        print(json.dumps(lines))
"""


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


class Reports(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.project = self.tmp / "project"
        self.project.mkdir()
        self.task = self.project / "specs/order"
        self.task.mkdir(parents=True)
        self.spec = self.task / "spec.html"
        self.reports = self.task / "reports"
        self.ignore = self.project / ".gitignore"
        self.ignore.write_text((ROOT / ".gitignore").read_text())
        self.log = self.tmp / "calls"
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        self.env = {**os.environ, "PATH": str(self.bin) + os.pathsep + os.environ["PATH"],
                    "HOME": str(self.tmp), "LOG": str(self.log), "PLANNOTATOR_REMOTE": "1",
                    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        for name, text in [("plannotator", FAKE_VIEWER), ("agy", FAKE_AGY)]:
            path = self.bin / name
            path.write_text("#!" + sys.executable + "\n" + text)
            path.chmod(0o700)
        self.git("init", "-q", "-b", "main")
        self.first = self.commit()

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "user.name=Test", "-c",
                                        "user.email=fiction@example.invalid", *args],
                                       cwd=self.project, env=self.env).decode()

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-qm", "fixture")
        return self.git("rev-parse", "HEAD").strip()

    def invoke(self, *args, reply="approved", rc=0):
        proc = subprocess.run([sys.executable, "-I", str(ENTRY), *args], cwd=self.project,
                              env={**self.env, "REPLY": reply}, input="", text=True, capture_output=True)
        self.assertEqual(proc.returncode, rc, proc.stderr + proc.stdout)
        return proc

    def show(self, data, reply="approved", rc=0, answer=None):
        request = self.tmp / "request.json"
        request.write_text(json.dumps(data))
        args = ["show", "order", "--input", request]
        if answer:
            response = self.tmp / "answer.json"
            response.write_text(json.dumps(answer))
            args.extend(["--answer", response])
        proc = self.invoke(*args, reply=reply, rc=rc)
        if rc == 2:
            self.assertNotIn("Traceback", proc.stderr)
            return
        return json.loads(proc.stdout)

    def record(self, n):
        return json.loads((self.reports / f"{n}.md").read_text().split("\n\n", 1)[1])

    def view(self):
        return json.loads(self.log.read_text().splitlines()[-1])

    def assert_report(self, n, start, end, changes, patch):
        from html import unescape
        record = self.record(n)
        html = (self.reports / f"{n}.html").read_text()
        self.assertEqual((record["before"], record["after"], record["changes"]), (start, end, changes))
        self.assertIn(record["conclusion"], html)
        self.assertTrue(all(c in html for c in changes))
        self.assertEqual(record["report_sha256"], sha(html))
        self.assertLess(html.index("<h2>結論"), html.index("<h2>前回"))
        lead, delta = html.split("<h2>差分の全体</h2>")
        self.assertIn("前回の報告からの変更点", lead)
        if patch:
            self.assertEqual(unescape(re.findall("<pre><code>(.*?)</code></pre>", delta, re.S)[-1]), patch)
        else:
            self.assertIn("変更なし", delta)

    def test_approved_rejected_reverted_unanswered_and_same(self):
        self.spec.write_text(A)
        self.show(SPEC)
        self.assert_report(1, None, sha(A), ["初回"], A)
        self.assertEqual(self.record(1)["status"], "承認")
        self.spec.write_text(B)
        self.show(dict(SPEC, changes=["朝から夜に変更"]), "rejected", 1)
        self.assert_report(2, sha(A), sha(B), ["朝から夜に変更"], A_B)
        self.assertEqual(self.record(2)["status"], "却下")
        self.invoke("verify", "order", "cold-read", sha(B), rc=2)
        self.spec.write_text(A)
        self.show(dict(SPEC, changes=["夜から朝に戻した"]), "none", 1)
        self.assert_report(3, sha(B), sha(A), ["夜から朝に戻した"], B_A)
        self.assertIn("最後に承認した版からの変更点</h3><p>変更なし", self.view()["docs"]["report.html"])
        self.assertEqual(self.record(3)["status"], "未回答")
        self.show(dict(SPEC, changes=["誤った説明"]))
        self.assert_report(4, sha(A), sha(A), ["変更なし"], "")
        self.assertEqual(self.record(4)["approved_baseline"], None)
        self.spec.write_text(B)
        self.show(dict(SPEC, changes=["再び夜に変更"]), "closed", 1)
        self.show(SPEC)
        self.assert_report(6, sha(B), sha(B), ["変更なし"], "")
        self.assertEqual(self.record(6)["approved_baseline"], sha(A))
        self.assertIn("最後に承認した版からの変更点", self.view()["docs"]["report.html"])
        self.assertIn("-&lt;p&gt;朝に届けます。", self.view()["docs"]["report.html"])
        self.git("add", ".")
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "specs/order/spec.html\n")
        for path in [self.reports, *self.reports.rglob("*")]:
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o700 if path.is_dir() else 0o600)
        for i, expected in enumerate((A, B, A, A, B, B), 1):
            self.assertEqual((self.reports / f"snapshots/{i}.html").read_text(), expected)

    def test_handoffs_and_first_implementation_from_agreed_spec(self):
        self.spec.write_text(A)
        receipt = self.show(SPEC)
        self.assertEqual(receipt["revision"], sha(A))
        for step in ("cold-read", "implementation"):
            self.invoke("verify", "order", step, sha(A))
            self.invoke("verify", "order", step, sha(B), rc=2)
            self.spec.write_text(B)
            self.invoke("verify", "order", step, sha(A), rc=2)
            self.spec.write_text(A)
        base = self.commit()
        (self.project / "date.txt").write_text("朝\n")
        head = self.commit()
        self.show(dict(IMPL, base=self.first, changes=["配送日を登録"]), rc=2)
        self.show(dict(IMPL, base=base, changes=["配送日を登録"]))
        patch = self.git("diff", base, head, "--")
        self.assert_report(2, base, head, ["配送日を登録"], patch)
        self.assertIn("A  date.txt", self.view()["docs"]["report.html"])
        (self.reports / "snapshots/1.html").write_text(B)
        self.invoke("verify", "order", "implementation", sha(A), rc=2)

    def test_new_approval_cannot_reuse_a_different_cold_read(self):
        self.spec.write_text(A)
        self.show(SPEC)
        self.invoke("verify", "order", "cold-read", sha(A))
        self.spec.write_text(B)
        self.show(dict(SPEC, changes=["夜に変更"]))
        self.invoke("verify", "order", "implementation", sha(B), rc=2)
        self.invoke("verify", "order", "implementation", sha(A), rc=2)
        self.invoke("verify", "order", "cold-read", sha(B))
        self.show(SPEC)  # Same bytes, new decision on the disposition.
        self.invoke("verify", "order", "implementation", sha(B))
        self.assertEqual(self.git("ls-files", "specs/order/reports/"), "")

    def test_supervisor_can_present_exact_worker_commit_from_approval_checkout(self):
        self.spec.write_text(A)
        self.show(SPEC)
        self.invoke("verify", "order", "cold-read", sha(A))
        self.invoke("verify", "order", "implementation", sha(A))
        base = self.commit()
        (self.project / "worker").write_text("変更した行\n")
        worker = self.commit()
        (self.project / "later").write_text("報告後の別の変更\n")
        self.commit()
        self.show(dict(IMPL, base=base, head=worker, changes=["配達を追加"]))
        self.assert_report(2, base, worker, ["配達を追加"], self.git("diff", base, worker))
        self.assertNotIn("報告後の別の変更", self.view()["docs"]["report.html"])

    def test_implementation_without_spec_and_later_commits(self):
        (self.project / "old").write_text("前\n")
        second = self.commit()
        self.show(dict(IMPL, base=self.first, changes=["前の内容を追加"]))
        self.assert_report(1, self.first, second, ["前の内容を追加"], self.git("diff", self.first, second))
        (self.project / "old").unlink()
        (self.project / "new").write_text("後\n")
        third = self.commit()
        self.show(dict(IMPL, changes=["前の内容を削除して次を追加"]), "none", 1)
        self.assert_report(2, second, third, ["前の内容を削除して次を追加"], self.git("diff", second, third))
        for name in ("D  old", "A  new"):
            self.assertIn(name, self.view()["docs"]["report.html"])
        self.show(IMPL)
        self.assert_report(3, third, third, ["変更なし"], "")
        self.assertEqual(self.record(3)["approved_baseline"], second)
        self.assertNotIn("reports/", self.git("ls-files"))

    def test_preflight_before_any_write_or_open(self):
        self.spec.write_text(A)
        self.ignore.unlink()
        self.show(SPEC, rc=2)
        self.assertFalse(self.reports.exists())
        self.ignore.write_text("/specs/*/reports/\n")
        self.reports.mkdir()
        self.reports.chmod(0o755)
        self.show(SPEC, rc=2)
        self.assertFalse(list(self.reports.iterdir()))
        self.reports.chmod(0o700)
        link = self.reports / "snapshots"
        link.symlink_to(self.tmp)
        self.show(SPEC, rc=2)
        link.unlink()
        self.reports.rmdir()
        self.reports.symlink_to(self.tmp)
        self.show(SPEC, rc=2)
        self.reports.unlink()
        self.reports.mkdir(mode=0o700)
        tracked = self.reports / "tracked.txt"
        tracked.touch(mode=0o600)
        self.git("add", "-f", str(tracked))
        self.show(SPEC, rc=2)
        self.assertFalse(self.log.exists())
        self.assertEqual(list(self.reports.iterdir()), [tracked])

    def test_invalid_documents_and_startup_failure(self):
        for text in (A + '<img src="https://example.invalid/">', A + "test@example.invalid", "結論。"):
            self.spec.write_text(text)
            self.show(SPEC, rc=2)
        self.spec.write_text(A)
        self.show(dict(SPEC, conclusion="一。二。三。四。"), rc=2)
        self.assertFalse(self.log.exists())
        self.show(SPEC, "startup", 2)
        self.assertFalse(self.reports.exists())
        self.assertEqual(self.show(SPEC, "garbled", 1)["status"], "未回答")

    def test_ambiguous_response_is_not_approval(self):
        self.spec.write_text(A)
        self.assertEqual(self.show(SPEC, "ambiguous", 1)["status"], "未回答")
        self.invoke("verify", "order", "cold-read", sha(A), rc=2)

    def test_only_inert_sanitized_artifacts_are_shown_and_saved(self):
        self.spec.write_text(A)
        link = '<img src="https://example.invalid/marker" onerror="evil()">'
        (self.task / "agreement.md").write_text(link + "\nAPI_KEY=NEVER_EXPOSE\n")
        self.show(dict(SPEC, title="test@example.invalid", conclusion="確認をお願いします。090-1234-5678"))
        self.assertEqual(self.view()["remote"], "0")
        self.assertEqual(self.view()["names"], ["agreement.html", "report.html", "spec.html"])
        base = self.commit()
        (self.project / "test@example.invalid.txt").write_text(link + "\nAPI_KEY=NEVER_EXPOSE\n")
        self.commit()
        self.show(dict(IMPL, base=base, changes=["連絡先を変更 test@example.invalid"]))
        self.assertEqual(self.view()["remote"], "0")
        self.assertEqual(self.view()["names"], ["report.html"])
        for row in self.log.read_text().splitlines():
            entry = json.loads(row)
            self.assertEqual(entry["share"], "disabled")
            self.assertEqual(entry["args"][0], "annotate")
            self.assertNotIn("review", entry["args"])
            self.assertIn("&lt;img", "".join(entry["docs"].values()))
            for doc in entry["docs"].values():
                validate_html(doc)
                self.assertNotIn("<img", doc)
        stored = "".join(str(p) + p.read_text() for p in self.reports.rglob("*") if p.is_file())
        for forbidden in ("test@example.invalid", "090-1234-5678", "NEVER_EXPOSE"):
            self.assertNotIn(forbidden, stored + self.log.read_text())

    def test_no_ui_for_success_and_local_even_when_spec_wins(self):
        result = self.show(dict(IMPL, signals=["requested", "small"]))
        self.assertFalse(result["shown"])
        self.assertFalse(self.reports.exists())
        self.assertFalse(self.log.exists())
        self.spec.write_text(A)
        result = self.show(dict(SPEC, signals=["irreversible"]), "rejected", 1)
        self.assertEqual(result["rule"], 1)
        self.assertEqual(self.view()["remote"], "0")

    def test_writer_round_trip_without_stdin(self):
        folder = self.tmp / ".config/review-html"
        folder.mkdir(mode=0o700, parents=True)
        policy = folder / "subscription.json"
        policy.write_text(json.dumps(dict(checked_on=str(date.today()), account_confirmed=True,
                                          subscription_only=True, extra_spend=False,
                                          model="gemini-4-hydrogen-medium",
                                          global_rules_reviewed=True, global_rules={})))
        policy.chmod(0o600)
        excerpt = "手元のファイルにだけある文です。"
        (self.project / "test").write_text(excerpt)
        self.commit()
        data = dict(IMPL, base=self.first, changes=["選択肢を追加"], conclusion="配送時間は変えません。",
                    sections=[{"heading":"条件", "paragraphs":["翌日に届く場合です。" * 50]}],
                    quotes=[excerpt], code=["print('no')"])
        answer = None
        for step in ("send", "facts", "send", "intent", "revise", "facts", "send", "intent"):
            result = self.show(data, answer=answer, rc=3)
            self.assertFalse(self.log.exists())
            self.assertFalse(list(self.reports.glob("*.md")))
            question = result["writer"]
            self.assertEqual(question["step"], step)
            q = question["data"]
            value = True
            if step == "facts":
                value = {key: True for key in q["checks"]}
                if q["candidate"][0] == "配送時間は変えます。":
                    value["否定"] = False
            elif step == "intent":
                revised = "維持" in (self.tmp / "outgoing").read_text()
                self.assertEqual(q["terms"], ["配送時間" if revised else "配送術"])
                value = {"summary": True, "terms": [q["terms"][0] == "配送時間"]}
            elif step == "revise":
                self.assertEqual(q["masked"][0], "配送時間は変えません。")
                value = ["配送時間を維持します。", *q["masked"][1:]]
            if step == "send":
                self.show(data, answer={"id":"wrong", "value": True}, rc=2)
            answer = {"id": question["id"], "value": value}
        self.show(data, answer=answer)
        self.assertFalse(list(self.reports.glob(".writer-*.json")))
        self.assertEqual(self.record(1)["conclusion"], "配送時間を維持します。")
        sent = [json.loads(s) for s in (self.tmp / "outgoing").read_text().splitlines()]
        self.assertEqual(len(sent), 3)
        self.assertIn("配送時間は変えません。", sent[1])
        for forbidden in (excerpt, "print(", "配送時間は変えます。"):
            self.assertNotIn(forbidden, "".join(sent))
