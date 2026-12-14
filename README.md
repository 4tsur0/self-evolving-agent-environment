# Self-Evolving Agent Environment

個人向け・サブスク優先のエージェント環境。Claude Code、Codex、Google Antigravity の公式CLIをそのまま使い、Orcaでセッションを束ね、Global/Project Wiki に検証済みの知見を貯めて環境を改善していく。人間が目的と承認を決め、方法はエージェントが選ぶ。固定の役割や手順は強制しない。

最終更新: 2026-12-13

## 全体像

| 層 | 担当 | 中身 |
|---|---|---|
| 人間 | 利用者 | 目的・承認・判断。質問はOrcaにまとめる |
| Macro | [Orca](docs/02-MACRO.md) | セッション、worker、worktree、依頼と完了報告 |
| Micro | Claude Code / Codex / Antigravity | 実作業。各CLIの公式ログインと利用枠を使う |
| 知識 | `wiki/`（Global）と各プロジェクトの `wiki/` | 根拠付きの知見、モデルの選び方、検証記録 |
| 道具・モデル | `config/`、`scripts/` | 候補台帳、モデルとEffortの既定、監督用の検査 |

## 既定の進め方

- **窓口はClaude（Opus 5.5）。** 計画、指示書、検証、統合を担う。トークンを多く使う作業（広い読解、実装、レビュー、ログやテストの分析）は、受け渡しの負担より節約が大きいときにCodexへ任せる。
- **小さな修正以外は合意してから実装する。** 監督（Opus）が依頼を仕様にまとめ、Plannotatorで利用者の承認を得て、文脈を持たないAstra Maxのコールドリードを繰り返す。利用者・コールドリード・監督の三者が同じ版に合意したら、Astra MaxのOrca workerが実装し、監督が定期的に確かめて継続・軌道修正・停止を決める。詳細は [10-DELIVERY-FLOW](docs/10-DELIVERY-FLOW.md)。
- **その他の実装はOrcaのCodex worker（GPT-6.3 Astra High）。** `orca orchestration worker-start --environment local --agent codex --model gpt-6.3-astra --effort high --spec-file <file>`。Low・Mediumは簡単な試作、検索・コマンド実行などすぐ確かめられる作業向け。選び方は [wiki/models/current.md](wiki/models/current.md)。
- **読むだけの作業は `codex exec -p review`。** レビュー、調査、コールドリードを読み取り専用（一時フォルダーだけ書き込み可）で行う。
- **監督は結果を外から確かめる。** 事実の主張には根拠（`path:行`、コマンドと終了値、URLと引用）を求め、`scripts/supervise/` の検査（テストの改ざん・範囲外の変更・ハードコードの兆候、引用の照合、修正前に失敗し修正後に通るテスト）と未公開の確認で結果を見る。方法や設計の提案は縛らない。詳細は [09-SUPERVISION](docs/09-SUPERVISION.md)。
- **独立レビューは必要なときだけ。** リスクが費用を上回るとリーダーが判断したときに、変更範囲に絞って文脈を持たない担当へ渡し、[レビュー台帳](wiki/verification/review-ledger.md)に記録する。
- **言語。** 利用者とのやり取りとOrcaに表示される文（タスク名、完了報告）は日本語。エージェント間の指示書・報告は英語が既定。

## はじめに

1. Claude Code、Codex CLI、Orca、rtk、mise、Python 3.11+ を用意し、各CLIで自分のサブスクにログインする。追加課金やAPIへの自動切り替えは有効にしない。手順は [01-SETUP](docs/01-SETUP.md)。
2. 共通の指示 [config/global/instructions.md](config/global/instructions.md) を `~/.claude/CLAUDE.md` と `~/.codex/AGENTS.md` へ手動でマージする。設定の例は `config/native/` にある。

   | ファイル | 反映先 |
   |---|---|
   | `claude.settings.fragment.json` | `~/.claude/settings.json`（日本語表示、gitのadd・commit・pushの許可と強制pushの禁止など） |
   | `codex.config.fragment.toml` | `~/.codex/config.toml`（Astra High、文脈272,000） |
   | `codex.review.config.toml` | `~/.codex/review.config.toml`（読むだけの作業用） |
   | `codex.default.rules` | `~/.codex/rules/default.rules`（gitの許可と強制pushの禁止） |
   | `claude-agents/`、`codex-agents/` | `~/.claude/agents/`、`~/.codex/agents/`（独立検証と定型抽出の役割） |

