# Specs

小さな修正以外の実装は、作業ごとに `specs/<slug>/` を作って進める。進め方は環境リポジトリの `docs/10-DELIVERY-FLOW.md` にある（場所は `.agent-env/local.json` の `environment_root`）。

| ファイル | 中身 |
|---|---|
| `spec.html` | 仕様の正本。図をSVGで埋め込んだ1ファイル（ひな形は環境リポジトリの `templates/flow/spec.html`） |
| `agreement.md` | 利用者・コールドリード・監督の合意の記録 |
| `review-<n>.json` | Plannotatorでの利用者の確認結果 |
| `coldread-<n>.md` | n回目のコールドリードの指摘 |
| `supervision.md` | 実装中の定期確認の記録 |

合意した版の `spec.html` は書き換えない。仕様を変えるときは合意をやり直す。
