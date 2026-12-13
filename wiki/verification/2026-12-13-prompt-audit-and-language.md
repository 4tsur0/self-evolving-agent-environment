---
title: prompt-auditによる指示の監査と、返答が英語になる原因（2026-12-13）
status: observed
checked_at: 2026-12-13
source: Claude Code 2.1.345 の `/doctor prompt-audit`、`/claude-api prompt-audit`（Codex向けの指示のコピーに実行）、このセッションの記録
applies_to: Claude Code 2.1.345 / Codex CLI 0.177.1
---
# prompt-auditによる指示の監査と、返答が英語になる原因

## prompt-audit の実行方法

- [公式記事](https://claude.dev/blog/unhobbling-agent-harnesses/)によると、Claude Code向けは `/doctor prompt-audit`、独自ハーネスの指示は `/claude-api prompt-audit`。どちらも同梱Skill `claude-api` を使う。
- この環境では `disableBundledSkills: true` のため、そのままでは失敗する。その回だけ `claude -p --settings '{"disableBundledSkills":false}'` で有効にした。
- 監査はシンボリックリンクの一覧などに読み取り専用のBashを使う。承認されないと「Stop on denials」に従って止まる。その回だけ `--allowedTools` で find・ls・grep・git log などの読み取り専用コマンドを許可して完走した。
- Codexの指示は監査対象外のため、Codexの指示をコピーしたフォルダーで `/claude-api prompt-audit` を実行した。Claude向けの根拠をGPTに当てはめるため、確度は下げてある。

## 結果と対応

Claude Code側は「現行モデル向けの書き方になっている（強調語の多用や手順の書きすぎは無い）」。採用した指摘は次のとおり。

| 指摘 | 出所 | 対応 |
|---|---|---|
| `rtk bypass` の条件がRTKの注意書きと矛盾 | Claude | 証拠として逐語引用する出力は `rtk bypass` から取る、RTKの注意書きの例外と明記 |
| routine-check がツールの使用順まで指定 | Claude | 「指定範囲内だけを検索し、原文で照合する」に変更 |
| 2つの役割の説明に、返すものと使わない場面が無い | Claude・Codexの両方 | 利用者の文言を残して追記。4つの定義（Claude・Codex）と写しを更新 |
| 圧縮された出力と逐語引用の衝突 | Codex | 上の `rtk bypass` の例外で対応 |
| 「Before compaction」はモデルが実行できない | Codex | 「計画やメモに目的・制約・証拠・未解決事項を常に書いておく」に変更 |
| 「3つの公式ランタイム」が不明確 | Codex | 名前を明記 |
| CodexではAGENTS.mdの `@RTK.md` が展開されない | Codex | 事実（読込経路の監査でも確認）。Codexは作業の最初に `rtk read` で自分で読むため影響は小さい。この行は `rtk init` の管理なので変えない |

見送ったもの: 「時間をかけてよい」（利用者の判断で採用済み）、Plannotatorの使用範囲（利用者が決める関門）、委譲コマンドへのモデルの直書き（見直しの注記あり）。

## 返答が英語になる原因

- このセッションの記録では、本文の大半が英語だった。最初の会話の要約（2026-12-12 16時台UTC）を境に英語が増え、12-13は1時間あたり17/17、9/9など、ほぼすべて英語。
- 新しいセッションでは英語の入力にも日本語で返した（`claude -p`、2回）。短い英語の要約から再開させても、3回とも日本語。設定 `language: japanese` は効いている。
- 長いセッションで、英語の要約・英語のツール出力・英語の推論が積み重なると、返答が英語に引きずられると考えられる（仮説。長い文脈での再現は未実施）。
- 対応として、言語の指示に「要約・ツール出力・推論が英語でも、日本語で返し続ける」を追加した（Claude・Codex・共通）。

## git の自動モードでの許可

- Claude Code: `permissions.allow` に `git add`・`git commit`・`git push`（`rtk` 付きも）を追加し、`--force`・`-f`・`--force-with-lease` で始まるpushは `deny`。これでコミットとpushが自動モードで通った。
- Codex: `~/.codex/rules/default.rules` で同じコマンドを `allow`、強制pushを `forbidden`。`codex execpolicy check` で判定を確認した。
- どちらも前方一致のため、`git push origin main --force` のようにオプションを後ろに置いた強制pushは防げない。
