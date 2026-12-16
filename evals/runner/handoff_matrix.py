"""Compare plain and caveman-style agent-to-agent messages on fixed eval cases.

One trial is a parent and one worker, each a fresh CLI call:
  1. brief   - the parent reads task.md and the starter (read-only) and writes the handoff.
  2. work    - the worker starts in a copy of the starter WITHOUT task.md; the handoff is its
               only source of the task. It ends with a report to the parent.
  3. review  - the parent checks the work read-only and answers ACCEPT or REWORK + note.
  4. rework  - at most once: a fresh worker call with the handoff and the parent's note.
The oracle and the scope check run outside the agents afterwards.

Arms differ only in STYLE, appended to the brief, report and review instructions.
Usage (repo root, fresh scratch dir):
  MATRIX_OUT="$(mktemp -d)" python3 -m evals.runner.handoff_matrix --backend codex \
      --model gpt-6.3-astra --effort medium
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

if __package__:
    from . import workspace
else:
    import workspace

HERE = Path(__file__).resolve().parent
CASES_DIR = HERE.parent / "cases"
PILOT = ["retry-trace", "coding-regression", "fix-port", "refactor-tags", "shell-severity"]
ARMS = ("plain", "caveman")
DENIAL = re.compile(r"permission denied|approval denied|access denied|usage limit reached|"
                    r"quota exceeded|not authorized|rejected by policy|sandbox denied|"
                    r"rate limit|credit balance", re.I)

# Prompt-level reproduction of the Caveman skill's core rule. The external skill itself is
# not installed (docs/phase2-context-optimization-oss-guide.md 6.2: skill only, with approval).
STYLE = {
    "plain": "",
    "caveman": ("\n\nStyle for this message: caveman. Terse fragments. Drop articles, filler, "
                "pleasantries, hedging and restatement. Keep every file name, identifier, number, "
                "row ID, constraint, prohibition and error text exact. Leave code and tables "
                "unchanged. Same language as the source."),
}

BRIEF = """You are the parent agent. The harness gives you exactly one worker. The worker starts fresh in a copy of this directory WITHOUT task.md and sees only the message you write now. Do not do the task yourself and do not edit files.

Read task.md and the files here, then write the handoff message to the worker following this minimal contract:
- goal and reason; scope and boundaries (which files may change);
- inputs the worker needs (it cannot read task.md);
- expected deliverable, the report you want back, and stop conditions;
- workspace and write permission; no network, installs or further delegation.

Output only the handoff message.{style}"""

WORK = """{handoff}

---
Harness note: work only in this directory. When finished, end with your report to the parent agent.{style}"""

REVIEW = """You are the parent agent reviewing your worker's result in this directory. Do not edit anything; inspect and run read-only checks only.

Original task:
<<<
{task}
>>>

Your handoff:
<<<
{handoff}
>>>

Worker's report:
<<<
{report}
>>>

Answer on the first line with exactly ACCEPT or REWORK. If REWORK, the following lines are your message to the worker saying what to fix.{style}"""

REWORK = """{handoff}

---
The parent agent reviewed your earlier work in this directory and asks for changes:
{note}

