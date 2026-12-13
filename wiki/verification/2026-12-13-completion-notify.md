---
title: 単発実行とOrca workerの完了通知の確認（2026-12-13）
status: observed
checked_at: 2026-12-13
source: scripts/run-notify を手元で実行した記録、Orcaの受信メッセージ、worker出力（orchestration worker-read）
applies_to: Claude Code 2.1.345 / Codex CLI 0.177.1 / Antigravity agy / Orca 1.4.308
---
# 完了通知の確認

## 仕組み

`scripts/run-notify --detach -- <コマンド>` で単発実行を起動する。終了すると実行フォルダに `completion.json` を書き、Orcaのhandoffを起動元の端末へ1通送る。handoffは受け手を起こす。使い方は [02-MACRO](../../docs/02-MACRO.md) の「単発実行の完了通知」。

Orca workerの完了は、従来どおり `worker_done` が親を起こす（同日のセッションで繰り返し確認）。

## 結果

| 試験 | 結果 |
|---|---|
| 状態の読み取り（`--no-notify`） | `claude -p --output-format json`、`codex exec --json`、`agy --output-format json --print` はどれも exit 0、ok。`sh -c 'exit 7'` は ok=false |
| Claudeがリード | `codex exec` を切り離して起動し、手番を終了。約4秒後に「単発実行の完了: Claudeリード試験」（msg_785fd06e0616）で自動再開 |
| Codexがリード（Orca worker） | 45秒待ってから `claude -p` を実行する形で起動し、手番を終了。実行は 14:26:18Z に終わり、workerは「You have 1 orchestration message」で再開。`completion.json` と PONG を確かめてから `worker_done` を送った（msg_706f374f4927） |

## 分かったこと

- 最初の版では、切り離した子プロセスが既存の実行フォルダを作り直そうとして失敗していた。出力を捨てていたため、失敗が見えなかった。修正後は子プロセスがフォルダを使い回し、自身のエラーを `runner.log` に残す。再現試験は `tests/test_run_notify.py`。
- 手番を終えたworkerについて、Orcaは「Worker stopped without reporting」（HIGH）を親へ一度だけ送る。待機中なら無視してよい。
- 状態の解析はコマンド名で判別する。`sh -c '…'` で包むと harness が `command` になり、終了値だけで判断する。
- Antigravityは `--print` が次の引数を飲み込むので、プロンプトを最後に置く。
- 調べたプロトコル（ACP、A2Aのタスク状態、MCP Tasks、OpenTelemetry）とOSS（code-notify、ccdash、codex-acp、claude-agent-acp）は導入していない。取り入れたのは「実行ごとに状態ファイルを1つ」「状態が変わったら通知を1回」という考え方だけ。Orcaの外への送信も無い。
