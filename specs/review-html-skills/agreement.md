# Agreement record: 確認画面の出し方と、見やすいHTMLを作るスキル

Spec: `specs/review-html-skills/spec.html` · Intent: `specs/review-html-skills/intent.md`

Implementation starts only when one revision of the spec has all three:
the user's approval (of the spec and of this record), a cold read with `blocking: none`, and the supervisor's agreement.
Cold readers never see this record; the supervisor matches their findings against it.
Only cold reads are capped (3 rounds, then the user decides); the user's Plannotator reviews have no limit and repeat until approved.

## Rounds

| Round | Spec revision (sha256, 12) | Who | Result | Findings and how they were handled |
|---|---|---|---|---|
| 1 | 536187c50e0c | user (Plannotator) | approved (review-1.json) | No comments; Q1–Q4 take the proposed answers |
| 1 | 536187c50e0c | cold read (Astra Max, 4m45s) | blocking 7, should 7, note 1 | All 15 adopted in revision 2 (see below) |
| 1 | 536187c50e0c | supervisor (Opus) | open issues | Revised to revision 2 |
| 2 | 5742bcc6a01e | user (Plannotator) | approved (review-2.json) | Spec and the round-1 dispositions approved without comment |

## Round 1 cold read: how each finding was handled（第2版で全件採用）

| ID | 重さ | 指摘（要約） | 対応 |
|---|---|---|---|
| C1 | 重大 | Gemini の呼び出しが、渡す範囲の線引きを守れない | 空の一時フォルダで隔離して起動。目印のファイルと偽の秘密情報で試験（AC10）。確かめられなければ送らない |
| C2 | 重大 | Skills CLI のグローバルの置き場とロックファイルが範囲外。`skills list` は `-g` が要る | グローバルへの導入は統合後に監督が行い、その場所を明記。確認は `skills list -g`（AC3） |
| C3 | 重大 | 出す・出さないの条件が重なり、優先順がない | 順番つきの表にし、出す条件を優先。重なる例10件以上で試験（AC2） |
| C4 | 重大 | 「任意のスキルは明示されたときだけ」の共通指示と、公式スキルのモデル起動禁止で、自動で使われない | review-html を共通指示で自動利用として許可。公開スキルは参考資料として読む。名前を出さない依頼で試験（AC4） |
| C5 | 重大 | 公開スキルの描画処理が Web フォントや JavaScript を差し込み、プレビューも開く | 描画処理・プレビュー・CDN の型は使わない。ブラウザーで開く前に検査（AC5） |
| C6 | 重大 | 図では毎回 Gemini を通しており、依頼と Q3 の範囲を超える | Gemini は長すぎるときだけ。仕様には使わない |
| C7 | 重大 | 「前回の報告」「全差分」の比べる相手が未定義 | 報告記録を残し、その版・コミットと比べる。HTML 同士は比べない。3回連続の試験（AC6） |
| C8 | 中 | 差し戻し先が Gemini になっている。3回失敗後が未定義 | 書き手が意味を確かめて書き直す。3回で通らなければ指摘を添えて出す。あいまいな文の試験も追加（AC11） |
| C9 | 中 | 長さの数え方と、境目で切り替わる試験がない | 数え方を定義し、境目を試験（AC8） |
| C10 | 中 | 保護語が同じでも事実が変わりうる。humanizer-ja が体験談の追加を勧める | 書き手が関係・否定・条件を確認。体験談・意見・根拠のない主張の追加を禁止 |
| C11 | 中 | 報告の保存と差分に秘密情報が入る危険、HTML の記述が実行される危険 | 差分は文字として表示し秘密情報を検査、該当回は LAN に出さない（AC7） |
| C12 | 中 | 見やすさそのものを確かめる条件がない | 見本で最初の画面に結論と決めてほしいことがあるかを確かめ、最後に利用者が判断（AC12） |
| C13 | 中 | Gemini が使えない・枠切れのときの扱いと、契約の確認がない | 使う前にモデルを確認。失敗時は Gemini を飛ばして「未実施」と書く。有料に切り替えない |
| C14 | 中 | worker の一時作業場所へのリンクが統合後に切れる | 常設の入れ先は main のチェックアウトを指す。導入は統合後に監督が行う |
| C15 | 軽 | Q1〜Q4 が未決のまま見える。意図への参照がない | 決定済みとして表示し、意図のファイルを参照 |
| 2 | 5742bcc6a01e | cold read (Astra Max) | blocking 5, should 7 | All 12 adopted in revision 3 (see below) |
| 2 | 5742bcc6a01e | supervisor (Opus) | open issues | Revised to revision 3; one new decision for the user (Q5) |
| 3 | 1bbea9c3b338 | user (Plannotator) | approved (review-3.json) | Q5 decided as recommended: OSS skills as reference copies only |
| 3 | 1bbea9c3b338 | cold read (Astra Max) | blocking 3, should 6 | All 9 adopted in revision 4 (see below); cap reached |
| 3 | 1bbea9c3b338 | supervisor (Opus) | open issues | Revised to revision 4; no dispute with the cold read; asks the user how to proceed (Q6) |
| 4 | e2dad7cdde67 | user (Plannotator) | approved by comment (review-4.json: 「第4案を承認する」) | Q6 = (a): proceed to implementation without a 4th cold read |
| 4 | e2dad7cdde67 | supervisor (Opus) | agreed | No open issues. Cold-read cap reached; per docs/10 ②5 the user decided to proceed, so the round-3 cold read on 1bbea9c3b338 stands in for `blocking: none` on this revision |