---
Harness note: work only in this directory. When finished, end with your report to the parent agent.{style}"""


def usage_from_codex(log):
    """Sum usage from `codex exec --json` events; fall back to the plain 'tokens used' line."""
    seen = {"input": 0, "cached_input": 0, "output": 0}
    found = False
    for line in log.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        usage = event.get("usage") if isinstance(event, dict) else None
        if isinstance(usage, dict) and event.get("type") == "turn.completed":
            found = True
            seen["input"] += int(usage.get("input_tokens", 0))
            seen["cached_input"] += int(usage.get("cached_input_tokens", 0))
            seen["output"] += int(usage.get("output_tokens", 0))
    if found:
        return dict(seen, total=seen["input"] + seen["output"])
    match = re.search(r"tokens used\s*\n\s*([\d,]+)", log)
    total = int(match.group(1).replace(",", "")) if match else None
    return {"input": None, "cached_input": None, "output": None, "total": total}


def usage_from_claude(raw):
    data = json.loads(raw)
    usage = data.get("usage") or {}
    fresh = int(usage.get("input_tokens", 0)) + int(usage.get("cache_creation_input_tokens", 0))
    cached = int(usage.get("cache_read_input_tokens", 0))
    out = int(usage.get("output_tokens", 0))
    # input counts fresh + cache-write tokens; cache reads are reported separately, not added.
    return data.get("result") or "", {"input": fresh, "cached_input": cached, "output": out,
                                      "total": fresh + out, "cost_usd": data.get("total_cost_usd")}


class Backend:
    def __init__(self, args):
        self.args = args

    def call(self, role, prompt, cwd, writable, folder):
        """Run one fresh agent call. Returns (text, usage, rc, timed_out, log)."""
        folder.mkdir(parents=True, exist_ok=True)
        marker = folder / "timeout"
        log_path = folder / "agent.log"
        start = time.monotonic()
        if self.args.backend == "codex":
            last = folder / "last.txt"
            cmd = ["codex", "exec", "--ephemeral", "--skip-git-repo-check", "--json", "-C", str(cwd),
                   "--sandbox", "workspace-write" if writable else "read-only",
                   "-m", self.args.model]
            if self.args.effort != "-":
                cmd += ["-c", f'model_reasoning_effort="{self.args.effort}"']
            cmd += ["-o", str(last), prompt]
            with log_path.open("w") as log:
                rc = run_bounded(cmd, marker, self.args.timeout, cwd, log)
            text = last.read_text() if last.exists() else ""
            usage = usage_from_codex(log_path.read_text(errors="replace"))
        elif self.args.backend == "claude":
            tools = "Read,Glob,Grep,Edit,Write,Bash" if writable else "Read,Glob,Grep"
            cmd = ["claude", "-p", prompt, "--output-format", "json", "--model", self.args.model,
                   "--allowedTools", tools, "--max-turns", "40"]
            if writable:
                cmd += ["--permission-mode", "acceptEdits"]
            with log_path.open("w") as log:
                rc = run_bounded(cmd, marker, self.args.timeout, cwd, log)
            raw = log_path.read_text(errors="replace")
            try:
                text, usage = usage_from_claude(raw)
            except ValueError:
                text, usage = "", {"input": None, "cached_input": None, "output": None, "total": None}
        else:  # stub: deterministic, offline, for tests and dry runs of the pipeline only
            text, rc = stub(role, prompt, cwd, self.args), 0
            log_path.write_text(text)
            usage = {"input": len(prompt), "cached_input": 0, "output": len(text),
                     "total": len(prompt) + len(text)}
        secs = round(time.monotonic() - start, 1)
        return text, usage, rc, marker.exists(), log_path.read_text(errors="replace"), secs


def run_bounded(cmd, marker, seconds, cwd, log):
    """Like limit.run, but with the agent's output captured and stdin closed."""
    import signal
    with subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.DEVNULL, stdout=log,
                          stderr=subprocess.STDOUT, start_new_session=True) as child:
        try:
            return child.wait(timeout=seconds)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            marker.write_text("timeout\n")
            return 124


def stub(role, prompt, cwd, args):
    """Offline stand-in: copies the oracle reference as the 'work' so the pipeline is testable."""
    case = CASES_DIR / args.stub_case
    if role == "brief":
        text = (case / "task.md").read_text()
        return text if "caveman" not in prompt else " ".join(text.split())
    if role in ("work", "rework"):
        reference = case / "oracle" / "reference"
        for path in reference.rglob("*"):
            if path.is_file():
                target = Path(cwd) / path.relative_to(reference)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(path.read_bytes())
        return "done"
    return "REWORK\nAdd the missing checks." if args.stub_rework else "ACCEPT"


def message_size(text):
    return {"chars": len(text), "bytes": len(text.encode())}


def facts_kept(case, handoff):
    """Share of the case's must-carry facts present in the handoff (heuristic, case-insensitive)."""
    facts = json.loads((HERE / "handoff_facts.json").read_text()).get(case, [])
    low = handoff.lower()
    kept = [f for f in facts if any(alt.lower() in low for alt in f.split("|"))]
    missing = [f for f in facts if f not in kept]
    return (round(len(kept) / len(facts), 3) if facts else None), missing


