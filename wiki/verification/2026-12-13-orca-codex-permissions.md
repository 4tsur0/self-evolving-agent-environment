---
title: OrcaのCodex workerの権限と依頼文の長さ（2026-12-13）
status: observed
checked_at: 2026-12-13
source: Orca 1.4.308 の同梱コード（shared/agent-launch/permissions）、Orcaの設定、Codex CLI 0.177.1 の `codex sandbox` と `codex exec` の実行、Codexの公式資料
applies_to: Orca 1.4.308 / Codex CLI 0.177.1 / macOS
---
# OrcaのCodex workerの権限と依頼文の長さ

## Orcaの権限

- Orcaの設定は `agentPermissionDefault: "full-access"`、個別設定 `agentPermissionOverrides` は空。Codexには `--dangerously-bypass-approvals-and-sandbox` が付き、記録上は `danger-full-access`・承認 `never` で動く。
- 選べるのはエージェントの種類ごとの5段階（同梱コード `tui-agent-permission-choice.js`）。起動ごと（`worker-start`）の指定は無い。
  - `own`：Orcaは引数を付けず、Codex自身の設定に従う
  - `ask`：`-a on-request -s read-only -c approvals_reviewer=user`
  - `auto`：`--approve-for-me`（書き込み可のサンドボックスで、承認要求を自動審査に回す）
  - `full-access`：上記の全許可
- workerが別のOrca workerを起動すること（sub-dispatch）はできる。入れ子の深さには上限がある。

## Codexのサンドボックスとgit

`codex sandbox -P <プロファイル>` で同じ変更を試した。

| 操作 | `:read-only` | `:workspace`（書き込み可） | 独自: `:workspace` ＋ `.git` 書き込み |
|---|---|---|---|
| `git status` / `git diff` / `git log` | 可 | 可 | 可 |
| テストの実行 | 可 | 可 | 可 |
| 一時フォルダーの作成（`mktemp -d`） | 不可 | 可 | 可 |
| ファイルの編集 | 不可 | 可 | 可 |
| `git add` / `git commit`（通常のリポジトリ） | 不可 | 不可 | 可 |
| `git commit`（worktree） | 不可 | 不可 | 不可（worktreeの実体のgitディレクトリを正確なパスで許可したときだけ可） |

- 公式資料（[承認と安全](https://learn.chatgpt.com/docs/agent-approvals-security)）: 「`<writable_root>/.git` is protected as read-only」「If `<writable_root>/.git` is a pointer file (`gitdir: ...`), the resolved Git directory path is also protected as read-only.」
- 書き込みの許可はワイルドカードを受け付けない（`only supports deny access; use an exact path or trailing /**`）。`<本体>/.git/**` ではworktreeのコミットは通らなかった。Orcaはworktreeを毎回作るため、固定の設定では許可できない。
- `codex exec --approve-for-me` では、モデルが昇格を要求せず `git add` が失敗して終わった（Sol Low、1回）。対話のOrca workerで自動審査がコミットを通すかは未確認。

## 採った構成

- 実装（編集とコミット）をするOrca workerは、現状のfull-accessのまま。読むだけの作業を「読むだけ」に制限するのは指示文だけである点に注意する。
- 読むだけの作業（レビュー、調査、コールドリード）は `codex exec -p review` を使う。`~/.codex/review.config.toml` は `:read-only` に一時フォルダーへの書き込みだけを足したもので、`git status`・`git diff`・テスト・`mktemp` が動き、リポジトリへの書き込みは拒否される（`codex exec -p review --strict-config` で確認）。選んだときだけ効く。

## 依頼文の長さ

Codex workerの最初の入力は、Orcaが付ける前置きと依頼本文を除いて約67,000文字（`codex debug prompt-input`。約17,000トークン）。

| 部分 | 文字数 | 変えられるか |
|---|---|---|
| Codex本体の指示・ツール定義 | 約43,000 | 不可 |
| 権限の説明と、承認済みコマンドの一覧 | 約13,500。うち一覧が約5,300で、過去の一時フォルダーや旧ツール（omx）の規則を含んでいた | 2026-12-13に利用者の承認で43件を1件に整理し、全体は67,151→61,983文字（旧ファイルは `~/.claude/backups/` に退避） |
| 未導入のアプリとプラグインの案内 | 約3,000 | 機能の無効化で減る可能性（未検証） |
| 全体指示とプロジェクトのAGENTS.md | 約7,200 | 必要十分に保つ |
| Orcaの前置き | 約3,960 | 不可（Orcaのコードに固定、設定なし） |
| 依頼本文（今回の例） | 約2,000〜3,500 | 全体指示と重なる規則は書かない |

前置きには「頼まれない限り、子エージェントや補助のworkerを使わない」とある。下に任せてよい作業では、依頼本文でそう書く。
