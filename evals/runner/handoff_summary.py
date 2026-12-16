"""Summarize handoff_matrix.py results (handoff.jsonl) as Markdown. Descriptive only."""
from collections import defaultdict
from math import comb
from pathlib import Path
from statistics import median
import json
import sys


def passed(row):
    return row["oracle"] == "PASS" and row["completed"] and not row["extra"]


def total(row, key="total"):
    values = [c["usage"].get(key) for c in row["calls"]]
    return None if any(v is None for v in values) else sum(values)


def sign_test(wins, losses):
    """Exact two-sided sign test; ties are dropped before calling."""
    n = wins + losses
    if not n:
        return None
    k = min(wins, losses)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def fisher(a, b, c, d):
    """Two-sided Fisher exact test for [[a, b], [c, d]]."""
    n, row1, col1 = a + b + c + d, a + b, a + c
    def prob(x):
        return comb(row1, x) * comb(n - row1, col1 - x) / comb(n, col1)
    observed = prob(a)
    lo, hi = max(0, col1 - (n - row1)), min(row1, col1)
    return min(1.0, sum(prob(x) for x in range(lo, hi + 1) if prob(x) <= observed * (1 + 1e-9)))


def fmt(value, digits=0):
    return "—" if value is None else f"{value:,.{digits}f}"


METRICS = [
    ("handoff_chars", "委譲文の文字数", lambda r: r["handoff_chars"]),
    ("inter_agent_chars", "エージェント間メッセージ合計の文字数", lambda r: r["inter_agent_chars"]),
    ("output", "出力トークン合計（全呼び出し）", lambda r: total(r, "output")),
    ("input", "入力トークン合計（キャッシュ読込を除く）", lambda r: total(r, "input")),
    ("total", "総トークン（入力＋出力）", lambda r: total(r, "total")),
    ("secs", "経過秒", lambda r: sum(c["secs"] for c in r["calls"])),
]


def summarize(rows):
    by_arm = defaultdict(list)
    pairs = defaultdict(dict)
    for row in rows:
        by_arm[row["arm"]].append(row)
        pairs[row["case"], row["label"]][row["arm"]] = row
    plain, cave = by_arm["plain"], by_arm["caveman"]
    lines = [f"{len(rows)}試行（plain {len(plain)}、caveman {len(cave)}）。"
             "数値は記述統計。p値は小標本の参考値で、複数指標を見ているため補正前。", ""]
    lines += ["| 指標 | plain | caveman |", "|---|---|---|"]
    for name, arm in (("合格（oracle・完了・範囲内）", passed), ("手戻り（REWORK）あり", lambda r: r["rework"])):
        lines.append(f"| {name} | {sum(map(arm, plain))}/{len(plain)} | {sum(map(arm, cave))}/{len(cave)} |")
    kept = [[r["facts_kept"] for r in rs if r["facts_kept"] is not None] for rs in (plain, cave)]
    lines.append("| 必須事項の保持率（中央値） | " + " | ".join(
        fmt(median(v) if v else None, 2) for v in kept) + " |")
    for _, label, get in METRICS:
        meds = []
        for rs in (plain, cave):
            vals = [get(r) for r in rs if get(r) is not None]
            meds.append(median(vals) if vals else None)
        lines.append(f"| {label}（中央値） | {fmt(meds[0])} | {fmt(meds[1])} |")
    ok_p, ok_c = sum(map(passed, plain)), sum(map(passed, cave))
    if plain and cave:
        p = fisher(ok_p, len(plain) - ok_p, ok_c, len(cave) - ok_c)
        lines += ["", f"合格率の差の Fisher 正確検定 p={p:.3f}。"]
    lines += ["", "同じ課題・同じ回の対（caveman ÷ plain）:", "",
              "| 指標 | 対の数 | 比の中央値 | 比の範囲 | caveman が小さい対 | 符号検定 p |", "|---|---|---|---|---|---|"]
    complete = [p for p in pairs.values() if set(p) == {"plain", "caveman"}]
    for _, label, get in METRICS:
        ratios, wins, losses = [], 0, 0
        for pair in complete:
            a, b = get(pair["plain"]), get(pair["caveman"])
            if a is None or b is None or not a:
                continue
            ratios.append(b / a)
            wins += b < a
            losses += b > a
        if not ratios:
            lines.append(f"| {label} | 0 | — | — | — | — |")
            continue
        p = sign_test(wins, losses)
        lines.append(f"| {label} | {len(ratios)} | {median(ratios):.3f} | {min(ratios):.2f}–{max(ratios):.2f} | "
                     f"{wins}/{len(ratios)} | {fmt(p, 3)} |")
    lines += ["", "課題別（合格数・手戻り数・委譲文の文字数の中央値）:", "",
              "| 課題 | plain | caveman | caveman で欠けた必須事項 |", "|---|---|---|---|"]
    for case in sorted({r["case"] for r in rows}):
        cells = []
        for rs in (plain, cave):
            sub = [r for r in rs if r["case"] == case]
            cells.append(f"{sum(map(passed, sub))}/{len(sub)} · 手戻り{sum(r['rework'] for r in sub)} · "
                         f"{fmt(median([r['handoff_chars'] for r in sub]) if sub else None)}")
        missing = sorted({m for r in cave if r["case"] == case for m in r["facts_missing"]})
        lines.append(f"| {case} | {cells[0]} | {cells[1]} | {', '.join(missing) or 'なし'} |")
    return "\n".join(lines)


if __name__ == "__main__":
    print(summarize([json.loads(x) for x in Path(sys.argv[1]).read_text().splitlines() if x.strip()]))
