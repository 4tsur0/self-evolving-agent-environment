"""Run one serial, pass-gated matrix in a new external scratch directory."""
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
CASES = sorted(p.parent.name for p in (HERE.parent / "cases").glob("*/case.json")
               if p.parent.name not in {"retry-trace", "coding-regression"})
CONFIGS = [line.split() for line in (HERE / "codex_matrix.txt").read_text().splitlines() if line]


def fields(line):
    return dict(x.split("=", 1) for x in line.split("\t")[4:] if "=" in x)


def passed(row):
    return (row["rc"], row["timeout"], row["oracle"], row["extra"]) == ("0", "0", "PASS", "")


def main():
    out = Path(os.environ["MATRIX_OUT"]).resolve()
    results = out / "results.tsv"
    if results.exists() or (out / "runs").exists():
        sys.exit("Use fresh scratch")
    subprocess.run(["sh", HERE / "fetch_click.sh", out], check=True)
    pairs = [(case, config) for case in CASES for config in CONFIGS]
    for round_no in range(1, 4):
        survivors = []
        for case, config in pairs:
            name, model, effort = config
            label = f"{name}-{round_no}"
            run = subprocess.run(["zsh", HERE / "codex_run_one.sh", label, model, effort, "minimal"],
                                 env=dict(os.environ, CASE=case, MATRIX_OUT=str(out)))
            line = results.read_text().splitlines()[-1] if results.exists() else ""
            row = fields(line)
            if line.split("\t")[0] != label or row.get("case") != case:
                sys.exit(f"Missing result {case} {label} rc={run.returncode}")
            print(case, label, row["rc"], row["oracle"], row["secs"], flush=True)
            log = (out / "runs" / case / f"{label}-minimal/codex.log").read_text(errors="replace")
            if re.search(r"permission denied|approval denied|access denied|usage limit reached|"
                         r"quota exceeded|not authorized|rejected by policy|sandbox denied", log, re.I):
                sys.exit("Stopped for review of denial or limit")
            if run.returncode and row["timeout"] != "1":
                sys.exit("Stopped for CLI error review")
            if passed(row):
                survivors.append((case, config))
        pairs = survivors


if __name__ == "__main__":
    main()
