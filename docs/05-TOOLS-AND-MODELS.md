# 05 | Skills / MCP / Tools / Model & Effort

## 管理方法

| 対象 | 正本 | 実際の操作 |
|---|---|---|
| 言語・CLI | mise.toml + mise.lock | `mise use / lock / install / upgrade / unuse` |
| Skill | Skills CLIのproject/global lock、候補台帳 | `skills add / check / update / remove / install` |
| MCP | 各公式CLIのconfig、候補台帳 | 公式の登録/削除、接続・権限確認 |
| Macro | 公式installerとネイティブ設定 | UI/CLI、版を記録 |
| Model/Effort | `config/models.json`の候補 + 実効設定 | 公式selector/CLI/Macro launch preference |
| 評価 | `config/candidates.json`、Git、evals | 人間の採否と実測記録 |

独自Tool Catalogは候補/根拠を管理するだけ。パッケージ解決やSkill配布を再実装しない。台帳を書き換えただけでネイティブ環境は変わらない。

## Skillの追加・削除・更新

`mise exec -- skills --help` を確認。既存のプロジェクトで直接作業すると候補が通常起動に混ざるため、試験用checkoutを使う。以下は候補を人間が承認し、公式リポジトリの固定commitを確認した場合の操作例。

```sh
# 探索（取得元を確認する）
skills add mattpocock/skills --list
# 実験用。REVIEWED_COMMITを実際の固定版に置換。
skills add mattpocock/skills@REVIEWED_COMMIT --skill grill-with-docs --skill grilling --skill domain-modeling --agent claude-code --copy
skills list --json
skills check
# 指定スコープの明示的な更新（候補ブランチのみ）
skills update -p grill-with-docs
# 指定Skillだけを削除。関連する依存を他で使っていないか確認。
skills remove grill-with-docs
# 対応する非空のproject lockがある場合の復元
skills install --frozen-lockfile
```

`skills` が通常PATHで利用できなければ、その実行環境でmiseの公式コマンドを使う。`skills` CLI自体はmiseで管理する。`-g` はglobal、`-p` はproject。globalを外すときはglobalを明示。既存の手動Skillを無断で削除しない。上流がcommit指定のときは更新で自動的にmainへ切り替わるとは限らないため、新しいreview済みcommitを明示して取得する。非対話で安全監査の確認を飛ばさない（`--all -y` や `--bypass-audit` は使用しない）。内容の差分、依存、license、実行スクリプトをレビューする。

`skills-lock.json` は公式CLIが生成した実物を管理。空の架空lockfileは同梱しない。Global lockの復元性/内容hashとProject lockは異なるので、再現が必要なGlobal skillは検証済みのソースcommit・内容を別途記録する。最新版miseにもSkill管理機能があるが、本構成はVercel Skills CLIに統一し、二重管理しない。

### 配布先（公式対応表）

| ハーネス | CLIのagent ID | Project | Global |
|---|---|---|---|
| Claude Code | claude-code | .claude/skills | ~/.claude/skills |
| Codex | codex | .agents/skills | ~/.agents/skills |
| Antigravity CLI | antigravity-cli | .agents/skills | ~/.gemini/config/skills |

同一projectの `.agents/skills` をCodexとAntigravityが共有する場合がある。片方だけで比較したいときは別の検証用checkoutで行い、共有フォルダを不用意に書き換えない。

<a id="review-install"></a>
### 確認用 HTML の自作スキル4件を常設する

統合前は [一時プロジェクトでの確認](../tests/review_html/README.md) に限る。統合後は監督が次の手順で導入する。公開資料は `skills/vendor/` に留め、CLI のスキルとして登録しない。Antigravity の設定は変えない。

**リンクにする理由**　Skills CLI 1.9.1 は `skills add <ローカルの場所> --list` で4件を認識する。通常の `add` で選べる Symlink はエージェントから共通の写しに向く。ローカルの main と、隣にある検査コード・参照資料を一緒に更新するには、両方の常設先から main の各フォルダへ直接リンクする。確認箇所は同版の `dist/_chunks/remove.mjs` の 2974〜2999 行と 7199〜7219 行。既存のロックファイルには触らない。

**退避と導入**　対象は下記8リンクと共通指示2ファイル。既存の指示は残し、確認用の区間だけを差し替える。最初に `skills list -g --json` で既存の同名スキルや管理元を確認する。未確認の変更があれば作業を止める。次の処理が表示する退避先を記録しておく。

