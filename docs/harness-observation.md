# ローカルハーネスの棚卸し

`python -m controlplane.harnesses` は、起動元の絶対パスの `PATH` にある `claude`、`codex`、`agy` を確認し、JSONを返す。最初に見つかった実行可能ファイルを採用し、npmの対応するパッケージマニフェスト、mise・Homebrew・Claude Code・Codexのインストール先に版があれば、その根拠とともに返す。対応する版情報が見つからない場合は `version: null` となる。[Claude Code の配布方式](https://code.claude.com/docs/en/setup#install-with-npm)・[Codex の npm マニフェスト](https://github.com/openai/codex/blob/main/codex-cli/package.json)

`origin` は観測経路、`observed_at` は観測時刻、`generation` は観測した実行ファイルの属性と版情報から計算したスナップショットID。応答にローカルのファイル名や利用者名は含めない。`not_found` は、そのサービスの検索範囲に対応する実行可能ファイルが見つからなかったことを表す。

観測はインストール情報の読取りだけで完結し、各ハーネスの動作、設定の有効化、選択モデル、子プロセスへの制約の適用は `unverified` として報告する。

`python -m controlplane` には、このほか `inventory`（ハーネスとmiseの要求をまとめて表示）、`runtimes`（miseが解決した版）、`products`（過去に評価した技術製品の採否と条件）がある。いずれも読み取りだけで、設定や状態を変えない。

2026-12-15に、旧Butler環境向けの機能（プロジェクトのモデル設定、世代カタログ、実行記録の照合、Paperclipアダプター、本人承認ジョブ）と、OpenCode・Hermesの検出を削除した。Paperclipの評価結果は [qualification/paperclip.md](qualification/paperclip.md) と `products.json` に残している。
