#!/usr/bin/env python3
"""Run a trusted test command at base (with head tests) and head in fresh worktrees."""
import argparse
from collections import deque
from pathlib import Path
import subprocess
import sys
import tempfile

from _git import commit, enter_repo, git, run


def validate_tests(head, tests):
    for name in tests:
        path = Path(name)
        if path.is_absolute() or ".." in path.parts or ".git" in path.parts or not path.name:
            raise ValueError(f"expected a repository-relative test file: {name}")
        entry = git("ls-tree", "-z", head, "--", name)
        if not entry.startswith(("100644 blob ", "100755 blob ")):
            raise ValueError(f"missing or non-regular test file at head: {name}")


def trial(label, rev, head, tests, command):
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp).resolve() / "tree"
        git("worktree", "add", "--detach", "--quiet", tree, rev)
        try:
            if label == "base":
                for name in tests:
                    target = tree / name
                    if target.resolve() != target or target.is_dir():
                        raise ValueError(f"unsafe test destination: {name}")
                git("-C", tree, "restore", "--source", head, "--worktree", "--", *tests)
            with subprocess.Popen(command, cwd=tree, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, text=True, errors="replace") as proc:
                tail = deque(proc.stdout, maxlen=12)
                code = proc.wait()
            print(f"{label} {rev[:12]} => exit {code}")
            print("".join(tail).rstrip(), flush=True)
            return code
        finally:
            git("worktree", "remove", "--force", tree)


def main():
    parser = argparse.ArgumentParser(description=__doc__, usage="%(prog)s --base REV --head REV "
                                     "--tests PATH [PATH ...] -- COMMAND [ARG ...]")
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--tests", required=True, action="extend", nargs="+")
    argv = sys.argv[1:]
    split = argv.index("--") if "--" in argv else len(argv)
    args = parser.parse_args(argv[:split])
    command = argv[split + 1:]
    if not command:
        parser.error("provide a test command after --")
    enter_repo()
    base, head = commit(args.base), commit(args.head)
    validate_tests(head, args.tests)
    before = trial("base", base, head, args.tests, command)
    after = trial("head", head, head, args.tests, command)
    if before == 0 or after != 0:
        print("Review required: expected a failing base and passing head.")
        return 1
    print("Inspect the base failure above to confirm it reproduces the reported problem.")
    return 0


if __name__ == "__main__":
    raise SystemExit(run(main))