```sh
(
  set -eu
  umask 077
  ENV="$HOME/AI/self-evolving-agent-environment"
  test "$(git -C "$ENV" branch --show-current)" = main
  test -z "$(git -C "$ENV" status --porcelain -- skills scripts/review_html config/global/instructions.md)"
  backup=$(mktemp -d "$HOME/review-html-backup.XXXXXXXX")
  printf '%s\n' "$backup"
  sed -n '/^<!-- review-html:start -->$/,/^<!-- review-html:end -->$/p' \
    "$ENV/config/global/instructions.md" > "$backup/block"
  grep -q '^<!-- review-html:end -->$' "$backup/block"
  for name in review-html run-diff-report gemini-rewrite-ja gemini-intent-check; do
    test -f "$ENV/skills/$name/SKILL.md"
  done
  for target in .claude/CLAUDE.md .codex/AGENTS.md \
    .claude/skills/review-html .claude/skills/run-diff-report \
    .claude/skills/gemini-rewrite-ja .claude/skills/gemini-intent-check \
    .agents/skills/review-html .agents/skills/run-diff-report \
    .agents/skills/gemini-rewrite-ja .agents/skills/gemini-intent-check; do
    dest="$HOME/$target"
    saved="$backup/old/$target"
    mkdir -p "$(dirname "$dest")" "$(dirname "$saved")"
    case "$target" in
      *.md)
        if test -e "$dest" || test -L "$dest"; then
          test -f "$dest"
          sed '/^<!-- review-html:start -->$/,/^<!-- review-html:end -->$/d' "$dest" > "$backup/next"
        else
          : > "$backup/next"
        fi
        printf '\n' >> "$backup/next"
        cat "$backup/block" >> "$backup/next" ;;
    esac
    if test -e "$dest" || test -L "$dest"; then
      mv "$dest" "$saved"
    else
      touch "$saved.absent"
    fi
    case "$target" in
      *.md) mv "$backup/next" "$dest" ;;
      *) ln -s "$ENV/skills/$(basename "$dest")" "$dest" ;;
    esac
  done
)
```

**確認**　同じ checkout で `git rev-parse HEAD` と `shasum -a 256 skills/*/SKILL.md` を控える。8件のリンクの実体がすべてその main 配下か、両方の共通指示に確認用の区間が1回だけあるかを確認する。`skills list -g --json` と新規セッションの [両 CLI での確認](../tests/review_html/README.md) を再実行する。スキル名なしの依頼で、実際に読まれた場所と版を照合する。ロックファイルや一方の一覧だけで合格としない。導入または確認が一つでも失敗したら、下の処理で戻して報告する。

**元に戻す**　`backup` に上で表示した退避先を指定する。退避した対象だけを戻す。導入後のファイルも退避先の `installed/` に残る。

```sh
(
  set -eu
  umask 077
  test -f "$backup/block"
  for target in .claude/CLAUDE.md .codex/AGENTS.md \
    .claude/skills/review-html .claude/skills/run-diff-report \
    .claude/skills/gemini-rewrite-ja .claude/skills/gemini-intent-check \
    .agents/skills/review-html .agents/skills/run-diff-report \
    .agents/skills/gemini-rewrite-ja .agents/skills/gemini-intent-check; do
    dest="$HOME/$target"
    saved="$backup/old/$target"
    if test -e "$saved" || test -L "$saved" || test -f "$saved.absent"; then
      new="$backup/installed/$target"
      mkdir -p "$(dirname "$new")"
      if test -e "$dest" || test -L "$dest"; then
        test ! -e "$new" && test ! -L "$new" || exit 1
        mv "$dest" "$new"
      fi
      if test -f "$saved.absent"; then
        mv "$saved.absent" "$new.absent"
      else
        mv "$saved" "$dest"
      fi
    fi
  done
)
```

退避前の一覧・共通指示と照合する。空の親フォルダが新しく作られた場合は、ほかの設定がないことを確認してから必要に応じて戻す。

<a id="gemini-confirmation"></a>
### 長い報告を Gemini で確認する場合の契約記録

記録がなければ送信せず「Gemini による確認は未実施」と表示する。エージェントはこの記録を作成・更新しない。利用者本人が、現在のアカウント、契約内だけの使用、追加課金がオフであること、`agy models` で `gemini-4-hydrogen-medium` が選べることを確認した場合だけ、次の手順で記録できる。

