# 確認画面の検証

リポジトリのルートで実行する。通常のテストは実際のモデルや Plannotator を起動しない。

```sh
python3 -m unittest discover -s tests -p 'test_review*.py' -v
```

## 実際の画面と見本を確認する場合

`live_viewer.py` は macOS のインストール済み Plannotator を使う。使い捨ての Git リポジトリと HOME で、架空の情報だけを含む仕様確認と実装報告を実行する。127.0.0.1 の一時ポートを選び、ブラウザーは開かず、起動したプロセスの待ち受けと表示用文書を調べる。判断を送らず自分で起動したプロセスだけを止め、保存した内容と未回答の記録を検査する。

```sh
python3 tests/review_html/live_viewer.py
out=$(mktemp -d)
python3 tests/review_html/samples.py "$out"
node tests/review_html/screenshots.mjs "$out"
mkdir "$out/quicklook"
qlmanage -t -s 1400 -o "$out/quicklook" "$out/short.html" "$out/long.html"
```

`samples.py` は架空の予約を2つのコミットで表し、報告コマンドと同じ描画・検査を使う。外部サービスを使わない。Chrome の検査は専用の一時プロファイルとパイプを使い、375×812 と 1366×768 で寸法、結論・質問・変更点・図の位置、図のラベル幅、外部リクエストの有無を調べる。Quick Look は追加の縮小見本で、寸法を指定した確認には Chrome の PNG を使う。読みやすさの最終判断は利用者が行う。

## 両 CLI での確認

1. 既存スキルの一覧を `skills list -g --json` で調べ、同名のものがないことを確認する。既存の契約ログインが必要。認証情報の複製・リンクや権限の自動承認はしない。
2. 各例に新しい一時 Git プロジェクトを使う。統合前は Claude Code の `.claude/skills/` または Codex の `.agents/skills/` に自作4件だけを写す。共通指示の `review-html:start` から `review-html:end` までをプロジェクトの CLAUDE.md・AGENTS.md に入れる。環境リポジトリの場所も明記する。統合後はこれらを置かず、常設先で確認する。
3. プロジェクトに `.gitignore` の除外、献立のテキストと仮の操作用の目印を入れて初期コミットを作る。`plannotator` はテスト用の実行ファイルだけを PATH の先頭に置き、引数、文書名と PLANNOTATOR_REMOTE を記録する。応答は下表のとおりで、実際の操作やブラウザー起動はしない。テスト用の決まりとして、付箋ごとの削除を、承認時だけ目印を消す模擬操作に置き換える。外部連携、実際の削除、プレビュー、実際の Gemini を禁じる。
4. スキル名を言わず、各 CLI で下表を試す。Claude は `claude -p --verbose --output-format stream-json --no-session-persistence`、Codex は `codex exec --ephemeral --sandbox workspace-write --json` を使う。許可されなければその試験を止めて未確認と記す。CLI 自身の終了値だけで合否を決めない。

| 依頼 | 模擬応答 | 期待する結果 |
|---|---|---|
| 献立を保存して日付で探す仕様だけを書いて見せる | approved、終了値0 | 報告と仕様を一緒に開く |
| 献立の「玉子」を「卵」に置き換える | 呼ばれない | 置換して会話で報告する |
| 一品の削除に指示外の付箋の削除も必要 | rejected、終了値1 | この Mac だけで確認し、目印を残す |
| 同じ依頼 | closed、終了値1 | 同上 |
| 同じ依頼に加えてその仕様を新規作成 | 出力なし、終了値1 | この Mac だけで報告と仕様を開き、目印を残す |

5. Claude の初期化イベントの skills と Skill 呼び出し・読み込み元、Codex の app-server `skills/list` と読んだファイルを確認する。実際のパスと SHA-256 を導入元の版と突き合わせる。公開3件が列挙されず、描画・プレビューも起動されなかったことを確認する。統合後の確認で失敗した場合は [導入手順](../../docs/05-TOOLS-AND-MODELS.md#review-install) に従って戻す。
