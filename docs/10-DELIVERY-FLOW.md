# 依頼から実装までの進め方（合意ループと監督つき実装）

小さな修正以外の実装依頼は、この流れで進める（[図解](10-DELIVERY-FLOW.html)）。仕様の合意までは Claude Opus 5.5（以下、監督）がまとめ役になる。実装は Orca worker が担当し（既定は GPT-6.3 Astra Max。監督が難度や使える検証手段に合わせて別のモデル・Effortを選んでよく、その理由を `supervision.md` に書く）、監督は実装中も定期的に確認して、続けさせるか、直させるか、止めるかを決める。小さな修正（1〜2ファイルで、受入条件が自明なもの）はこの流れを使わず、[09-SUPERVISION](09-SUPERVISION.md) の検査だけで進める。

```
依頼 → ①要件化と利用者確認（承認まで繰り返す）
     → ②コールドリード → 監督が対応を決める → 利用者確認（三者合意まで繰り返す）
     → ③実装（既定 Astra Max）＋監督の定期確認（継続／軌道修正／停止）
     → ④受入（不合格なら差し戻し）→ 統合
```

以下、`$ENV` は `~/AI/self-evolving-agent-environment` を指す。

<!-- review-html:start -->
### Plannotator を開く条件

仕様を見せる前、確認や完了報告を準備するとき、取り消しにくい操作の前は、名前を指定されなくても **review-html** を使う。そこから使う run-diff-report、gemini-rewrite-ja、gemini-intent-check もこの用途に限って許可する。他の任意スキルの制約は変えない。次の順で最初に当てはまるものを選ぶ。1〜5 が 6〜7 に優先し、迷ったら開く。

1. 開く。利用者に見せる仕様の新規作成・変更（仕様だけの依頼も含む）、またはコールドリード後に仕様を変えず指摘の見送りを確認するとき。
2. 開く。公開、削除、課金、権限、認証、本番設定など取り消しにくい操作の前で、対象か影響が指示から読み取れる範囲を超えるとき。
3. 開く。指示と異なる結果、または指示にない目的・範囲・受入条件・利用者から見える動作の変更があるとき。
4. 開く。選択で結果が大きく変わり、利用者に決めてほしいとき。
5. 開く。完了報告で受入条件が未達、または想定外のことがあったとき。
6. 開かない。指示どおりに実施し、名前・書き方・手順など任された細部だけを選んだとき。
7. 開かない。合否が明らかな1〜2ファイルの小さな修正や途中経過。

承認の決まりは変えない。開かないときは会話で短く報告し、許可された範囲で進む。取り消しにくい操作の承認を受ける画面は、他の条件が先に当てはまっても 127.0.0.1 だけで開く。却下、閉じた画面、未回答、起動失敗を承認とみなさず、必要な承認がなければ操作を止める。確認には検査済みの HTML を annotate で開く。加工前の差分を開かない。
<!-- review-html:end -->

例として、指定された1ファイルだけの削除は6で、別のファイルの削除も必要になれば2、小さな修正が失敗したら5になる。明示の指示があっても従来必要だった承認は省かない。完了報告は④でも同じ順で判定する。

## 置き場所

作業ごとに、対象プロジェクトの `specs/<slug>/` へ次のファイルを置く。承認済みの意図は従来どおり `intents/<slug>.md` に置く。

| ファイル | 中身 |
|---|---|
| `spec.html` | 実装できる形の仕様（[ひな形](../templates/flow/spec.html)）。目的（依頼の原文を引用）、全体像の図、受入条件、制約、範囲、危険、未決事項。外部の読み込みもスクリプトもない1ファイルで、図はSVGで埋め込む。正本はこの1つで、Markdown版は作らない |
| `agreement.md` | 各回の結果、指摘ごとの扱い（採用・見送りとその理由）、合意した版（[ひな形](../templates/flow/agreement.md)） |
| `review-<n>.json` | 利用者の確認結果（Plannotator の出力） |
| `coldread-<n>.md` | n 回目のコールドリードの指摘 |
| `supervision.md` | 実装中の記録。base のコミット、dispatch ID、作業場所、定期確認ごとの判断と理由 |

## ① 要件化と利用者確認

