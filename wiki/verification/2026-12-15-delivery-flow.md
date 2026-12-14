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
| 子の読み取り専用の指定 | 親が読み取り専用の設定だったため、試験では区別できなかった。全権限の親で試す試験は、自動モードの安全判定（Undermining Oversight）で止められ、実行していない |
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
