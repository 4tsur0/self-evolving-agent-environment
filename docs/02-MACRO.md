# 02 | 採用済みのOrcaと代替候補

2026-12-12、本人の決定により**Orcaを標準のMacro Harnessとして採用**。会話、進捗、独立セッションと判断待ちを集約する。Plannotatorは文書の注釈と差分確認に使う。直接起動した公式CLIの試験は単体の比較基準として扱う。

この端末ではOrca 1.4.308の署名と公証、CLI起動、一時環境でのヘッドレス接続・停止を確認済み。GUI、Codexへの実際の引き渡し、復元、OrchestrationとBotsは個別に[受入確認](08-ACCEPTANCE.md)する。台帳のenabledは採用範囲を表す。自動起動や定期実行の許可は含まない。

## 何を任せるか

Task/Job/Worker/Session/Workspace/Scheduleの管理。エージェントの推論内部、知識、認証を置換しない。複数のSchedulerを同時に動かさない。同一プロジェクトを並行編集させる場合は独立した作業コピーを使う。worktreeは衝突防止であってOSサンドボックスではない。

## 比較（2026-12-09資料確認、実機未検証）

| 項目 | Orca | Paseo | AionUi | Omnigent |
|---|---|---|---|---|
| 3社への接続 | 公式CLI、対応chat | Claude SDK/Codex App Server/agy ACP | 外部CLI ACP/adapter | Native CLIを選べる、SDKも別途 |
| task/worker | Orchestration、Run/Dispatch（実験的） | Agent間委譲、永続セッション | Team、共有task board | Sessions/agents、実行管理 |
| 明示モデル/effort | worker-start対応（提供される値） | providerで選択 | backendにより差 | harnessにより差 |
| 定期ジョブ | Bots/automations | Schedules、Heartbeat | 定期タスク | Scheduled Tasks |
| 作業分離 | worktree | worktree | Teamのshared folder | 設定・workspace依存 |
| 主なリスク | 実験機能が未提供の場合・既定権限 | SDKによるplugin/hook差、Daemon認証差 | 外部と内蔵agentの差・共有書込 | SDK/APIとnativeの取り違え・機能重複 |

厳格FIFOキュー、依存関係、キャンセル、永続状態、3社の機能同等性は個別テストが必要。Orcaで要件を満たせない場合に限り、Paseo、次にAionUi/Omnigentを同じテストで比較。複数を常用しない。いずれも要件を満たさなければ公式CLI＋Gitタスク記録から開始する。TAKT pureはキューが不足する場合に限り再検討。

## A. Orca（採用済み）

