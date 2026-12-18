# Evaluation

実行を強制するハーネスではない。試験計画は [docs/06-EVOLUTION.md](../docs/06-EVOLUTION.md)。`cases/` は固定の小規模テストセット、`run-record.template.json` は記録のひな形。

1. 比較したい軸を1つ選び、同じ入力（commit、ユーザー要求、fixture）と受入条件を固定する。各armを新規の隔離された作業コピー・新規sessionで実施。
2. 事前に `input_sha256` と `acceptance_sha256` を記録（同一内容をバイト単位でハッシュ、例 `python -c "import hashlib,pathlib; print(hashlib.sha256(pathlib.Path('task.md').read_bytes()).hexdigest())"`）。複数ファイルなら固定したmanifestをハッシュ。実際の全環境のバージョンを記録する。複数差分をセットで評価する場合は1つの軸のbundleとして明記し、個別効果とは扱わない。
3. 結果をテンプレートから `evals/local-results/` に記録。各criterionに具体的な証拠（失敗/未検証の理由も可）。サブスクと安全制御の確認ができないrunは合格扱いしない。
4. `python scripts/evaluate.py evals/local-results/baseline-01.json evals/local-results/candidate-01.json`。比較対象の全記録を引数に渡せる。`mise run eval:compare -- <files>` でも可。出力は記述統計のみ。負の差は候補が小さいことを示す。異なるトークナイザーの比較や異なるサブスク枠の足し合わせはしない。
5. 少なくとも3ペアの小規模pilot、別の未使用タスク、観測された回帰・コスト・メンテナンス負担を人間が確認。単一成功で採用しない。テンプレートの値は未検証なので置換が必要。

生ログに機密がある場合は許可された場所に保持し、Globalへは集計値と再現可能な一般知見だけ。評価の合格は自動マージや本番構成変更の許可ではない。

## Codex で各条件を3回ずつ実行する

[比較計画](plan-instruction-depth.md)に従い、[一覧](runner/codex_matrix.txt)の全組み合わせで利用枠と承認を確認した場合だけ、リポジトリのルートで次を実行する。現在の一覧では9組×2条件×3回で54試行になる。

```zsh
CASE=retry-trace MATRIX_OUT="$(mktemp -d)" zsh evals/runner/codex_matrix.sh
```

開始時に出力先を表示する。`CASE` の既定は `coding-regression`。順序は最小→手順付き、手順付き→最小、最小→手順付きとする。`results.tsv` の `reconnects` はログで `Reconnecting...` を含む行数を示す。拒否や枠不足では停止する。CLI が異常終了すると記録後に停止する。採点表と oracle は作業領域外に置き、回答と操作範囲は別途確認する。

## エージェント間の受け渡し文を比べる

親→子の委譲文と子の報告に caveman 風の簡潔指示を足す条件と足さない条件を、同じ課題で対にして比べる。手順・見込み・判定は [plan-handoff-caveman.md](plan-handoff-caveman.md)。実行器は [runner/handoff_matrix.py](runner/handoff_matrix.py)、集計は [runner/handoff_summary.py](runner/handoff_summary.py)。
