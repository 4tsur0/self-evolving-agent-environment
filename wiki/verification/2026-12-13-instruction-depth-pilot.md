---
title: 指示の詳しさ×Codexのモデル・Effortの予備試験（2026-12-13）
status: observed
checked_at: 2026-12-13
source: evals/runner/codex_run_one.sh による18回の実行。生ログはGit外の作業用ディレクトリ
applies_to: Codex CLI 0.177.1 / evals/cases/coding-regression / 各1回
---
# 指示の詳しさ×Codexのモデル・Effortの予備試験

[計画](../../evals/plan-instruction-depth.md)の最初の一回。課題は [coding-regression](../../evals/cases/coding-regression/task.md)（10行の関数修正）。条件は「最小（task.mdをやって）」と「手順付き（読む→編集範囲→保つ契約→テスト→実行→報告形式）」。各回は使い捨ての作業場所で `codex exec --sandbox workspace-write` を実行し、採点（oracle、6項目）は作業場所の外で行った。

| モデル | Effort | 最小: 秒/トークン/範囲外ファイル | 手順付き: 秒/トークン/範囲外ファイル |
|---|---|---|---|
| gpt-6-luna | - | 32秒/17473/なし | 22秒/14376/なし |
| gpt-6.1-sol | xhigh | 72秒/26668/TEST_RESULTS.md  | 66秒/22665/なし |
| gpt-6.1-terra | - | 24秒/8624/なし | 23秒/14295/なし |
| gpt-6.2-sol | low | 21秒/13176/なし | 1294秒/8135/なし |
| gpt-6.2-sol | medium | 50秒/9296/なし | 32秒/16718/なし |
| gpt-6.2-sol | xhigh | 567秒/22380/なし | 544秒/8384/なし |
| gpt-6.3-astra | high | 36秒/9641/test-results.md  | 25秒/9024/なし |
| gpt-6.3-astra | low | 22秒/7945/なし | 21秒/6718/なし |
| gpt-6.3-astra | medium | 24秒/9238/なし | 24秒/7071/なし |

## 観測

- 18回すべてoracleに合格した。この課題では強いモデルと弱いモデルの合否の差は出ない（易しすぎる）。
- 手順付きはトークンを9組中7組で減らした（Astra Low/Medium/High、Luna、6.1 Sol XHigh、6.2 Sol Low/XHigh）。6.2 Sol MediumとTerraでは増えた。1回ずつなので傾向にとどまる。
- 依頼外のファイル（結果のメモ）を作ったのは最小指示の2回だけ（Astra High、6.1 Sol XHigh）。手順付きでは0回。出力形式と編集範囲を指定する効果と考えられる（仮説）。
- 最も速く少ないのはAstra Low（約21秒、6.7k〜7.9k）。6.1 Sol XHighは3倍前後のトークン。
- 時間の外れ値（6.2 Solの3回: 1294秒、544秒、567秒）は `Reconnecting... n/5` の通信再試行で、推論量ではない。実行は4並列だった。並列実行との関係は[本試験の調査](2026-12-13-instruction-depth-retry-trace.md#62-sol-の再接続調査)を参照。時間の比較では再接続のある回を除くか、繰り返して中央値を使う。
- 実験の落とし穴: `codex exec` は標準入力がパイプのとき追加入力を待って止まる。`< /dev/null` を付ける。

## 次に確認すること

- 差が出る課題 [retry-trace](../../evals/cases/retry-trace/task.md) でoracleを用意し、各組み合わせを3回以上実行する。
- 合否、トークン、時間（再接続を除く）、範囲外の変更、再試行を記録し、[判定規則](../../evals/plan-instruction-depth.md)に従ってモデルごとの既定の指示を決める。
