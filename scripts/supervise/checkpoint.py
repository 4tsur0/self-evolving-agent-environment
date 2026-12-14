#!/usr/bin/env python3
"""One compact snapshot of a running worker for the supervisor's periodic check.

Shows the Orca worker state and the end of its output, commits and changes since the
base (uncommitted work included), the tripwires signals for that state, and optionally
the exit status of one test command. Signals are reasons to look, not verdicts.
Exit status: 0 when observed, 1 when the worker could not be observed or the test failed.
The test runs on the live worktree, which may change while it runs.
"""
import argparse
from collections import Counter
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _git import commit, enter_repo, git, run  # noqa: E402
import tripwires  # noqa: E402


def orca(*args, timeout=30):
    try:
        out = subprocess.run(["orca", "orchestration", *args], capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as error:
        return None, str(error)
    return (out.stdout, None) if out.returncode == 0 else (None, (out.stderr or out.stdout).strip()[:200])


def worker_lines(dispatch, tail):
    shown, error = orca("worker-show", "--dispatch", dispatch, "--json")
    if shown is None:
        return [f"worker: unavailable ({error})"], False
    data = json.loads(shown)
    data = data.get("result", data)
    keys = ("state", "stage", "liveness", "waitingOnHuman")
    lines = ["worker: " + " ".join(f"{k}={data.get(k)}" for k in keys if data.get(k) is not None)]
    observation = data.get("observation")
    if isinstance(observation, dict) and "agentWait" in observation:
        wait = observation["agentWait"]
        lines.append("waiting on a human: " + ("no" if wait is None else json.dumps(wait, ensure_ascii=False)[:200]))
    else:
        lines.append("waiting on a human: not observed")
    if tail:
        output, error = orca("worker-read", "--dispatch", dispatch)
        text = (output or error or "").rstrip().splitlines()[-tail:]
        lines += ["output tail:"] + [f"  {line[:240]}" for line in text]
    return lines, True


def change_lines(base, patterns):
    head = commit("HEAD")
    log = git("log", "--format=%h %cr %s", f"{base}..{head}").splitlines()
    lines = [f"commits since base: {len(log)}"] + [f"  {entry[:160]}" for entry in log[:5]]
    # Include uncommitted tracked changes without touching the index or worktree.
    snapshot = git("stash", "create").strip() or head
    stat = git("diff", "--shortstat", base, snapshot).strip() or "no changes"
    lines.append(f"changes vs base (commits + uncommitted): {stat}")
    untracked = git("ls-files", "--others", "--exclude-standard", "-z").split("\0")[:-1]
    if untracked:
        lines.append(f"untracked files: {len(untracked)} " + ", ".join(untracked[:5]))
    flags = tripwires.scan(base, snapshot, patterns)
    if patterns:
        flags += [dict(path=p, reason="outside-scope") for p in untracked
                  if not any(tripwires.allowed(p.split("/"), g.split("/")) for g in patterns)]
    totals = Counter(flag["reason"] for flag in flags)
    lines.append("signals: " + (", ".join(f"{r}={n}" for r, n in sorted(totals.items())) or "none"))
    for flag in [f for f in flags if f["reason"] in ("outside-scope", "skip/only/xfail", "assertions-removed")][:8]:
        lines.append("  " + " ".join(f"{k}={v}" for k, v in flag.items()))
    return lines


def test_lines(command, timeout):
    started = time.monotonic()
    try:
        out = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return [f"test: {command} => timeout after {timeout}s"], False
    tail = (out.stdout + out.stderr).rstrip().splitlines()[-3:]
    lines = [f"test: {command} => exit {out.returncode} ({time.monotonic() - started:.0f}s)"]
    return lines + [f"  {t[:200]}" for t in tail], out.returncode == 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True, help="commit the work started from")
    parser.add_argument("--worktree", default=".", help="the worker's worktree (default: current directory)")
    parser.add_argument("--dispatch", help="Orca dispatch id, to show the worker state and output tail")
    parser.add_argument("--tail", type=int, default=12, help="output lines to show (0 for none)")
    parser.add_argument("--allow", action="append", help="allowed repo-relative glob (* one level, ** recursive)")
    parser.add_argument("--test", help="test command to run in the worktree, e.g. 'node --test tests/*.test.mjs'")
    parser.add_argument("--test-timeout", type=int, default=600)
    args = parser.parse_args()
    lines, ok = worker_lines(args.dispatch, args.tail) if args.dispatch else ([], True)
    enter_repo(args.worktree)
    lines += change_lines(commit(args.base), args.allow)
    if args.test:
        more, passed = test_lines(args.test, args.test_timeout)
        lines, ok = lines + more, ok and passed
    print("\n".join(lines))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(run(main))