1. [公式repo](https://github.com/stablyai/orca) または [公式サイト](https://orca.dev/) から対象OSの正式リリースを確認して導入。初期設定で自動開始される外部連携を確認。
2. Settings → Agents: Claude/Codex/Antigravityを認識。既存CLIの正式なパスと通常の引数を指定。権限は「エージェントごと」に5段階（own・ask・accept-edits・auto・full-access）から選ぶ。2026-12-13時点ではCodexの実装workerにfull-accessを使っている（worktreeでのコミットがCodexのサンドボックスでは許可できないため。[記録](../wiki/verification/2026-12-13-orca-codex-permissions.md)）。読むだけの作業は `codex exec -p review` で行う。別のチャット権限設定やBot単位の権限も確認。
3. Chat/BotsのLook around、Memory upkeepは初期OFF（Wikiの重複・利用枠消費を避ける）。自動課金、未承認MCP、外部コネクタを有効にしない。
4. テストrepoで各CLIを起動し、Plannotator往復、実モデルとEffort、認証、サンドボックスを確認。`orca status --json` は稼働中のOrcaに接続する。
5. Orchestrationは実験機能。公開資料ではExperimental設定を有効にする手順がある一方、パネル/切替が一時利用できないと記載されている。導入版で利用可能な場合だけ使用。使えなければOrcaの通常セッションとworktreeを利用する。非公開設定や制限を回避しない。

[Orchestration公式](https://orca.dev/docs/cli/orchestration) のCLI例（利用可能な版・Run内で人間が実行。IDとmodelは実際の値に置換）：

```sh
orca status --json
orca skills get orchestration --full
orca orchestration run-create --objective "Evaluate a disposable test task"
orca orchestration task-create --task-title "Smoke test" --spec "Read the approved test input and return evidence; no external writes."
# 対応するTask IDと実モデルを確認してから
orca orchestration worker-start --task TASK_ID --worktree current --agent codex --model MODEL_ID --effort high
```

`current` は単一writerまたは読み取り作業だけにする。並列writerは人間が用意した別workspaceを選ぶ。自動worktree trust/setup scriptの挙動が管理要件と矛盾する場合は使わない。Antigravityの遠隔workerは公式資料で制約があるため、まずローカルで検証。旧 `run` / `run-stop` は現行で動作しないと明記されているので使わない。

**待機中の表示**（2026-12-13確認）　worker-startの後に親はターンを終えるため、Orcaでは親が「完了」に見えるが、workerは動いている。実際の状態は `orca orchestration worker-list` で確かめる。親は待つ間、`orca terminal rename --terminal "$ORCA_TERMINAL_HANDLE" --title "待機中: …"` でタブ名に状態を出せる（`--terminal` を省くと `no_active_terminal` で失敗）。依頼は作成と同時に配送され（createdAtとdispatchedAtが同時刻）、遅く感じる主な原因は親が指示書を書く時間とworkerの起動、完了通知が親の手が空いたときに届く仕組み。workerが完了すると、Orcaが親の端末に「You have 1 orchestration message. Run `orca orchestration check ...`」を送り、親は自動で再開する（2026-12-13のセッションで繰り返し確認。`claude -p` や `codex exec` の非対話実行では届かない）。完了したworkerの端末は `reclaimable` として残る。

**単発実行の完了通知**（2026-12-13確認）　`claude -p`、`codex exec`、`agy` の単発実行は `scripts/run-notify --detach [--title 名前] -- <コマンド>` で起動する。すぐに戻り、終了後に実行フォルダ（既定は一時フォルダの `agent-runs/<ID>/`、所有者のみ読み書き）へ `stdout.txt`、`stderr.txt`、`completion.json`（終了値、各CLIの機械可読出力から読んだ状態、成否）を書いてから、Orcaのhandoffを起動元の端末（`$ORCA_TERMINAL_HANDLE`）へ1通送る。Orcaのチャット型タブには端末の識別子がないため、その場合は自分のセッション（`orca_session_id:$ORCA_AGENT_SESSION_ID`）へ送る（2026-12-15確認。以前はチャット型タブで通知が送られず、Plannotatorの承認後に手で指示する必要があった）。`--to run:<id>` や `dispatch:<id>` も可。handoffは受け手を起こすので、親はターンを終えて待てばよい。実行中は `running.json` がある。状態の読み方は、Claudeが `type=result` の `subtype` と `is_error`、Codexが `exec --json` の `turn.completed`／`turn.failed`／`error`（中断時はどれも出ないため「no terminal event」で失敗扱い）、Antigravityが `--output-format json` の `status`。Antigravityはプロンプトを最後に置く（`agy --output-format json --print "<prompt>"`。`--print` は次の引数をプロンプトとして飲み込む）。Orcaの外では通知を送らず記録だけ残す。手番を終えたworkerは完了報告を送らないままなので、Orcaが「Worker stopped without reporting」という警告を一度だけ親へ送る。待っているだけなら無視してよい。Orcaに表示されるタスク名・タブ名・完了報告は日本語で書く（共通指示の「Language」）。

**Orcaでの表示**（2026-12-17確認）　`--detach --show` を付けると、呼び出し元のOrca Runに `--title` の名前でタスクを作り、同じ名前の端末タブで進み具合（Codexの実行コマンドと発言、Claudeのツール呼び出し、標準エラー、1分ごとの経過）を表示し、タスクをそのタブに割り当てる（状態は dispatched）。終了時にタスクを completed／failed にし、結果に終了の種類と記録の場所を書く。コールドリードや独立確認など、利用者が進み具合を見たい実行に使う。表示に失敗しても実行は止めず、`show.json` に理由を残す。Runに紐付いていない端末やチャット型タブでは、Runを1つ作って紐付けてからタスクを作る（以後の実行は同じRunを使う）。タブは結果を表示して60秒後に自分で閉じ（`RUN_NOTIFY_VIEW_LINGER` で秒数を変更、負の値で閉じない）、結果はタスクに残る。閉じるのは `show.json` に記録した自分のタブだけ。

**単発実行の異常終了**　`running.json` にラッパーとコマンドのPIDを記録する。ラッパーは `SIGTERM`・`SIGHUP`・`SIGINT` をコマンドに転送し、3秒以内に終了しなければ強制終了して、受信した信号を `completion.json` に残す。`--detach` では別セッションの監視プロセスが30秒ごと（試験時は `RUN_NOTIFY_MONITOR_INTERVAL` で秒数を指定）に確認し、ラッパーが完了記録を残さず消えた場合に `exit_code: null`、`ok: false`、`abnormal` を記録して異常終了を通知する。`command_alive: true` なら検出時にコマンドのPIDが残っていたため、再実行前に状態を確認する。

**後から閉じる点検**（2026-12-18実装）　ラッパーと監視プロセスが両方とも消えると、上の監視では閉じられない（2026-12-18に、`--detach --show` の実行が `completion.json` のないまま残り、Orcaのタスクも dispatched のまま残った）。そこで `--detach` の実行を状態フォルダの `active/` に登録する。状態フォルダは `$RUN_NOTIFY_STATE_DIR`、なければ `${XDG_STATE_HOME:-~/.local/state}/run-notify`（所有者のみ、700）。起動元は実行フォルダに `live.lock` を作り、その共有ロックをラッパーと監視プロセスにだけ持たせる（コマンドや表示用のタブには渡さない）。ロックは両方が終わると（強制終了でも）外れる。利用者や他のエージェントが直接起動した run-notify は、毎回切り離した点検（`run-notify --sweep`）を起こす。ログは状態フォルダの `sweep.log` で、1 MiBを超えると `sweep.log.1` へ移る。新しい実行の起動と終了は点検を待たない。点検は、ロックが外れていて完了記録のない実行を `abnormal`（`… (closed by a later run-notify)`）、`swept_at`、`command_alive` 付きで閉じ、`running.json` を消す。`--show` の実行ならタスクを failed にしようとし、その後で元の宛先へ異常終了を1通送る（元が `--no-notify` なら送らない）。別のセッションからのタスクの更新はOrcaに拒否されることがある。その場合は通知の本文に、タスクとRunのID、失敗の内容、そのまま実行すれば閉じられる `orca orchestration task-update` のコマンドが入る。通知も届かなければコマンドは `sweep.log` に残り、タスクは開いたままになる。状態フォルダか `active/` の所有者や権限が違うときは、直さずに警告を1行出し、登録も点検もしない。試験では `RUN_NOTIFY_STATE_DIR` を一時フォルダに向ける。

ブランチとworktreeは増やしすぎない（共通指示の「Branch hygiene」）。

- 続きの作業は今のworktreeとブランチで行う。新しいブランチやworktree（CLIの `--worktree`、Orcaの `new-child` / `new-top-level` を含む）は、人が頼んだときか、並行作業が衝突するときだけ作る。
- 新しいworktreeは統合後の `main` から作る。Orcaでは `orca repo set-base-ref --repo <selector> --ref main` で既定にする（この環境repoは2026-12-12に設定済み）。
- 統合を終えたら `mise run branch:audit`（読むだけ）で、統合済みのブランチと残っているworktreeを確認する。統合済みのブランチは `git branch -d`、worktreeは `orca worktree rm` で消す。未統合のものを強制削除しない。定期実行は登録せず、統合の区切りで実行する。

Worker間で成果を受け渡すときは、worktreeごとのローカルコミットを使う。同じrepoのworktreeはGitのオブジェクトを共有しているので、あるworktreeでコミットした内容は、pushしなくても他のworktreeから `git log <branch>`、`git diff <base>...<branch>`、`git merge` / `git cherry-pick` で即座に参照できる。未コミットの変更は他のworktreeから見えない。コミットと引き継ぎは[共通指示の「Worktree handoff」](../config/global/instructions.md)に従う。[Global Wikiの記録](../wiki/harness/claude-codex-collaboration.md)も参照。

Worker間連絡はOrcaの提供するtask/dispatch/messageを使う。短い独立レビューだけなら公式Codex pluginの委譲でもよいが、同じJobを二重登録しない。実験時には `launch.effective` 等、取得可能な実行receiptとネイティブ表示を記録する。

### Botsによる定期ジョブ

[公式Bots](https://orca.dev/docs/bots)・[security](https://orca.dev/docs/bots/security) を確認。自分だけが依頼できるBotを作り、承認済みのアカウント/モデル/権限/作業repoを指定。`config/jobs.json` のジョブを1つずつ、`jobs/` の本文を使って登録する。まず手動1回の試験。不要なlook around、memory upkeepはOFF。PCがオンライン・起動中である必要がある。GUI表示が動いても無課金・安全とは限らない。

## B. Paseo（対照候補）

[公式repo](https://github.com/getpaseo/paseo)・[公式docs](https://paseo.sh/docs/) の導入手順に従ってDaemon/クライアントを配置。

1. Settings → Providersで3社を検出し、診断レポートで実バイナリとモデル・thinking level・接続方式を確認。特に [Antigravity](https://paseo.sh/docs/supported-providers/antigravity) は `agy acp` 対応版を使用。DaemonをSSHから起動した場合、デスクトップと異なるGoogleログインが選ばれる可能性がある。公式の再ログイン手順で解決し、トークンをコピーしない。
2. 各providerの権限を通常/plan/read-onlyなど必要な範囲に設定。SDK/ACPで既存プラグイン・Hooksが失われないかを検査。サブスク認証の第三者仲介にならない経路のみ採用。問題があれば該当providerは公式CLI直接利用。
3. セッション再開、委譲、worktree、質問への応答を実機テスト。タスクキュー機能が足りるかは試験で判定。
4. [Schedules](https://paseo.sh/docs/schedules) / [CLI](https://paseo.sh/docs/schedules-cli) に従い、独立した新規セッションを作るScheduleを1件だけ登録して動作確認。Heartbeatは既存セッションを継続するため、通常の新規情報調査には使用しない。実際のCLIのhelpとモデルリストを優先。`paseo reload` は設定変更時に必要な版で使用。

## C. AionUi / Omnigent

- AionUi: [公式repo](https://github.com/iOfficeAI/AionUi) / [ACP Setup](https://github.com/iOfficeAI/AionUi/wiki/acp-setup)。内蔵AionエンジンでAPIを設定するモードではなく、公式CLIを検出するMulti-Agent Modeで試す。Team Modeは共有フォルダに複数writerがアクセスするため、必要なら別セッション/別cloneで分離。agyのTeam/定期ジョブ互換を確認する。
- Omnigent: [公式repo](https://github.com/omnigent-ai/omnigent) / [Scheduled Tasks](https://omnigent.ai/docs/build/scheduled-tasks)。公式native CLIの経路を選択する。APIキーを要求するSDKプロバイダーは本構成では使用しない。独自権限機構が既存管理設定を弱めないことを確認。

## 共通の運用

作業タスクには `templates/handoff.md` の最低限を含め、承認済みIntentのパスとリビジョン、成果物の保存先を明記する。必要な情報だけ渡し、別Workerへ全会話を転送しない。完了は結果とテスト証拠で判定する。タスク履歴の移行は、終了/停止→成果物・Intent・証拠の整理→新しいMacroへ登録。セッションDBや認証情報を他製品へコピーしない。代替候補への変更は比較結果と本人の承認に基づく。

## Orca Mobileを同じLANから使う

この端末では、通常のデスクトップが起動していないときに公式のヘッドレスサーバーを使う。PC側のプライベートIPv4だけで待ち受け、公開接続とRelay、デスクトップ操作の付与は使わない。ペアリングしたスマホは端末を操作できるため、信頼できるLANと本人の端末に限る。

1. `orca status --json` で稼働中か確認する。稼働中なら二重起動しない。
2. 停止中のMacで起動する場合は、下記の `LAN_IP` を現在のプライベートIPv4に置き換える。専用のtmuxセッションで実行する。
3. 別のターミナルで `orca pair --mobile --address LAN_IP` を実行する。同じLANのスマホでOrca Mobileの **Pair** を開き、表示されたQRを読み取る。QRやリンクは共有・コミットしない。
4. `orca pair devices` で登録を確認する。端末を紛失した場合は `orca pair revoke <id>` で解除する。

```sh
ORCA_SERVE_RUNTIME=orcad tmux -L orca-mobile-lan -f /dev/null new-session -d -s orca-mobile \
  'exec orca serve --bind LAN_IP --port 6768 --refuse-public --no-pairing'
```

停止は `tmux -L orca-mobile-lan send-keys -t orca-mobile C-c`。Macの再起動時に自動で立ち上がる設定はしていない。IP変更時は待受先を確認し、新しいアドレスで起動する。[公式のモバイル手順](https://orca.dev/docs/mobile)・[サーバーの設定](https://orca.dev/docs/remote-servers)