## Round 2 cold read: how each finding was handled（第3版で全件採用）

| ID | 重さ | 指摘（要約） | 対応 |
|---|---|---|---|
| C1 | 重大 | 版の sha256 だけでは前回の仕様を復元できない。承認されたかの記録もない | 比べた版の写しを非公開で保存し、両端と承認状態を記録。下書きの連続・変更なし・却下・実装への移行を試験（AC6） |
| C2 | 重大 | 目印を Gemini が言わなかっただけでも隔離試験が通ってしまう。自動で読み込まれる指示も未確認 | 読めるべき目印（一時フォルダ）と読めないべき目印（プロジェクト）の両方で確かめ、自動読み込みと過去の会話も確認。どれか不明なら送らない（AC10） |
| C3 | 重大 | 要約だけでは造語を見つけられない。要約が偶然合うこともある | 「要約」と「造語の一覧」を別々に出させ、別々に試験。流れは偽の Gemini で試験し、実地の観察は別に記録（AC11） |
| C4 | 重大 | 仕様だけを頼まれた場合に、確認が出ない | 条件1を、あなたに見せる仕様すべてに広げた（AC2・AC13） |
| C5 | 重大 | 統合後に入れる手順と、統合前に受け入れる決まりが循環している | 統合前は一時的な設定場所で確認し、統合後に本番へ入れて確認し直す。失敗時は戻す |
| C6 | 中 | 秘密情報以外の送ってはいけないもの（ファイルの引用、個人情報）の検査がない | 送る直前の中身を毎回検査し、各種類の偽の例で試験（AC10） |
| C7 | 中 | 伏せる処理と、この Mac だけで開く処理の確認がない | 実際に確認画面を起動して、すべての表示物・保存物で試験（AC7） |
| C8 | 中 | 取り消しにくい操作の承認の扱い（却下・閉じた・未回答）が未定義 | 承認の決まりは変えないと明記。却下・閉じた・未回答は承認ではない。承認はこの Mac だけで開く画面で受ける |
| C9 | 中 | 公開スキルが単独で呼ばれ、描画やプレビューが動く道が残る | 公開スキルは CLI から見えない参考資料の写しにする案（Q5、利用者の判断待ち） |
| C10 | 中 | 契約内利用の確認と、Gemini が使えないときの受け入れの扱いがない | 実地試験の前に契約を確認。確かめられなければ「未確認」として記録 |
| C11 | 中 | 数え方の細部と、境目の試験の組み方 | 節の決め方と入れ子の数え方を定義し、全体と節の境目を別々に試験（AC8） |
| C12 | 中 | 読みやすさそのものの確認が弱い。画面の高さが未定義 | 375×812 と 1366×768 に固定し、最後にあなたが結論・決めてほしいこと・主な変更点・図の読みやすさ・余計な用語を判断（AC12） |

## Round 3 cold read: how each finding was handled（第4版で全件採用・上限到達）

| ID | 重さ | 指摘（要約） | 対応 |
|---|---|---|---|
| C1 | 重大 | 却下があると「前回からの変更」の比べる相手がずれる（承認A→却下B→Aに戻したC で変更なしと出る） | 比べる相手を「前回見せた版」に統一し、最後に承認された版との違いは別の欄に。場面ごとの表を追加（AC6） |
| C2 | 重大 | 記号のない普通の日本語の抜粋は、文字の検査では報告の文章と見分けられない | Gemini に渡す文章は書き手が書いた欄だけから作り、差分・引用・コードの欄は出どころで除く。文字の検査は二重の守りに（AC10） |
| C3 | 重大 | 仕様の本体と、確認用の表示が分かれておらず、承認した版が曖昧になる | 承認の対象は spec.html の sha256。報告は別ファイルにし、比べる対象から除く。受け渡しのたびに sha256 の一致を確認（AC6） |
| C4 | 中 | 自動で読み込まれる指示がないことを確かめる方法がない | 一時フォルダと親に目印入りのルールを置いて試験。グローバルのルールは書き換えず sha256 を記録。結果を3種類に分けて記録（AC10） |
| C5 | 中 | 両 CLI が実際に確認画面を出すか、却下のあと止まるかを観察していない | 名前を出さない依頼を両 CLI で実際に動かし、起動・待ち受けの場所・模擬操作の不実行を観察（AC2） |
| C6 | 中 | Codex の入れ先 `~/.codex/skills` が docs/05 の対応表（`~/.agents/skills`）と違う。Skills CLI の方針との関係が未整理 | `~/.agents/skills` に修正。可能なら Skills CLI で入れ、無理ならリンクにして理由を docs/05 に。読み込まれた場所と版を確認（AC4） |
| C7 | 中 | 報告記録と写しが git の対象外になっていない | `.gitignore` に追加し、本人だけの権限に。書く前に確認し、だめなら止まる（AC6、必須の制約） |
| C8 | 中 | 3回で通らないとき、意味が変わった書き直しを出してしまう恐れ | 意味が変わった・確かめられない書き直しは捨て、最後に事実を確かめた文章に戻す（AC9） |
| C9 | 中 | 公開スキルを実際に使ったかを確かめる条件がない | 見本ごとに、使った型と前後の具体例を作業記録に残す（AC3） |

Spot-checked evidence: docs/05-TOOLS-AND-MODELS.md 配布先表 (Codex global `~/.agents/skills`), docs/context-cache-and-lazy-loading.md:79 (global/parent rules), docs/10-DELIVERY-FLOW.md:20 (spec.html is the single canonical file).
