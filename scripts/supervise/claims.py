#!/usr/bin/env python3
"""Check one-line quotes in fenced claims blocks. Commands and URLs are manual checks."""
import argparse
from pathlib import Path
import re
import subprocess

from _git import commit, enter_repo, git, run


def claims(text):
    """Read the small report format literally, without interpreting YAML or shell syntax."""
    inside = False
    item = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not inside:
            inside = line == "```claims"
        elif line == "```":
            yield item
            item = {}
            inside = False
        elif line:
            if line.startswith("- "):
                if item:
                    yield item
                item = {}
                line = line[2:]
            key, sep, value = line.partition(":")
            if key in ("cmd", "url"):
                key, value = "evidence", line
            if not sep or key not in ("claim", "evidence", "quote") or key in item:
                item["error"] = "malformed or duplicate field"
            else:
                item[key] = value.strip()
    if inside:
        yield {**item, "error": "unclosed claims block"}


def check_path(evidence, quote):
    match = re.fullmatch(r"(.+):(\d+)(?:-(\d+))?\s+@(\S+)", evidence)
    if not match:
        return "invalid evidence"
    path, first, last, rev = match.groups()
    start, end = int(first), int(last or first)
    try:
        ref = f"{commit(rev)}:{path}"
        if git("cat-file", "-t", ref).strip() != "blob":
            return "expected a file"
        lines = git("show", "--no-textconv", ref).split("\n")
    except subprocess.CalledProcessError:
        return "unknown rev/path"
    if lines[-1] == "":
        lines.pop()
    if not 1 <= start <= end <= len(lines):
        return "invalid line range"
    excerpt = "\n".join(lines[start - 1:end])
    if quote in excerpt:
        return "exact"
    if " ".join(quote.split()) in " ".join(excerpt.split()):
        return "whitespace-normalized"
    return "quote not found"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--repo", default=".")
    args = parser.parse_args()
    text = args.report.read_text(encoding="utf-8")
    enter_repo(args.repo)
    flagged = False
    count = 0
    for count, item in enumerate(claims(text), 1):
        statement = item.get("claim", "")
        evidence = item.get("evidence", "")
        quote = item.get("quote", "")
        errors = [f"missing {k}" for k in ("claim", "evidence", "quote") if not item.get(k)]
        if "error" in item:
            errors.append(item["error"])
        status = ""
        if evidence.startswith(("cmd:", "url:")):
            status = "spot-check"
            if not re.fullmatch(r"(?:cmd:\s*\S.*\s+=>\s+exit\s+-?\d+|url:\s*https?://\S+)", evidence):
                errors.append("invalid command or URL evidence")
        elif not errors:
            status = check_path(evidence, quote)
            if status not in {"exact", "whitespace-normalized"}:
                errors.append(status)
                status = ""
        if errors:
            flagged = True
            status = " ".join(filter(None, [status, "flag:", ", ".join(errors)]))
        print(f"{count}. {status} | {statement} | {evidence}")
    if not count:
        print("flag: no claims found")
    return int(flagged or not count)


if __name__ == "__main__":
    raise SystemExit(run(main))