1. `python3 -I "$HOME/AI/self-evolving-agent-environment/scripts/review_html" rule-hashes` でグローバルのルールと SHA-256 を一覧にする。ルールが全て含まれ、本文にプロジェクト情報がないことを確かめる。確認できなければ記録しない。
2. Git の外の `~/.config/review-html/` を本人専用（700）で用意し、本人が `subscription.json` を本人限定（600）の通常ファイルとして作る。リンクは使えない。下の形で `checked_on` に確認日、`global_rules` に上の出力をそのまま入れる。アカウント名・認証情報は入れない。

   ```json
   {
     "checked_on": "YYYY-MM-DD",
     "account_confirmed": true,
     "subscription_only": true,
     "extra_spend": false,
     "model": "gemini-4-hydrogen-medium",
     "global_rules_reviewed": true,
     "global_rules": {".gemini/config/AGENTS.md": "実際の64桁のSHA-256"}
   }
   ```

3. 設定・契約・アカウントが変わったら利用者が記録を外し、確認し直す。記録を外せば使用を停止できる。コマンドは記録とルールの一致を毎回調べ、モデル名と隔離試験を通してから、書き手が確認した報告の文章だけを送る。契約先での設定変更を記録だけから検出することはできない。

### 候補ごとの導入条件

| 候補 | 取得元 | 評価時の注意 |
|---|---|---|
| Brainstorming | obra/superpowers | 単体Skillの指示/参照を確認。プラグイン全体の強制フローを入れない |
| Grill with Docs | mattpocock/skills | grilling/domain-modeling依存。用語・ADRのwrite範囲を明示 |
| Prototype | mattpocock/skills | 試作品専用workspace。候補が持つ依存Skillもレビュー |
| Wayfinder | mattpocock/skills | 長期の不明点管理。issue作成や外部書込は承認 |
| Deep Interview | Yeachan-Heo/oh-my-claudecode | OMC専用の状態/Hooks依存があれば単体では同等ではない。必要時だけ公式pluginを別環境で試す |
| Cold Read | FBisca/agent-skills | fresh reader。元の対話・他判定を渡さない |
| 敵対的レビュー | openai/codex-plugin-cc | 導入済み・既定OFF（commit `db52e28` を固定）。必要なセッションで有効にする。実装の修正権限は別 |
| Ponytail | DietrichGebert/ponytail | まず単体Skill、全セッションへのhookを避ける。要件や安全性を削減しない |
| RTK | rtk-ai/rtk | 1.3.0のグローバルPreToolUseフックを登録済み（条件付き採用）。原本出力と比較し、最初の失敗・終了値を失うなら外す |
| Semble | MinishLab/semble | 0.9.1をmiseで導入（2026-12-16、条件付き採用）。CLIだけを使い、MCP・サブエージェント・skillは入れない。意味でコードを探すときの `semble search`。完全一致の文字列と拡張子のないファイルはrg/grepを使う |
| Headroom | headroomlabs-ai/headroom | 公式に許容される経路・課金・情報保持確認まではOFF |

## MCP・Tools

初期構成でMCPは追加しない。現行の安全管理下の必須MCPは維持。claude.aiアカウント経由のコネクタ・同期プラグイン・同期Skillは既定OFF（下記）。Context7/公式Docs/Playwright/Serena等はネイティブ機能で不足を確認してから試験。接続先、認証の扱い、送信データ、書込操作、依存、版、ライセンスをレビュー。stdio MCPはレビュー済みの固定パッケージを使用し、未確認の `npx ...@latest` を実行時に毎回起動しない。管理先はCLIの公式MCP設定。追加後に一覧・到達性・実ツール権限を確認。接続成功だけをツール実行成功にしない。

### Claude Code: 最小構成で起動し、必要なときだけ追加する

新しいセッションには、作業に必須のものだけを読み込む。追加の機能は、必要なセッションでだけ呼び出す。ローカル設定を初期化しても、claude.aiアカウント側の **コネクタ**（Gmail、Google Drive、Google Calendar、Claude Docs等）、**同期プラグイン**（`engineering@synced`、`productivity@synced`、`slack-by-salesforce@synced`。Slack/Linear/Atlassian/Notion等のMCPを同梱）、**同期Skill**（`anthropic-skills:*`、docx/pptx/xlsx/pdf/deep-research等）は自動で読み込まれるため、`~/.claude/settings.json` で明示的にOFFにする。

