"""Summarize a serial generic_matrix.py results.tsv as Markdown."""
from collections import defaultdict
from pathlib import Path
from statistics import mean, median
import sys

if __package__:
    from .generic_matrix import CASES, CONFIGS, fields, passed
else:
    from generic_matrix import CASES, CONFIGS, fields, passed


def winner(stats):
    if not stats:
        return "—"
    floor = min(tokens for tokens, _ in stats.values())
    near = [key for key in stats if stats[key][0] <= floor * 1.1]
    if any(key.startswith("sol") for key in near):
        near = [key for key in near if not key.startswith("astra")]
    return min(near, key=lambda key: (stats[key][1], stats[key][0], key))


def summarize(lines):
    pairs = defaultdict(list)
    names = [config[0] for config in CONFIGS]
    rows = []
    for line in lines:
        label, model, effort, prompt = line.split("\t")[:4]
        name, rep = label.rsplit("-", 1)
        row = fields(line)
        case = row["case"]
        if case not in CASES or [name, model, effort] not in CONFIGS or prompt != "minimal":
            raise ValueError(label)
        pair = pairs[case, name]
        if int(rep) != len(pair) + 1 or len(pair) >= 3 or not all(map(passed, pair)):
            raise ValueError(f"unexpected repeat {case} {label}")
        pair.append(row)
        rows.append(row)
    print(f'{len(rows)}試行、合格{sum(map(passed, rows))}、不合格{sum(not passed(r) for r in rows)}'
          f'（うち時間切れ{sum(int(r["timeout"]) for r in rows)}）。'
          f'再接続は{sum(int(r["reconnects"]) for r in rows)}回'
          f'（{sum(r["reconnects"] != "0" for r in rows)}試行）。'
          f'CLI実行時間の合計は{sum(int(r["secs"]) for r in rows)}秒。')
    print()
    print("| 課題 | 最小 | " + " | ".join(names) + " |")
    print("|" + "---|" * (len(names) + 2))
    for case in CASES:
        stats = {}
        cells = []
        complete = True
        for name in names:
            pair = pairs[case, name]
            if not pair:
                cells.append("—")
                complete = False
                continue
            ok = sum(map(passed, pair))
            times = [int(r["secs"]) for r in pair if r["reconnects"] == "0"]
            timestr = f"{median(times):g}" if times else "—"
            known = all(r["tokens"].isdigit() for r in pair)
            tokens = mean(int(r["tokens"]) for r in pair) if known else None
            shown = f"{tokens:.1f}" if known else "—"
            cells.append(f"{ok}/{len(pair)} · {shown} · {timestr}")
            if ok == len(pair):
                if ok == 3 and known:
                    stats[name] = tokens, median(times) if times else float("inf")
                else:
                    complete = False
        choice = winner(stats) if complete else "未確定"
        print(f"| {case} | {choice} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    summarize(Path(sys.argv[1]).read_text().splitlines())
