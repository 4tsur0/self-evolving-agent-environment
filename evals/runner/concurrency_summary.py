"""Summarize codex_concurrency.sh results: per config and level, and the largest safe level.

Safe level: no reconnects, all exits 0, and median seconds at most SLOW x the level-1 median.
"""
import re
import statistics
import sys
from collections import defaultdict

SLOW = 1.5


def main(path):
    runs = defaultdict(list)
    for line in open(path, encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        m = re.match(r"(.+)-c(\d+)-\d+-\d+$", f[0])
        if not m:
            continue
        d = dict(x.split("=", 1) for x in f[4:] if "=" in x)
        runs[(m.group(1), int(m.group(2)))].append(d)
    configs = sorted({c for c, _ in runs})
    print("config\tlevel\tn\tpass\treconnects\tbad_rc\tmedian_s\tratio\tok")
    for c in configs:
        base = statistics.median(int(d["secs"]) for d in runs[(c, 1)])
        limit = 0
        for level in sorted(lv for cc, lv in runs if cc == c):
            v = runs[(c, level)]
            med = statistics.median(int(d["secs"]) for d in v)
            rec = sum(int(d["reconnects"]) for d in v)
            bad = sum(d["rc"] != "0" for d in v)
            ok = rec == 0 and bad == 0 and med <= SLOW * base
            if ok and limit == level - 1:
                limit = level
            passed = sum(d["oracle"] == "PASS" for d in v)
            print(f"{c}\t{level}\t{len(v)}\t{passed}\t{rec}\t{bad}\t{med:g}\t{med / base:.2f}\t{ok}")
        print(f"{c}\tLIMIT={limit}")


if __name__ == "__main__":
    main(sys.argv[1])
