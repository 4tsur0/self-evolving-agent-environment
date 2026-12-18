"""Run from the target repository via python3 -I /path/to/scripts/review_html."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from .decision import decide, outcome
from .exchange import Exchange, Pending
from .gemini_session import _rules, read_json
from .history import History, require, save
from .render import prepare
from .validate import validate_html


# One review screen at a time on this Mac (see scripts/plannotator-serial).
SERIAL = Path(__file__).resolve().parents[1] / "plannotator-serial"


def annotate(documents, local):
    # A directory outside the project prevents an unfiltered worktree or Markdown
    # attachment being offered to the viewer. Only these validated bytes are served.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(PLANNOTATOR_SHARE="disabled", PLANNOTATOR_AI="disabled", PLANNOTATOR_JINA="0",
               PLANNOTATOR_UPDATE_CHECK="0", PLANNOTATOR_AUTO_UPDATE="0",
               PLANNOTATOR_SKIP_CLAUDE_PLUGIN_UPDATE="1", PLANNOTATOR_GIT_REMOTE_CHECK="0",
               PLANNOTATOR_PACKAGE_LOOKUP="0", PLANNOTATOR_ICON_SETS_URL="off",
               DO_NOT_TRACK="1", NO_ANON_PING="1", DISABLE_TELEMETRY="1")
    if local:
        env["PLANNOTATOR_REMOTE"] = "0"
    with TemporaryDirectory(prefix="review-") as tmp:
        for name, source in documents.items():
            validate_html(source)
            save(Path(tmp) / name, source)
        try:
            result = subprocess.run(
                [sys.executable, str(SERIAL), "annotate", *documents, "--no-jina", "--gate", "--json", "--require-approval"],
                cwd=tmp, env=env, stdout=subprocess.PIPE)
        except KeyboardInterrupt:
            return "未回答", ""
        require(result.returncode != 2, "確認画面を起動できませんでした。")
        try:
            response = read_json(result.stdout) if result.stdout else {}
        except (UnicodeError, ValueError, RecursionError):
            response = {}
        if not isinstance(response, dict):
            response = {}
        feedback = response.get("feedback")
        return outcome(result.returncode, response), feedback if isinstance(feedback, str) else ""


def show(slug, request, answer=None, restart=False):
    kind = request["kind"]
    decision = decide(kind, request.get("signals", []))
    if not decision.show:
        return {"rule": decision.rule, "shown": False, "status": "確認画面なし"}
    with History(slug).locked() as history:
        comparison = history.compare(kind, request.get("base"), request.get("head"))
        companion = history.task / "agreement.md"
        agreement = None
        if kind == "spec" and companion.exists():
            require(not companion.is_symlink() and companion.is_file())
            agreement = companion.read_bytes().decode()
        if restart:
            require(answer is None, "確認をやり直すときに前の回答を使うことはできません。")
            history.pending.unlink(missing_ok=True)
        state = read_json(history.pending.read_bytes()) if history.pending.exists() else None
        require(not answer or state, "対応する書き手の確認がありません。")
        try:
            report = prepare(request, comparison, agreement, Exchange(state, answer))
        except Pending as pending:
            history.save_private(history.pending, json.dumps(pending.state, ensure_ascii=False))
            return {"shown": False, "status": "書き手の確認待ち", "writer": pending.question}
        history.pending.unlink(missing_ok=True)
        local = decision.local or report.local
        status, feedback = annotate(report.documents, local)
        history.record(comparison, report.documents["report.html"], report.conclusion,
                       report.changes, status, feedback)
        if kind == "spec":
            require(comparison.spec == history.read_spec(), "表示中に仕様が変わりました。再確認が必要です。")
        return {"rule": decision.rule, "shown": True, "status": status, "number": history.number,
                "revision": comparison.after, "local_only_required": local}


def main():
    parser = argparse.ArgumentParser(description="確認用の報告を作り、承認された版を検査します。")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("rule-hashes")
    review = sub.add_parser("show")
    review.add_argument("--answer", type=Path)
    review.add_argument("--restart", action="store_true")
    review.add_argument("slug")
    review.add_argument("--input", required=True, type=Path)
    verify = sub.add_parser("verify")
    verify.add_argument("slug")
    verify.add_argument("stage", choices=["cold-read", "implementation"])
    verify.add_argument("sha256")
    args = parser.parse_args()
    try:
        if args.command == "rule-hashes":
            print(json.dumps(_rules(), ensure_ascii=False))
            return 0
        if args.command == "verify":
            with History(args.slug).locked() as history:
                history.handoff(args.stage, args.sha256)
            print(f"{args.stage}  {args.sha256}")
            return 0
        request = read_json(args.input.read_bytes())
        answer = read_json(args.answer.read_bytes()) if args.answer else None
        require(answer is None or isinstance(answer, dict))
        result = show(args.slug, request, answer, args.restart)
        print(json.dumps(result, ensure_ascii=False))
        if "writer" in result:
            return 3
        # Skipping the UI is never approval. Check the JSON, not just process success.
        return int(result["shown"] and result["status"] != "承認")
    except (KeyError, TypeError, IndexError, OSError, UnicodeError, json.JSONDecodeError):
        print("入力・作業場所・記録・起動環境を確認してください。操作を止めました。", file=sys.stderr)
    except ValueError as error:
        print(error, file=sys.stderr)
    return 2