3. 診断する。どちらも読むだけで、設定は変えない。

   ```sh
   python3 scripts/kit.py check    # このリポジトリの設定の整合性
   python3 scripts/kit.py doctor   # CLIの有無と版、課金に関わる環境変数の有無
   ```

## プロジェクトへの導入

`scripts/agent-project-init` がプロジェクトの指示ファイルとProject Wikiを用意する。既定はプレビューだけで、`--apply` を付けたときに書き込む。

```sh
scripts/agent-project-init /path/to/project            # 何が作られるかを表示
scripts/agent-project-init /path/to/project --apply    # 足りないファイルを作る（既存は残す）
scripts/agent-project-init /path/to/project --full --apply   # intents・raw・ローカル設定も含める（Gitのルートが必要）
scripts/agent-project-init /path/to/project --check    # 既存の指示とWikiのリンクを確認
```

### クリーンインストール（`--replace`）

以前のエージェント環境の指示や設定が残っているプロジェクトでは、`--replace` で置き換える。

```sh
scripts/agent-project-init /path/to/project --replace           # 置き換える内容を表示
scripts/agent-project-init /path/to/project --replace --apply   # 退避してから置き換える
```

- 指示ファイル（`AGENTS.md`、`CLAUDE.md`、`AGENT-ENVIRONMENT.md`、`.agent-env/` の設定）は、現在のテンプレートと違えば置き換える。
- 以前の環境のフォルダーや設定（`.workflow/`、`.omx/`、`.omc/`、`.omx-state-locks*`、`.claude/omc.jsonc`）は移動する。
- 置き換えた元のファイルと移動したものは、削除せず `.agent-env/backup/<日時>/` に入れる。このフォルダーはGitの対象外。プロジェクト固有の規則が元の指示にあれば、そこから戻す。
- `wiki/`、`intents/`、`raw/` はプロジェクトの知識なので、置き換えない（無ければ作る）。
- 以前の環境に触れているほかの文書は移動せず、`review_legacy_mentions` に一覧を出す。中身を見て、要らなければ手で消す。
- 同じことは `python3 scripts/kit.py init-project --project /path/to/project --replace [--apply]` でもできる（こちらは完全版のテンプレート）。

## ハーネスとプロジェクトの管理

| 目的 | コマンド |
|---|---|
| 公式CLIと関連ツールの確認 | `python3 scripts/kit.py doctor` |
| ローカルのハーネスと要求ランタイムの一覧 | `python3 -m controlplane inventory` |
| miseが解決したプロジェクトの版 | `python3 -m controlplane runtimes` |
| 過去の技術製品の採否と評価条件 | `python3 -m controlplane products` |
| 公式CLI（agy・claude・codex）の新版確認と更新 | `mise run agent-clis:outdated`／`agent-clis:upgrade`。定期実行は `config/launchd/` の雛形を `~/Library/LaunchAgents/` に置く（3時間ごと） |
| 単発実行（`claude -p`・`codex exec`・`agy`）の完了通知 | `scripts/run-notify --detach -- <コマンド>`（[02-MACRO](docs/02-MACRO.md)） |
| 実装中のworkerの定期確認 | `scripts/supervise/checkpoint.py --worktree <path> --base <commit> --dispatch <id>` |
| 委譲した変更の検査 | `scripts/supervise/tripwires.py`、`claims.py`、`fail_first.py`（各 `--help`） |
| Wikiのリンク確認 | `python3 scripts/check_wiki.py` |