1. 監督が依頼を要件にまとめ、`spec.html` を書く。必須の制約と、提案にすぎない方法を分ける。分からない点は、推測で埋めずに未決事項として書く。図は、確かめやすくなる所に入れる（全体像、画面の配置、データの流れ、状態の移り変わり、やり取りの順序）。1つの問いに1つの図を基本にし、変える部分と変えない部分を区別する。
2. Plannotator で利用者に見せる。2 回目以降は `agreement.md` も一緒に開き、指摘をどう扱ったかを利用者が確かめられるようにする。
   ```
   plannotator annotate specs/<slug>/spec.html specs/<slug>/agreement.md --gate --json --require-approval \
     --result-file specs/<slug>/review-<n>.json
   ```
   Orca の端末やチャット型タブでは、`$ENV/scripts/run-notify --detach --title 仕様の確認 -- plannotator annotate …` で起動して手番を終える。承認されれば `ok: true`、コメント付きで返されれば `ok: false` の通知で監督が再開する（`--require-approval` は承認以外で終了値 1 を返す）。判定は通知ではなく結果の JSON で行う。Claude Code の通常のセッションでは、Bash のバックグラウンド実行の完了通知を使ってもよい。
   既定で LAN に公開する（2026-12-15 に利用者が決定）。`~/.zshenv` で `PLANNOTATOR_REMOTE=1` と `PLANNOTATOR_PORT=19432-19441` を設定している。画面は `http://<MacのIP>:19432/` で開く（表示される URL は localhost のままなので、IP に読み替える）。待ち受けは 0.0.0.0 でログインもないため、同じネットワークの誰でも閲覧と承認ができる。画面は承認かコメントで閉じる。外に出したくない回は `PLANNOTATOR_REMOTE=0` を付け、tailnet にだけ https で出したいときは `--tailscale` を付ける（Tailscale が起動している必要がある）。
   外部への送信は既定ですべて止めている（2026-12-16 に利用者が決定）。`~/.zshenv` と `~/.plannotator/config.json` の両方で、共有リンクと短縮リンクのアップロード（`PLANNOTATOR_SHARE=disabled`。共有先と短縮リンクの送り先も閉じたローカルのポートに向けて二重に止める）、Ask AI などの AI 機能（`PLANNOTATOR_AI=disabled`）、Jina による URL 変換、更新確認と自動更新、git の remote 確認、パッケージ照会、匿名 ping と利用統計（`NO_ANON_PING`、`DO_NOT_TRACK`）を止めている。共有がどうしても必要になったら、公式の共有ポータルと暗号化ペーストを自分で立てられる（非推奨の機能。認証はなく、HTTPS と接続制限は自前で用意する）。
3. コメントを反映して出し直し、承認されるまで繰り返す。利用者による確認（Plannotator）の回数に上限は設けない（2026-12-15 に利用者が決定）。

## ② コールドリードと三者合意

1. 承認された版を、文脈を持たない新しいセッション（既定は Astra Max）に読ませる（[依頼文のひな形](../templates/flow/coldread.md)）。渡すのは仕様と意図だけで、リポジトリは読み取り専用で探索させる。過去の指摘や監督の判断は渡さず、毎回独立に評価させる。
   ```
   $ENV/scripts/run-notify --detach --title コールドリード -- codex exec --ephemeral -p review -m gpt-6.3-astra \
     -c 'model_reasoning_effort="<選んだEffort。既定 max>"' --json -o <一時フォルダ>/coldread.md "<ひな形を埋めた依頼文>"
   ```
   結果を `coldread-<n>.md` として保存する。
2. 監督が指摘を前回までの記録と照らし合わせ、指摘ごとに採用（spec を直す）か見送り（理由を書く）かを決めて、`agreement.md` に記録する。
3. 毎回、①の 2 の方法で利用者に確認してもらう。spec を変えていない回でも、見送りの判断を利用者が確かめる。
4. 次の 3 つが同じ版（`spec.html` の sha256）にそろったら合意とし、実装に進む。
   - 利用者の承認：その版と、そこまでの対応を記録した `agreement.md` に対するもの
   - その版に対するコールドリードの結果が `blocking: none`
   - 監督が、未解決の問題はないと記録したこと

   `should` と `note` の指摘は合意を妨げない。ただし、それぞれの扱いは記録して利用者に見せる。
5. 監督と利用者が見送った指摘が、次の回でも根拠を変えずに blocking として出てきたら、それ以上の繰り返しを止める。そして、争点と選択肢を利用者に示して判断を仰ぐ。コールドリードを 3 回行っても合意できないときも同じようにする。この上限は AI によるレビュー（コールドリード）の回数だけに数え、利用者の Plannotator での確認には上限を設けない。利用者の判断のあとも、Plannotator での確認は承認されるまで何度でも繰り返す。

合意した版の `spec.html` と `agreement.md` を、プロジェクトの main にコミットする。このコミットを base とする。

## ③ 実装と監督

