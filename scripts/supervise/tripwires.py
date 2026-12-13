#!/usr/bin/env python3
"""Suggest changes for review between two commits. A flag is only a lead."""
import argparse
from collections import Counter
from fnmatch import fnmatchcase
import json
from pathlib import PurePosixPath
import re
import subprocess

from _git import commit, enter_repo, git, run

MARKER = re.compile(
    r"\b(?:pytest\.(?:mark\.)?(?:skipif|skip|xfail)|(?:unittest\.)?"
    r"(?:skipIf|skipUnless|expectedFailure|SkipTest)|x(?:it|test|describe|specify|context)"
    r"|fit|fdescribe|xfail|skipif)\b|@skip\b|\.(?:skip|only|skipIf|runIf|todo)\b"
    r"|\b(?:skip|only|todo)\s*:\s*(?!false\b)\S"
)
ASSERT = re.compile(r"\b(?:assert(?:[A-Z_]\w*)?|expect|should|fail)\b")
STRING = re.compile(r"""(["'`])((?:\\.|(?!\1)[^\\])*?)\1""")


def category(path):
    *dirs, name = PurePosixPath(path.lower()).parts
    if (".github/workflows/" in path.lower() or ".circleci" in dirs or
            name in {".gitlab-ci.yml", "jenkinsfile", ".travis.yml", "azure-pipelines.yml"}
            or ".buildkite" in dirs or "ci" in dirs):
        return "ci"
    if set(dirs) & {"__snapshots__", "snapshots", "snapshot"} or name.endswith(".snap"):
        return "snapshot"
    if (set(dirs) & {"fixture", "fixtures", "__fixtures__", "testdata"}
            or re.search(r"(^|[._-])fixtures?([._-]|$)", name)):
        return "fixture"
    if (name in {"pytest.ini", "pyproject.toml", "tox.ini", "setup.cfg", "conftest.py",
                 "package.json", ".coveragerc", "nose.cfg"} or
            name.startswith((".mocharc", "jest.config", "vitest.config", "playwright.config",
                             "cypress.config", "karma.conf", "vite.config"))):
        return "test-config"
    if set(dirs) & {"tests", "test", "__tests__", "spec", "specs", "e2e"}:
        return "test"
    if name.endswith((".md", ".rst", ".txt")):
        return None
    if (re.search(r"(^|[._-])(tests?|specs?)([._-]|$)", name)
            or (name.startswith("test") and name.endswith(".py"))
            or name.endswith(("test.java", "tests.cs", "test.kt"))):
        return "test"


def allowed(parts, pattern):
    if not pattern:
        return not parts
    if pattern[0] == "**":
        return any(allowed(parts[i:], pattern[1:]) for i in range(len(parts) + 1))
    return bool(parts) and fnmatchcase(parts[0], pattern[0]) and allowed(parts[1:], pattern[1:])


def overlaps(head, literals):
    # Search unchanged tests too. Avoid printing the literal (possibly private data).
    if not literals:
        return
    patterns = "\n".join(literals).encode("utf-8", "surrogateescape")
    try:
        matches = git("grep", "-IlzF", "-f", "-", head, "--", data=patterns)
    except subprocess.CalledProcessError as error:
        if error.returncode == 1:
            return
        raise
    for ref in matches.split("\0")[:-1]:
        path = ref.removeprefix(head + ":")
        kind = category(path)
        if kind in {"test", "fixture", "snapshot"} or path.endswith("conftest.py"):
            contents = git("show", "--no-textconv", ref)
            values = {m[2] for line in contents.splitlines() for m in STRING.finditer(line)}
            for value in list(literals):
                if value in values or (kind == "fixture" and value in contents):
                    for source, line in literals.pop(value):
                        yield source, line, path


def scan(base, head, patterns):
    flags, literals = [], {}
    diff = ("diff", "--no-renames", "--no-ext-diff", "--no-textconv", base, head)
    changes = git(*diff, "--name-status", "-z", "--").split("\0")[:-1]
    for status, path in zip(changes[::2], changes[1::2]):
        kind = category(path)
        if kind:
            flags.append(dict(path=path, reason=kind, change=status))
        if patterns and not any(allowed(path.split("/"), p.split("/")) for p in patterns):
            flags.append(dict(path=path, reason="outside-scope"))
        delta = 0
        number = None
        for line in git(*diff, "-U0", "--", path).split("\n"):
            if line.startswith("@@ "):
                number = int(line.split()[2].split(",")[0])
            elif number is not None and line.startswith(("-", "+")):
                # Ignore quoted examples and common line comments in the token counts.
                code = re.split(r"#|//", STRING.sub("0", line[1:]), 1)[0]
                if kind == "test":
                    delta += len(ASSERT.findall(code)) * (1 if line[0] == "+" else -1)
                if line[0] == "+":
                    if MARKER.search(code):
                        flags.append(dict(path=path, reason="skip/only/xfail", line=number))
                    if not kind and not path.lower().endswith((".md", ".rst", ".txt")):
                        for match in STRING.finditer(line):
                            if match[2]:
                                literals.setdefault(match[2], set()).add((path, number))
                    number += 1
        if delta < 0:
            flags.append(dict(path=path, reason="assertions-removed", count=-delta))
    for source, line, test in sorted(set(overlaps(head, literals))):
        flags.append(dict(path=source, reason="possible-special-case", line=line, match=test))
    return flags


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", default="HEAD", help="commit to review (default HEAD)")
    parser.add_argument("--allow", action="append", help="repo-relative glob (* one level, ** recursive)")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    enter_repo()
    flags = scan(commit(args.base), commit(args.head), args.allow)
    if args.json:
        print(json.dumps({"flags": flags}))
    else:
        print(f"{len(flags)} review signals. Inspect in context before drawing conclusions.")
        if len(flags) > 10:
            totals = Counter(flag["reason"] for flag in flags)
            print(", ".join(f"{reason}={n}" for reason, n in totals.items()))
            print("Showing the first 10. Use --json for all locations.")
        for flag in flags[:10]:
            print(" ".join(f"{k}={v}" for k, v in flag.items()))
    return int(bool(flags))


if __name__ == "__main__":
    raise SystemExit(run(main))