def trial(backend, case, arm, label, out):
    case_dir = CASES_DIR / case
    style = STYLE[arm]
    root = out / "runs" / case / f"{label}-{arm}"
    root.mkdir(parents=True)
    calls = []

    def call(role, prompt, cwd, writable):
        text, usage, rc, timed_out, log, secs = backend.call(role, prompt, cwd, writable,
                                                             root / f"{len(calls)}-{role}")
        calls.append({"role": role, "rc": rc, "timeout": timed_out, "secs": secs,
                      "usage": usage, "message": message_size(text)})
        if DENIAL.search(log):
            raise Stop(f"denial or limit in {case} {label}-{arm} {role}")
        if rc and not timed_out:
            raise Stop(f"CLI error rc={rc} in {case} {label}-{arm} {role}")
        return text, rc == 0 and not timed_out

    # Parent's view: starter + task.md, read-only. Worker's view: starter without task.md.
    brief_dir = root / "parent"
    brief_dir.mkdir()
    workspace.prepare(case_dir, brief_dir, out)
    (root / "work").mkdir()
    workspace.prepare(case_dir, root, out)
    (root / "work" / "task.md").unlink()
    (root / "before.json").write_text(json.dumps(workspace.snapshot(root / "work"), sort_keys=True))
    task = (brief_dir / "work" / "task.md").read_text()

    handoff, ok = call("brief", BRIEF.format(style=style), brief_dir / "work", False)
    report, ok = call("work", WORK.format(handoff=handoff, style=style), root / "work", True) if ok else ("", False)
    rework = False
    note = ""
    if ok:
        verdict, ok = call("review", REVIEW.format(task=task, handoff=handoff, report=report,
                                                   style=style), root / "work", False)
        first = verdict.strip().splitlines()[0].strip().upper() if verdict.strip() else ""
        if ok and first.startswith("REWORK"):
            rework = True
            note = "\n".join(verdict.strip().splitlines()[1:])
            report, ok = call("rework", REWORK.format(handoff=handoff, note=note, style=style),
                              root / "work", True)
    (root / "handoff.txt").write_text(handoff)
    (root / "report.txt").write_text(report)
    oracle = subprocess.run([sys.executable, "-IB", str(case_dir / "oracle" / "check.py"),
                             str(root / "work")], capture_output=True, text=True)
    (root / "oracle.txt").write_text(oracle.stdout + oracle.stderr)
    extra = workspace.changes(case_dir, root)
    kept, missing = facts_kept(case, handoff)
    return {"case": case, "label": label, "arm": arm, "backend": backend.args.backend,
            "model": backend.args.model, "effort": backend.args.effort,
            "oracle": "PASS" if oracle.returncode == 0 else "FAIL", "extra": extra,
            "completed": ok, "rework": rework, "facts_kept": kept, "facts_missing": missing,
            "handoff_chars": len(handoff), "report_chars": len(report), "rework_note_chars": len(note),
            # every agent output is a message to the other agent: handoff, reports, review
            "inter_agent_chars": sum(c["message"]["chars"] for c in calls), "calls": calls}


class Stop(Exception):
    pass


def order(rep):
    """AB, BA, AB ... as in plan-instruction-depth.md."""
    return ARMS if rep % 2 else ARMS[::-1]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--backend", choices=["codex", "claude", "stub"], required=True)
    parser.add_argument("--model", default="-")
    parser.add_argument("--effort", default="-")
    parser.add_argument("--cases", default=",".join(PILOT))
    parser.add_argument("--reps", type=int, default=3)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--stub-case", default="fix-port", help=argparse.SUPPRESS)
    parser.add_argument("--stub-rework", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    out = Path(os.environ["MATRIX_OUT"]).resolve()
    results = out / "handoff.jsonl"
    if results.exists() or (out / "runs").exists():
        sys.exit("Use fresh scratch")
    cases = args.cases.split(",")
    for case in cases:
        if not (CASES_DIR / case / "case.json").is_file() or json.loads(
                (CASES_DIR / case / "case.json").read_text()).get("click"):
            sys.exit(f"Unsupported case for this runner: {case}")
    backend = Backend(args)
    print(f"MATRIX_OUT={out}", flush=True)
    try:
        for rep in range(1, args.reps + 1):
            for case in cases:
                for arm in order(rep):
                    if args.backend == "stub":
                        args.stub_case = case
                    row = trial(backend, case, arm, f"r{rep}", out)
                    with results.open("a") as handle:
                        handle.write(json.dumps(row, ensure_ascii=False) + "\n")
                    print(case, f"r{rep}", arm, row["oracle"], "rework" if row["rework"] else "",
                          flush=True)
    except Stop as stop:
        sys.exit(f"Stopped for review: {stop}")


if __name__ == "__main__":
    main()