| 対象 | 既定 | 設定キー |
|---|---|---|
| claude.aiコネクタ | OFF | `env.ENABLE_CLAUDEAI_MCP_SERVERS = "false"` |
| claude.aiの同期プラグイン | OFF | `syncClaudeAiPlugins: false` と `enabledPlugins` の `"<name>@synced": false` |
| claude.aiの同期Skill（`anthropic-skills:*`） | OFF | `syncClaudeAiSkills: false` |
| 公式codex-plugin-cc（`codex@openai-codex`） | 導入済み・OFF | `enabledPlugins."codex@openai-codex": false` |
| 組み込みplugin-authoring | OFF | `enabledPlugins."cc-plugin-plugin-authoring@builtin": false` |
| 自動メモリー | OFF | `autoMemoryEnabled: false`（[04-WIKI](04-WIKI.md)） |
| 残すもの | ON | 組み込みの `cc-plugin-agents-md`（AGENTS.mdの読み込み）、`cc-plugin-privacy`、`cc-plugin-verbs`、Orcaが起動時に渡す `orca-agent-view`、承認済みのhook（rtk、Orca、herdr） |

2026-12-12にClaude Code 2.1.345で測った結果（`claude -p --output-format stream-json --verbose` のinit）: Skillは22個から2個（`design`、`doctor`）、プラグインは6個から4個、MCPは0個になった。起動時の入力トークンは約16.2kから約12.5kに減った。

適用手順（既存設定をバックアップしてから、`config/native/claude.settings.fragment.json` の該当キーだけをマージする。hooksと既存の `env` は残す）:

```sh
mkdir -p ~/.claude/backups && cp -p ~/.claude/settings.json ~/.claude/backups/settings.json.$(date +%Y%m%d-%H%M%S)
claude plugin disable engineering@synced
claude plugin disable productivity@synced
claude plugin disable slack-by-salesforce@synced
# syncClaudeAiSkills / syncClaudeAiPlugins / env.ENABLE_CLAUDEAI_MCP_SERVERS / autoMemoryEnabled / model をjqでマージ
claude mcp list                       # claude.ai / plugin: の行が無いこと
claude plugin list                    # 既定ONは上表の「残すもの」だけ
claude -p --output-format stream-json --verbose 'OK' | jq -c 'select(.subtype=="init")|{plugins:[.plugins[].name],skills,mcp:.mcp_servers}'
```

必要なときだけ使う（そのセッション限り。既定はOFFのまま）:

```sh
claude --settings '{"enabledPlugins":{"codex@openai-codex":true}}'        # Codexでのレビュー・委譲
claude --settings '{"env":{"ENABLE_CLAUDEAI_MCP_SERVERS":"true"}}'        # コネクタ
claude --settings '{"syncClaudeAiSkills":true}'                           # 同期Skill（docx等）
claude --settings '{"enabledPlugins":{"engineering@synced":true}}'        # engineering（productivityも同様）
```

継続的に必要になったら `claude plugin enable <plugin>` で戻し、`config/candidates.json` の該当候補を評価記録とともに `adopted` へ更新する。claude.ai側で切断・アンインストールすると全クライアントに影響するので、Claude Code側の既定OFFを優先する。追加のMCPやプラグインは、ソースのレビューとcommitの固定、効果の測定をしてから候補に載せる。

RTKの候補試験は公式 `rtk --version`、`rtk gain`、承認済みの同じコマンドの生出力と比較。エラーやテスト証拠を保存する。失敗を見落とさない。Headroomは既に稼働していても、設定の強制変更・OAuthの移譲をしない。Baselineは認められた非圧縮の経路を使い、企業必須のプロキシを解除しない。別試験用proxyの利用は公式規約と管理者承認がある場合のみ。Headroomの永続ルーティング、共有メモリ、モデルrouterを通常構成に導入しない。Google Antigravityは公式runtimeのみ。独立評価を加工済みコンテキストで行わない。

## Codexのコンテキスト管理

2026-12-12、CLI 0.177.1のユーザー設定とこの管理リポジトリでの実効設定を確認した。作業場所や起動元が異なる場合は再確認する。