新しい候補の採否は `config/candidates.json`、モデルとEffortの候補は `config/models.json` に記録する。

## ドキュメント

| 文書 | 内容 |
|---|---|
| [00-ARCHITECTURE](docs/00-ARCHITECTURE.md) | 層の構成、境界、設計判断 |
| [01-SETUP](docs/01-SETUP.md) | 導入、サブスク認証、mise、設定の適用 |
| [02-MACRO](docs/02-MACRO.md) | Orcaの運用（worker、待機中の表示、依頼） |
| [03-HUMAN-AND-MICRO](docs/03-HUMAN-AND-MICRO.md) | 人間との分担、Claude・Codex・Antigravityの連携、委譲の経路 |
| [04-WIKI](docs/04-WIKI.md) | Global/Project Wikiと知識の育て方 |
| [05-TOOLS-AND-MODELS](docs/05-TOOLS-AND-MODELS.md) | Skill・MCP・CLI・モデル・Effortの管理 |
| [06-EVOLUTION](docs/06-EVOLUTION.md) | 改善の実験、採否、復元 |
| [07-OPERATIONS](docs/07-OPERATIONS.md) | 安全・認証・運用・障害時の対応 |
| [08-ACCEPTANCE](docs/08-ACCEPTANCE.md) | 実機での確認表 |
| [09-SUPERVISION](docs/09-SUPERVISION.md) | 委譲した作業の監督（根拠、逸脱、修正の確認、権限） |
| [10-DELIVERY-FLOW](docs/10-DELIVERY-FLOW.md) | 依頼から実装まで（仕様の合意ループ、Astra Maxの実装、定期確認と停止、子エージェントの使い分け） |
| [自律的なマルチエージェント運用](docs/autonomous-multi-agent-practices-v1.4.md) | 役割分担、委譲、モデル方針の詳細 |
| [コンテキスト管理](docs/phase2-context-optimization-oss-guide.md)、[初期コンテキストとキャッシュ](docs/context-cache-and-lazy-loading.md) | トークンの節約と評価 |
| [SOURCES](docs/SOURCES.md)、[VALIDATION](docs/VALIDATION.md) | 参照した公式資料と、確認した範囲 |

検証の記録は [wiki/index.md](wiki/index.md) から辿れる（同時実行数、汎用タスクの最小構成、公式ガイド、監督の試行、Orcaの権限、prompt-audit など）。

## 管理ファイル

- `config/`：方針、モデル候補、実験台帳、ジョブ案。`config/native/` だけが各CLIの設定へマージする例。
- `wiki/`、`raw/`：Globalの知識と根拠。承認済みの仕様や秘密は持ち込まない。
- `templates/`：プロジェクトの指示とWikiの雛形（`project/`、`minimal/`）、委譲の指示書と報告の雛形（`supervision/`）。
- `jobs/`：Orcaへ登録するジョブ用プロンプト。登録と起動は手動で、初期状態はすべてOFF。
- `evals/`：比較実験の課題、記録、集計。
- `scripts/`：Python標準ライブラリのみ。導入、診断、構成検査、監督用の検査。エージェントの起動、認証、推論は行わない。

## 確認状況と限界

- 自動の定期実行、代理起動、設定の自動適用は有効にしていない。各CLIの設定は手動でマージする。
- OrcaのCodex workerは現在full-accessで動く（worktreeでのコミットにCodexのサンドボックスでは対応できないため）。読むだけの作業を読み取り専用にするのは `-p review` の経路だけ。詳細は [Orcaの権限の記録](wiki/verification/2026-12-13-orca-codex-permissions.md)。
- 長いセッションでは返答が英語に寄ることがある。指示で対処済みだが、気になったら新しいセッションを始める。
- テストの結果と確認した範囲は [VALIDATION](docs/VALIDATION.md) と各Wikiページにある。