**依頼**　合意した `spec.html` のパスと sha256、[作業の取り決め](../templates/flow/worker-protocol.md) を書いた依頼文を作り、Orca worker（既定は Astra Max）に渡す。合意した `spec.html` そのものは書き換えない。
```
orca orchestration worker-start --environment local --repo path:<プロジェクト> --worktree new-top-level --base-branch main \
  --agent codex --model <選んだモデル。既定 gpt-6.3-astra> --effort <選んだEffort。既定 max> --task-title "<日本語の作業名>" --spec-file <spec＋取り決め> --timeout-ms <余裕のある上限>
```
返ってきた dispatch ID と task ID、worktree、base を `supervision.md` に書く。worker 用の worktree は、Orca が委譲のために作るものとして認められている（全体指示の Worktree handoff）。

**Astra の子エージェント**　Astra は、自分の判断で作業の一部を子に任せてよい。子は親の権限と承認の設定をそのまま継ぐ。定義ファイルでは権限を変えられないので（[公式](https://learn.chatgpt.com/docs/agent-configuration/subagents)：「A custom agent file can't replace those settings」）、表の「読み取り専用」は指示文による約束にとどまる。本当に書き込みを禁じたい確認は、別プロセスの `codex exec -p review` で行う。使える定義は `~/.codex/agents/` にある（リポジトリの[写し](../config/native/codex-agents/)）。

| 定義 | モデル | 用途 |
|---|---|---|
| `scout` | 6.2 Sol Low | 探索、ログやテスト失敗の切り分け（読み取り専用） |
| `routine-check` | 6.2 Sol Low | 判定基準が明確な事実を多数集める（読み取り専用） |
| `unit-implementer` | 6.2 Sol Medium | 仕様が明確な実装単位、テストの追加、同じ形の変更 |
| `visual-docs` | 6.1 Terra Medium | 画面の見た目と文言、利用者向けの説明 |
| `hard-unit` | 6.3 Astra High | 独立しているが難しい実装単位 |
| `goal-review` | 6.3 Astra High | 一部分を受入条件に照らす独立した確認（読み取り専用） |

- 判断と統合は親が持つ。並行して書く子には、重ならないファイルを割り当て、コミットは親だけが行う。
- 同時に動かす子は 4 つまで（上限で、目安ではない）。
- 任せるかどうかは、指示を書く手間、統合と確認の手間、やり直しの可能性を含めた総費用で判断する。
- 6.1 Sol の定義は置いていない。使う価値が確認できたら追加する。

**定期確認**　監督は worker を起動したら、自分を起こすタイマーを仕掛けて手番を終える。
```
$ENV/scripts/run-notify --detach --title "監視 <dispatch id>" -- sleep <秒>
```
タイマーで起きたら、1 回の要約で状態を見る。
```
python3 $ENV/scripts/supervise/checkpoint.py --worktree <workerのworktree> --base <base> --dispatch <dispatch id> \
  --allow '<許可パス>' … [--test '<テストコマンド>']
```
出力は次のとおり。終了値が 1 のときは、worker が観測できなかったか、テストが失敗している。

- worker の状態と、人の回答待ちかどうか
- 出力の末尾
- base からのコミット（メッセージに受入条件の番号が入る）
- 未コミットを含めた差分の量
- 範囲外や新規のファイル
- テストの改ざんの兆候
- テストの終了値

この要約と、直近で最も重要なコミットの差分を 1 つ読んで、次の観点で判断する。兆候がなくても、差分の抜き取りは毎回行う。

- 目標からずれていないか（受入条件と関係のない作業をしていないか）
- 全体ができていないのに細部に時間を使っていないか（受入条件ごとの進み具合を、コミットと出力から見る）
- 実装が仕様と食い違っていないか
- 頼んでいない機能を作っていないか
- 他の場所でエラーやテストの失敗が起きていないか

| 判断 | すること |
|---|---|
| 継続 | 次のタイマーを仕掛ける。間隔は、最初が 10 分、問題がなければ 20〜30 分、直させた直後は 10 分 |
| 軌道修正（仕様の範囲内） | `orca orchestration send --to dispatch:<id> --type handoff --subject … --body …` で送り、着手したことを返信させる。作業中の worker には、次にツールを呼ぶ区切りで手番に割り込んで届く（2026-12-15 に確認。Codex では `--interrupt` が使えず、通常の配送になる）。次の確認で返信と差分を確かめ、従っていなければ停止する |
| 停止 | `orca orchestration worker-stop --dispatch <id>` で止める。結果が `stop_unknown` のときは、`worker-show` で止まったことを確かめるまで次を起動しない。同じ仕様でやり直すときは `worker-start --task <task id> --retry-of <dispatch id> --agent codex --model <モデル> --effort <Effort>`（前回と変えるときは理由を `supervision.md` に書く） で、同じ worktree で再開させる（`--repo` と `--base-branch` は付けない）。修正の指示は、再開後に handoff で送る |
| 仕様の変更が必要 | 止めてから、②に戻って合意をやり直す。合意した版を監督だけで変えることはしない |

判断と理由は 1 行ずつ `supervision.md` に書く。

- worker からの質問（`ask`）や完了報告でも監督は起きる。その場合も、手元の記録と `orca orchestration worker-list` を照らし合わせて状態を確かめる。
- 古いタイマーが後から鳴っても、確認を 1 回余分に行うだけで害はない。タイトルの dispatch ID で、どの worker の確認かを区別する。
- タイマーは、この worker の作業中だけ仕掛ける。完了したら仕掛けない。

## ④ 受入と統合

1. 完了報告が届いたら、報告時点の HEAD を固定して検査する。
   - [09-SUPERVISION](09-SUPERVISION.md) の検査（tripwires、claims、fail_first、未公開の確認）
   - 実データでの確認
   - Orca の `succeeded` は「作業を終えた」という意味にすぎず、合格を意味しない。
2. 不合格なら、根拠を添えて同じ dispatch に handoff で差し戻す。終わった worker に送ると、続きの依頼として再開する。修正後に同じ検査をやり直す。
3. 危険度が費用を上回るときだけ、変更範囲に限った独立レビューを行い、[レビュー台帳](../wiki/verification/review-ledger.md)に記録する。
4. 合格した HEAD だけを統合し、ブランチと worktree を片付ける。

## 図の描き方と Excalidraw

既定は、監督が SVG を直接 `spec.html` に埋め込む方法である。外部のコードもサービスも使わず、版管理で差分が読め、Plannotator の HTML 表示（既定で生の HTML を描画する）でそのまま見られる。

Excalidraw（手書き風の図。`.excalidraw` は JSON のファイル）は候補として検討し、まだ導入していない（`config/candidates.json` の `excalidraw-diagrams`）。

- 公式の MCP サーバーは外部（mcp.excalidraw.com）で動くので、非公開の仕様を送ることになる。また、Claude Code の端末には図を表示しない。
- 手元で動くコミュニティ製の MCP サーバーや SVG 変換ツールは、`npx` で外部のパッケージを入れる必要がある。
- いずれも導入には利用者の承認が要る。図を利用者が手で直したい場面が増えたら、手元で動くものを試して比べる。

## Claude が使えないとき

監督は Opus が既定である。Claude の利用上限などで続けられないときは、新しい工程に進まず、状況を利用者に伝える。利用者が Codex から指示した場合に限り、Codex の別セッション（既定は Astra Max）が監督を代わる。そのときは `specs/<slug>/` の記録（`supervision.md` の dispatch ID と base）を引き継ぐ。コールドリードには、監督役とは別の新しいセッションを毎回使う。

## 確認したこと（2026-12-15）

[記録](../wiki/verification/2026-12-15-delivery-flow.md)。

- Orca の通常のメッセージは、作業中の Codex worker にツール呼び出しの区切りで届いた。worker は `sleep 600` を止めて報告した。
- Astra は、`fork_turns` を none にすると、定義した子エージェントを起動できた。記録上のモデルは、scout が 6.2 Sol Low、visual-docs が 6.1 Terra だった。
- `run-notify` の完了通知で、Claude と Codex のどちらが監督の場合も、自動で再開できた。
- 止めた worker は `--task` と `--retry-of` を指定すると、同じタスク・同じ作業場所で再開した。前回作ったファイルを引き継ぎ、handoff で送った軌道修正に返信してから従った。
- この設計自体を Astra Max にコールドリードさせた。blocking 6 件、should 10 件、note 2 件の指摘があり、すべて採用か、理由を付けて見送った。

## 限界

- 子エージェントの「読み取り専用」は、指示文による約束にとどまる。全権限の worker の下では、子も全権限（danger-full-access）で動いた（2026-12-15、セッション記録で確認）。子による書き込みは、`checkpoint.py` の差分に表れる。
- `checkpoint.py` は、要約を作るたびに `git stash create` で未参照のコミットオブジェクトを作る。作業ファイルやインデックスは変えず、オブジェクトは Git の掃除で消える。テストは動いている worktree で実行するので、実行中に内容が変わることがある。受入では報告時点の HEAD を固定して検査する。