| 対象 | 実際の構成 |
|---|---|
| 会話履歴と圧縮 | Codex標準。コンテキスト窓、[自動圧縮閾値](https://developers.openai.com/codex/config-reference/)、圧縮指示、個別ツール出力上限の独自指定なし。Project指示上限は32 KiB |
| 入力量 | RTK 1.3.0のPreToolUseフックを登録。対象コマンドの出力整理を補助する。ログは原本を保持し、最初の失敗、終了値、該当箇所を優先する |
| セッションをまたぐ知識 | ネイティブメモリの生成・参照はOFF。MarkdownのProject / Global Wikiを必要時に読む。キャッシュとWikiは別の仕組み |
| 追加機能 | 有効Skillは0件、[SSH Termのstagent連携は2026-12-12に解除済み](../wiki/verification/2026-12-12-claude-codex-routes.md)。外部の会話圧縮サービスや自動モデルルーターは追加していない |

同じ目的ならセッションを継続し、別件は分ける。圧縮前には目的、制約、証拠の位置、未解決点を残す。RTKの登録や[抜粋の予備試験](qualification/codex-baseline.md)だけから、実際のキャッシュ率やRTK単独の効果は判断できない。

## モデル・Effort

[作業別の選択例と根拠](../wiki/models/current.md)を必要時に参照する。親は選択を随時見直せる。利用可能なモデルと権限・契約の範囲を守り、役割や人数は固定しない。

`config/models.json` は選択候補であり、自動固定Roleや動的routerではない。

<a id="model-policy"></a>
### 利用範囲（人が決める部分）

旧ガイド v1.4 の第4.2節から、今も有効な取り決めだけを残した（2026-12-15）。範囲の中でどれを使うかは親が仕事ごとに選ぶ。

- **系列**　承認済みの系列は Claude Opus / Sonnet / Fable、Codex Astra / Sol / Terra / Luna、Antigravity Gemini Neon / Hydrogen / Carbon。系列内では公式に後継と確認できた最新版を追う。別系列（Haiku など）は勝手に加えない。
- **固定の例外**　GPT-6.1 Sol は XHigh だけを使う。提供終了しても別版・別Effortへ自動で移さない。最新Sol系列の High 以上は選ばない。Opus は Medium 以上。
- **状態**　`candidate` は実機・契約内・実効設定を確かめたうえで使える候補。`hold`（Fable、Carbon）は人が解除するまで通常利用も実験起動もしない。`unavailable` はAPIや別の提供元へ切り替えて補わない。
- **契約内利用**　実際の課金経路を確かめられない組合せは、評価のためでも起動しない。利用枠を使い切ったら、追加購入や従量APIへの切替ではなく、待つ・止める・許可済み候補に回す。Fable の解除は、管理画面で追加課金を無効にし、`/model` に `Requires usage credits` などの表示がないことを確かめ、人が承認してから、小さな対話試験1回で前後の利用状況を比べる。無人実行は別に確かめる。
- **新しい版**　版が変わったら[選び方の表](../wiki/models/current.md)の旧結果を分けて未検証に戻す。実行中の仕事のモデルを途中で無断で変えない。指定値と実効値（`/model`、セッション記録）が違う結果は比較から外す。

- Claude標準: Opus 5.5 Medium。FableはHold。解除には本人の承認と契約内利用の確認が必要。
- Codex標準: 6.3 Astra High（2026-12-13に利用者が決定。[比較](qualification/codex-astra.md)）。6.2 Sol Low/Medium/XHighと6.1 Sol XHighを比較候補として維持。AstraはLowからMaxまでを単独試験、UltraとPersistentを別条件で比較する。新しいモデルがすべての用途で優れているとは仮定しない。
- Antigravity: Gemini 4 Hydrogen / Neonを比較候補とし、CarbonはHold。実際のモデル名・effortは公式 `agy models` とselectorから取得する。`Low` が他社の同名設定と同じ推論量という前提は置かない。

測定するのは同じタスクに対する品質、時間、人間の負担、実際の利用枠、費用の有無。公開ベンチマークは候補選定の参考にするが、コーディングの得点を要件インタビューや独立レビューへ直結させない。本キットでは以前の数値を根拠なく再掲しない。最新のモデル/価格/ベンチマーク情報は公式資料とローカル実験によりWikiへ更新する。API換算額とサブスク利用枠を混同しない。

この端末の確認時点ではClaude CodeはPATH上にあり、Antigravityの `agy` は未検出。別CLIを使う際は起動元での利用可否と課金経路を確かめる。

タスクごとに人間または主担当が利用可能なモデルを選び、実際のモデルID/effortを記録。利用制限時の自動fallback、API購入、別アカウント切替は初期OFF。Macroのlaunch preferenceが無視された場合は未検証扱い。
