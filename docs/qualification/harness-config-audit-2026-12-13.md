# Orca・Codex・Claude Code の設定監査

2026-12-13 JST。Orca 1.4.308、codex-cli 0.177.1、Claude Code 2.1.345（各 `--version`）。対象はこの端末のユーザー設定、このリポジトリ直下とローカルのCLI。ネットワーク、モデル呼び出し、子の起動、実設定の変更は行っていない。Claudeの `env` はキー名のみ確認した。契約・実消費・起動直後のツール一覧・実効モデルは今回未測定。

**結論**　Codexの上限と継承方針は設計どおり。Claudeの共通指示は予算配分を明示しているが、ネイティブ委譲の判断とモデル選択の案内が抜けている。両CLIに専用の子定義はなく、設計上も任意。Orcaでは起動ごとに仕様を選べる。実機に一括適用する変更はない。

## 設計との差分

行番号は監査時点。[v1.4](../autonomous-multi-agent-practices-v1.4.md)の節番号、[最小起動の方針](../context-cache-and-lazy-loading.md#cli)、[Phase 2](../phase2-context-optimization-oss-guide.md) 95–107行、[設定例](../../config/native/)、[共通指示](../../config/global/instructions.md)と照合した。

| 設定 | 文書 | 実機・証拠 | 対応 |
|---|---|---|---|
| Codex 親と子の上限 | v1.4 §6.2、`codex.config.fragment.toml:3–8` | `~/.codex/config.toml:1–3,237–239` で `model="gpt-6.3-astra"`、`model_reasoning_effort="medium"`、`[agents]` の `enabled=true`、`max_concurrent_threads_per_session=4` | 一致。旧名 `max_threads` を併記しない。4は起動人数の指定ではない |
| Codex 子の既定 | §6.2 は親から継承、Sol Medium固定は比較用 | 同237–240行に `default_subagent_model` と `default_subagent_reasoning_effort` なし。`codex features list` は `multi_agent deprecated true`、`multi_agent_v2 stable false` | 継承を維持。旧フラグを追加しない。比較用の固定は下記の要承認事項 |
| Codex 委譲と専用指示 | §6.1、§6.3。標準の子を優先し専用定義は任意 | `~/.codex/AGENTS.md:10–13` に委譲・モデル案内・予算配分あり。`~/.codex/agents/`、`.codex/agents/`、`~/.codex/*.config.toml` なし。設定に個別role、`developer_instructions`、`model_instructions_file` なし | 常設分は維持。役割の配置は要承認 |
| Codex 最小起動 | [05](../05-TOOLS-AND-MODELS.md#codexのコンテキスト管理) 116–121行。自動メモリーOFF、不要なSkillを外し標準圧縮 | `config.toml:54–56,73–235` で `features.memories`、生成・参照ともfalse、登録Skill 40件すべて無効。hooksは有効で、58–69行のアプリ別設定は承認方式のみ。ユーザー設定に `mcp_servers`、圧縮閾値、指示上限の指定なし。`codex features list` で `mcp_lazy_stdio_startup stable true`、`tool_search removed false` | 変更不要。stdio起動の遅延だけからツール定義量や接続数は判定できない |
| Claude 親と子 | §5.1–5.2、`config/native/README.md:3`。Opus 5.5 Medium、子の一律固定なし | `~/.claude/settings.json:2–10` は `model="claude-opus-5-5"`。全体に `effortLevel`、`agent` なし。envに `CLAUDE_CODE_SUBAGENT_MODEL`、`CLAUDE_CODE_EFFORT_LEVEL` なし。`~/.claude/agents/`、`.claude/agents/` なし | モデル一致。Mediumの実効値は不明。起動時に `--effort medium` を添え、`/effort status` と子の実行情報を確認。任意の役割は要承認 |
| Claude 常設指示 | 共通指示7–11行、§5.1、§10、[予算配分](../../config/policy.json) | `~/.claude/CLAUDE.md:1–9` にRTK、Wiki、承認、作業場所、Codexへの予算配分あり。ネイティブ委譲の選択、`wiki/models/current.md`、最初の失敗を残す指示はなし。プロジェクトの `CLAUDE.md:1` は `@AGENTS.md` | 要承認の短い追記案を下記に示す。重い作業をCodexに渡す現行方針は維持 |
| Claude 最小起動 | [05](../05-TOOLS-AND-MODELS.md#claude-code-最小構成で起動し必要なときだけ追加する) 72–82行、`claude.settings.fragment.json` | `settings.json:10,215–220,231–233` で5プラグイン、両同期、自動メモリーがfalse。断片にない `disableBundledSkills=true` も設定。11–214行にrtk・Orca・herdr関連hookあり | 既存設定を保存。断片で全置換しない。前日のSkill 2件・MCP 0件は今回の実測に含めない |
| Claude コネクタ・遅延読込 | 05の74行はコネクタOFF、最小起動方針は公式Tool Search優先 | `settings.json:2–8` に `ENABLE_CLAUDEAI_MCP_SERVERS` あり、`ENABLE_TOOL_SEARCH` なし。値・接続状態は未確認。`CLAUDE.md:1` の `@RTK.md` とプロジェクトの参照は開始時に読む | 承認済みの起動時に `/context` と接続一覧を確認。任意資料は参照先だけ残す。認証・hookを省く `--bare` は使わない |
| Orca 委譲の深さ | §4.3の主セッション2〜3、入れ子1は初期候補。通常のネイティブ委譲は1〜2子から | 今回のOrca配信文「SUB-DISPATCH」は上限2。両起動コマンドのhelpに深さ指定なし。GUI保存値は未確認 | 差は運用目安と配信上限の違い。今回は再委譲なし。Codexの4とは別に管理 |
| Orca 最小起動と指示 | §3.4、§4の460–466行、[03](../03-HUMAN-AND-MICRO.md#3社の連携)。必要な問いと証拠だけ渡す | `orca orchestration worker-start --help` に `--spec`、`--spec-file`、`--task`。`orca agent launch --help` に `--prompt`。両方ともモデル別指示の自動選択、Skill・MCPの遅延設定は見当たらない | 対象パス、合否、権限と停止条件だけを渡し、起動後の読込は各CLIで管理 |

## モデルと指示を一緒に選ぶ方法

- **Codex の親**　`codex --help` と `codex exec --help` の `-p, --profile <CONFIG_PROFILE_V2>` は、ユーザー設定に `$CODEX_HOME/<名前>.config.toml` を重ねる。例えば `codex exec -p routine '<依頼>'` では `routine.config.toml` のトップレベルに `model`、`model_reasoning_effort`、`developer_instructions` を置く。役割の `name`、`description` は転記しない。`-m` 単独でプロファイルを選ぶ機能はhelpにない。`-c` は非推奨。`model_instructions_file` は基底指示の置換に関わるため追記用途では使わない。[設定リファレンス](https://learn.chatgpt.com/docs/config-file/config-reference)
- **Codex の子**　[§6.3の形式](../autonomous-multi-agent-practices-v1.4.md#63-標準agentと任意のcustom-agent)で `agents/<名前>.toml` ごとにモデル、Effort、`developer_instructions` を指定する。親は役割名を選ぶ。単にモデルを変えても役割本文は選ばれない。[Subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)
- **Claude Code**　[子の定義](https://code.claude.com/docs/en/sub-agents)はMarkdownの先頭に `name`、`description`、`model`、`effort`、`tools` を置き、本文を子への指示にする。`claude --help` の `--agents` は一時定義のJSON（ファイル指定は `--print` 時）、`--agent` は現在のセッションの担当指定。`claude agents --help` はバックグラウンドセッション管理。親への追記は `claude --model claude-opus-5-5 --effort medium --append-system-prompt '根拠の位置を示す'`。本文だけのファイルなら `--append-system-prompt-file <file>` を選ぶ。後者はhelp内の `--append-system-prompt[-file]` と `claude --append-system-prompt-file /dev/null --help` の終了0で構文を確認した。
- **Claude の出力スタイル**　`~/.claude/output-styles/` と設定の `outputStyle` は未使用。導入バイナリの案内は `/config` の Output style を指定し、旧 `/output-style` は廃止。応答方針を選ぶ機能でモデル別の対応表は確認できない。常設スタイルを追加せず、必要な書式を依頼に含める。[Output styles](https://code.claude.com/docs/en/output-styles)
- **Orca**　`worker-start` は `--task`、`--spec`、`--spec-file <path|->` の一つを選ぶ。新規 `--agent codex` または `--agent claude` に `--model <id> --effort <level>` を組み合わせる。両方とも既存の `--terminal` とは併用不可。`agent launch` は `--agent` と `--prompt` で通常起動する。どちらも `--effort` には `--model` が必要。ネイティブ役割名を渡す専用オプションは両helpにない。

### ローカル検査の限界

Codex配布ディレクトリに独立した設定リファレンスは見当たらない。バイナリの診断文字列に役割の非空 `name` と `developer_instructions` の検査あり。リポジトリ内の一時 `CODEX_HOME` で以下を確認した。リンク先は既存資料の参照先で、今回オンライン照合していない。

- `codex --strict-config features list` は非対応で終了1。`codex app-server --strict-config --print-startup-config` は未知キーで1、トップレベルの `developer_instructions`、`model_instructions_file`、`[agents]` の旧名と比較用キーは個別に0。壊れた役割ファイルでも0なので、これを子の動作確認には使えない。
- 同じ検査に `--profile` を付けると非対応で1。`codex --profile probe mcp list` はサーバー未登録の一時環境で `probe.config.toml` の構文不正で1、モデル・Effort・指示を置いた場合は0。プロファイル読込の確認までで、指示の優先順位や生成結果は未検証。

## 実機に反映する場合の承認単位

[承認方針](../../config/policy.json)に従い、以下はすべて未適用。既存の設定・認証・権限・hookを保持する。モデル・Effortは公式の契約内経路で選択可能な場合だけ使う。

1. **共通指示の補足**　`~/.claude/CLAUDE.md` への追記案は「必要時に Global の wiki/models/current.md を参照し、承認済みの契約枠と予算配分の範囲でモデル・Effort・ネイティブ委譲を選ぶ。原本、最初の失敗、終了値を残す。」
2. **必要な役割のみ**　下表のリンク先を同名で追加する。各ファイルの `name` は拡張子を除いた名前。説明・指示の正確な値はリンク先に一本化する。

| 追加先 | model | Effortと指示 |
|---|---|---|
| [~/.codex/agents/goal-review.toml](../../config/native/codex-agents/goal-review.toml) | `gpt-6.3-astra` | `model_reasoning_effort="medium"`、`developer_instructions` |
| [~/.codex/agents/routine-check.toml](../../config/native/codex-agents/routine-check.toml) | `gpt-6.2-sol` | `model_reasoning_effort="low"`、`developer_instructions` |
| [~/.claude/agents/goal-review.md](../../config/native/claude-agents/goal-review.md) | `claude-opus-5-5` | `effort: medium`、`tools: Read, Glob, Grep`、本文 |
| [~/.claude/agents/routine-check.md](../../config/native/claude-agents/routine-check.md) | `claude-sonnet-5-5` | `effort: medium`、`tools: Read, Glob, Grep`、本文 |

3. **別試験のみ**　役割や起動時に個別指定しない子の既定をSol Mediumにする比較には `~/.codex/config.toml` の既存 `[agents]` に `default_subagent_model="gpt-6.2-sol"` と `default_subagent_reasoning_effort="medium"` を追加する。今回の[指示の比較](../../evals/plan-instruction-depth.md)には不要。親のプロファイル新設も別途承認対象。Orcaへの永続設定変更は提案しない。
