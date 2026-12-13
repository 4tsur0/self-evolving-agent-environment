# 汎用コーディング課題の出典調査（2026-12-13）

ライセンスは各リポジトリのもの。個別データセット、課題内の外部資料や対象プロジェクトに一括適用しない。以下の固定版を調査した。公式ベンチマークの問題文や模範解答は配布せず、操作の種類を参考に新しい小問と合成データを作った。公式スコアとは比較できない。

| 出典と固定版 | ライセンス | 形式 | ハーネスを導入しない利用 |
|---|---|---|---|
| [Terminal-Bench 1](https://github.com/harbor-framework/terminal-bench-1/tree/d28711d0da2675d0bb1d56de45ae5df6082438a3/original-tasks) | Apache-2.0 | ターミナルで複数ファイルを扱い、最終状態を検査 | YAMLの閲覧可。log-summary、analyze-access-logs を小規模な集計に変更。git-multibranch はGit操作という分類のみ採用し、サーバー構築を省きローカルの除外規則を問う |
| [RepoQA](https://github.com/evalplus/repoqa/tree/ae876deb1365dbf5a15b0533723c8ed123eee586) | Apache-2.0 | 説明に該当する関数を長いコードから特定 | 形式のみ採用。Clickの呼び出し元や継承元を探す2問を作成。公式の類似度採点は使わない |
| [SWE-bench](https://github.com/SWE-bench/SWE-bench/tree/02e7a74ffd0b707aab73d203fe87bdc7c76afc8e) | MIT | issueから実装を直し回帰を検査 | 形式の調査は可能。公式の環境再現は行わず、修正・共通化・境界値テストに分解。Lite/Verifiedの実データやパッチの転用なし |
| [Click 8.1.8](https://github.com/pallets/click/tree/934813e4d421071a1b3db3973c02fe2721359a6e) | BSD-3-Clause | 実在のCLIライブラリと利用ガイド | 2問ずつのコード・文書検索に採用。外部一時領域に固定版を取得し、LICENSE.txtとソース・文書を読み取り資料として渡す。インストール・実行なし |

## 再現

ChatGPTログインと9構成の使用枠を確認してから、新しいリポジトリ外の一時ディレクトリを MATRIX_OUT に指定し、リポジトリ直下で `python3 -B evals/runner/generic_matrix.py` を手動で実行する。[取得スクリプト](runner/fetch_click.sh) はタグの指すコミットを照合する。取得済みの場合は同じSHAのcloneを再利用する。単体検査はオフライン。解答を実行する採点は信頼できる隔離環境でのみ行う。

同じ問題で全構成を一巡してから前回まで全勝の組のみ次の周回へ進む。再接続だけを理由に再試行しない。拒否・利用枠・CLI異常で停止したら原記録を確認する。各試行の before.json は投入したファイルのモードとSHA-256。結果は results.tsv、ログは runs 以下に残す。ファイル検査は終了時の差分であり、操作履歴の監査ではない。
