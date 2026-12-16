"""Private, ordered report records for one project and one task."""

from __future__ import annotations

import difflib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
from contextlib import contextmanager
from dataclasses import dataclass

from .privacy import redact, sensitive
from .validate import validate_html


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, message="報告記録か比較対象を確認できません。"):
    if not ok:
        raise ValueError(message)


def git(*args):
    # Only read committed objects. In particular, don't run textconv / external diffs.
    result = subprocess.run(["git", "-c", "core.quotePath=false", *args], capture_output=True)
    require(result.returncode == 0, "Git の確認に失敗しました。作業場所・除外設定・コミットを確認してください。")
    return result.stdout


def private(path, directory=False):
    info = path.lstat()
    ok = (stat.S_ISDIR(info.st_mode) if directory
          else stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
    require(ok and info.st_uid == os.getuid()
            and stat.S_IMODE(info.st_mode) == (0o700 if directory else 0o600),
            "報告先の所有者・種類・権限を確認してください。フォルダは700、ファイルは600です。")


def save(path, text):
    require(not sensitive(text), "保存物に秘密情報または個人情報が残っています。")
    # Never replace a file or follow a link.
    with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as f:
        private(path)
        f.write(text.encode())


@dataclass
class Comparison:
    before: str | None
    after: str
    patch: str
    files: str = ""
    approved: str | None = None
    approved_patch: str = ""
    spec: str | None = None

    @property
    def label(self):
        if not self.before:
            return "初回"
        return "変更なし" if not self.patch else ""


def spec_delta(old, new):
    lines = difflib.unified_diff(old.splitlines(True), new.splitlines(True),
                                 "前の仕様", "今回の仕様", lineterm="\n")
    return "".join(s if s.endswith("\n") else s + "\n\\ No newline at end of file\n" for s in lines)


def commit(ref):
    require(isinstance(ref, str) and re.fullmatch("[a-f0-9]{7,64}", ref),
            "実装の初回報告には作業開始時点のコミットが必要です。")
    return git("rev-parse", "--verify", ref + "^{commit}").decode().strip()


class History:
    def __init__(self, slug):
        require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", slug) and not sensitive(slug),
                "個人情報を含まない作業名を使ってください。")
        require(git("rev-parse", "--show-prefix") == b"\n", "プロジェクトのルートから実行してください。")
        self.task = Path("specs") / slug
        self.spec = self.task / "spec.html"
        self.path = self.task / "reports"
        self.snapshots = self.path / "snapshots"

    def preflight(self):
        require(self.path.resolve() == Path.cwd() / self.path, "保存先のリンクは使用できません。")
        require(not git("ls-files", "-z", "--", str(self.path)), "報告先に追跡済みのファイルがあります。")
        # Check each concrete output too, including nested negations of ignore rules.
        for file in (self.path / f"{self.number}.md", self.path / f"{self.number}.html",
                     self.snapshots / f"{self.number}.html"):
            git("check-ignore", "-q", "--", str(file))
            require(not file.exists() and not file.is_symlink(), "不完全な報告記録を確認してください。")
        for folder in (self.path, self.snapshots):
            if folder.exists() or folder.is_symlink():
                private(folder, True)
                for item in folder.iterdir():
                    if item != self.snapshots:
                        private(item)

    @contextmanager
    def locked(self):
        # Lock the existing project directory, so even a missing ignore rule creates no file.
        fd = os.open(".", os.O_RDONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.records = []
            self.number = 1
            require(self.path.resolve() == Path.cwd() / self.path)
            if self.path.exists():
                private(self.path, True)
                self.number += len(list(self.path.glob("*.md")))
            self.preflight()
            for n in range(1, self.number):
                record = json.loads((self.path / f"{n}.md").read_text().split("\n\n", 1)[1])
                require(record["number"] == n and record["kind"] in ("spec", "implementation"))
                require(record["status"] in ("承認", "却下", "未回答"))
                require(record["report_sha256"] == digest((self.path / f"{n}.html").read_bytes()))
                self.records.append(record)
            yield self
        finally:
            os.close(fd)

    @property
    def pending(self):
        return self.path / f".writer-{self.number}.json"

    def save_private(self, target, text):
        self.preflight()
        self.path.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.preflight()
        scratch = self.path / (".writing-" + secrets.token_hex(16))
        for path in (scratch, target):
            git("check-ignore", "-q", "--", str(path))
        save(scratch, text)
        scratch.replace(target)

    def latest(self, kind, approved=False):
        return next((r for r in reversed(self.records) if r["kind"] == kind
                     and (not approved or r["status"] == "承認")), None)

    def snapshot(self, record):
        data = (self.snapshots / f'{record["number"]}.html').read_bytes()
        require(digest(data) == record["after"], "仕様の写しと報告記録が一致しません。")
        return data.decode()

    def read_spec(self):
        require(not self.spec.is_symlink() and self.spec.is_file(), "仕様の正本を確認してください。")
        text = self.spec.read_bytes().decode()
        validate_html(text)
        return text

    def verify(self, expected):
        last = self.latest("spec")
        require(last and last["status"] == "承認" and last["after"] == expected
                and self.snapshot(last) == self.read_spec(),
                "承認・写し・仕様の正本・受け渡す版が一致しないため止めました。")

    def handoff(self, stage, expected):
        self.verify(expected)
        receipt = self.path / "cold-read.sha256"
        if stage == "cold-read":
            self.save_private(receipt, expected + "\n")
        else:
            require(receipt.is_file() and receipt.read_bytes() == (expected + "\n").encode(),
                    "コールドリードに渡した版と一致しないため止めました。")

    def compare(self, kind, base=None, head=None):
        last = self.latest(kind)
        approved = self.latest(kind, approved=True)
        separate = approved and approved["after"] != last["after"]
        if kind == "spec":
            current = self.read_spec()
            result = Comparison(last["after"] if last else None, digest(current.encode()),
                                spec_delta(self.snapshot(last), current) if last else current, spec=current)
            if separate:
                result.approved = approved["after"]
                result.approved_patch = spec_delta(self.snapshot(approved), current)
            return result

        before = commit(last["after"] if last else base)
        after = commit(git("rev-parse", "--verify", "HEAD").decode().strip() if head is None else head)
        if not last and (self.latest("spec") or self.spec.exists()):
            agreed = git("cat-file", "blob", f"{before}:{self.spec}")
            # Reporting is not permission to start implementation. A report can
            # cover a missed requirement, even a missing cold read.
            self.verify(digest(agreed))
        options = ("diff", "--no-color", "--no-ext-diff", "--no-textconv", "--no-renames")
        files = git(*options, "--name-status", "-z", before, after, "--").decode().split("\0")[:-1]
        changes = "\n".join(f"{status}  {path}" for status, path in zip(files[::2], files[1::2]))
        result = Comparison(before, after, git(*options, before, after, "--").decode(), changes)
        if separate:
            result.approved = commit(approved["after"])
            result.approved_patch = git(*options, result.approved, after, "--").decode()
        return result

    def record(self, comparison, report, conclusion, changes, status, feedback):
        self.preflight()
        entry = dict(number=self.number, kind="spec" if comparison.spec else "implementation",
                     status=status, before=comparison.before, after=comparison.after,
                     approved_baseline=comparison.approved, conclusion=conclusion, changes=changes,
                     report_sha256=digest(report.encode()), feedback=redact(feedback))
        # Indented JSON is a Markdown code block: comments can never become Markdown links.
        data = json.dumps(entry, ensure_ascii=False, indent=2)
        note = f"# 報告 {self.number}　{status}\n\n" + "".join("    " + row + "\n" for row in data.split("\n"))
        require(not sensitive(note), "報告記録に伏せるべき情報が残っています。")
        self.path.mkdir(mode=0o700, parents=True, exist_ok=True)
        if comparison.spec:
            self.snapshots.mkdir(mode=0o700, exist_ok=True)
        self.preflight()
        if comparison.spec:
            save(self.snapshots / f"{self.number}.html", comparison.spec)
        save(self.path / f"{self.number}.html", report)
        save(self.path / f"{self.number}.md", note)
