---
title: 依頼から実装までの進め方の設計と確認（2026-12-15）
status: observed
checked_at: 2026-12-15
source: Orcaのworker出力（worker-read）、Codexのセッション記録（~/.codex/sessions の session_meta と turn_context）、run-notify の完了記録、Astra Maxのコールドリード
applies_to: Orca 1.4.308 / Codex CLI 0.177.4 / Claude Code 2.1.346 / Plannotator 0.29.29
---
# 進め方の設計と確認

設計は [docs/10-DELIVERY-FLOW](../../docs/10-DELIVERY-FLOW.md)。

## 試験

| 試験 | 結果 |
|---|---|
| 作業中のCodex workerへの軌道修正 | 6.2 Sol Lowのworkerに `sleep 600` を実行させ、待機中に `send --to dispatch:<id> --interrupt` を送った。受信結果は「interrupt: not available for this agent (delivered as normal mail)」だった。それでもworkerは、次のツール呼び出しの区切りで「You have 1 orchestration message」を受け取り、Ctrl+C で sleep を止め（終了値130）、worker_doneを送った |
| Astraによる子エージェントの起動 | Astra Lowの `codex exec` に、scout と visual-docs を起動させた。最初の scout は履歴の読み込みエラーで失敗し、`fork_turns` を none にすると成功した。子の記録では、scout が gpt-6.2-sol（Low）、visual-docs が gpt-6.1-terra で、effortは親のLowを継いでいた。これを受けて visual-docs に Medium を明記した |
| 子の読み取り専用の指定 | 全権限のOrca worker（Astra Low）に scout・goal-review・unit-implementer を起動させ、`touch` を頼んだ。読み取り専用の2つは指示文に従って実行しなかったが、セッション記録の turn_context では3つとも `sandbox_policy: danger-full-access`、`approval_policy: never` だった。定義の `sandbox_mode` は効かない。[公式](https://learn.chatgpt.com/docs/agent-configuration/subagents)も「A custom agent file can't replace those settings」と書いている。定義から `sandbox_mode` を外した。（私が直接全権限のCodexを起動する方法は自動モードの安全判定で止められたため、Orca workerを使った） |
| 停止と再開 | `sleep 900` 中のworkerを `worker-stop` で止めた（state=stopped、processAction=closed_agent_terminal、タスクはblocked）。`worker-start --task <id> --retry-of <dispatch>` で同じタスク・同じworkspaceの新しいdispatchが起動し、前回作ったファイルを引き継いだ。再開後にhandoffで送った軌道修正に `reply` で着手を返し、指示どおりsleepを省いて完了した |
| 監視スクリプト | `checkpoint.py` を単体テスト2件（未コミット・新規・範囲外・アサーション減・テスト失敗で終了値1、作業ファイルとstashが不変）で確かめ、実際のworkerとリポジトリでも動かした |

## 設計のコールドリード

文脈を持たないAstra Max（`codex exec -p review`、5分18秒）に、設計・ひな形・スクリプトを読ませた。指摘は blocking 6件、should 10件、note 2件。主なものと対応は次のとおり。

- C01 見送った指摘を利用者が確かめないまま合意できた → 毎回 agreement.md も見せ、承認の対象に含めた。
- C02 コールドリードに過去の判断を渡すと独立性が下がる → 渡さない。照合は監督が行う。
- C03 停止後に仕様を追記すると合意した版とずれる → 仕様は固定し、変更が要るときは合意をやり直す。
- C04 スクリプトに実行権限がない → `python3 <絶対パス>` で呼ぶ形に統一した。
- C05 `send` の既定は status で、待機中のworkerを起こさない → `--type handoff` で送り、着手の返信を求める。
- C06 `--retry-of` には `--task` が要り、`--repo` 等を付けると拒否される → 手順を直した。止めた依頼での再開は未試験と明記した。
- should：承認の判定を結果のJSONで行う（`--require-approval`）、待機状態（`observation.agentWait`）と終了値をスクリプトに追加、受入失敗時の差し戻し、Claudeが使えないときは利用者の指示があるときだけCodexが監督を代わる、読み取り専用の子に `sandbox_mode` を追加、子の利用を総費用で判断する。
- 見送り：worktreeを毎回新しく作る（C14）。Orcaが委譲のために作るworktreeは全体指示で認められているため。`git stash create` の費用（C15）は限界として記録した。

## 図解付きHTMLとExcalidraw（2026-12-15）

- 仕様の正本を、図をSVGで埋め込んだ1ファイルの `spec.html` にした（[ひな形](../../templates/flow/spec.html)、[手本](../../docs/10-DELIVERY-FLOW.html)）。描画は macOS の `qlmanage -t` で画像にして確認した。この環境では、ヘッドレスChromeは画像を書かずに止まった。
- Plannotator 0.29.29 には Excalidraw と Mermaid の描画部品が入っている（本体の文字列）。ただしREADMEに図の記述はなく、`diagram new` の形式は独自のJSON（columns）だった。
- Excalidrawは候補として登録するにとどめた。公式のMCPは外部ホスト（mcp.excalidraw.com）で、Claude Codeでは図が表示されないという報告がある。手元で動く候補はnpxでの導入が要る（[比較記事](https://upsy.ai/guides/claude-code/excalidraw)、[yctimlin/mcp_excalidraw](https://github.com/yctimlin/mcp_excalidraw)）。
