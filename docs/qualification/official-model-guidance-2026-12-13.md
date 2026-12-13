# モデル別の指示と推論量をどう選ぶか

全行の取得日は **2026-12-13 JST**。参照した各ページの取得本文には公開・更新日の明示なし。表のリンクは公式入口またはそこから辿った公式ページ。Claude Platform Docs、ChatGPT Learn、Google AI Studioへの公式転送を含む。APIの設定は比較資料であり、契約内CLIでの提供や実効値は別途確認する。

## Anthropic

### 指示と世代差

| 要点 | 公式ページ（タイトル・URL） | 原文抜粋 |
|---|---|---|
| 指示には理由を添える。形式や語調を揃える例は関連性と多様性を重視し、複雑な入力はXMLで区切る。 | [Prompting best practices](https://docs.claude.com/en/docs/build-with-claude/prompt-engineering/claude-prompting-best-practices) | “XML tags help Claude parse complex prompts unambiguously” |
| 例示を使う場合の目安は3〜5件。 | [Prompting best practices](https://docs.claude.com/en/docs/build-with-claude/prompt-engineering/claude-prompting-best-practices) | “Include 3–5 examples for best results.” |
| Fable 5.2への移行時は旧世代の常時委譲指示が過剰な委譲を生まないか再評価。 | [Prompting Claude Fable 5.2](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5-2) | “some instructions and interventions designed for earlier models raised cost, caused side effects, or no longer had an effect.” |

### モデル別の思考量と完了条件

| 要点 | 公式ページ（タイトル・URL） | 原文抜粋 |
|---|---|---|
| APIではLowは速度、Mediumは均衡、Highは難しい推論、XHighは長期、Maxは消費を許容する場合。Opus・Haiku 5.5はMedium、Sonnet 5.5・Fable 5.2はHighが既定。 | [Effort](https://docs.claude.com/en/docs/build-with-claude/effort) | “Claude Opus 5.5 and Claude Haiku 5.5 default to medium.” |
| Opus 5の指示を起点に5.5では常時思考をMediumから評価。短答指定よりEffortを下げ、XHigh・Maxは改善を測って選ぶ。 | [Prompting Claude Opus 5.5](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-5) | “Reserve `xhigh` and `max` for work where you’ve measured a quality gain.” |
| Sonnet 5の設定を再評価。5.5の実装は明確ならMedium、難問・長期はHigh。途中停止や作業の広げすぎには完了条件と範囲を明示。 | [Prompting Claude Sonnet 5.5](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-sonnet-5-5) | “start at `medium` for well-specified tasks and move to `high` for harder or longer ones.” |
| Haiku 4.5からは思考過程の出力要求を外す。5.5は短いツール作業にLow、実装にMedium、長期・厳密な遵守にHigh。 | [Prompting Claude Haiku 5.5](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-haiku-5-5) | “Use it for chat, short tool tasks, and simple, high-volume requests.” |
| HaikuのLow・Mediumで検証を飛ばす場合、変更を実際に通るチェックを指定。 | [Prompting Claude Haiku 5.5](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-haiku-5-5) | “sometimes reports a code change as done without running a check.” |
| Fable 5.2は5.1の設定を再評価。Lowは明確な短件、Mediumは対話実装、Highは長期。低めで早期終了する場合に完了までの条件を補う。 | [Prompting Claude Fable 5.2](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5-2) | “The model is more likely to stop early at lower effort levels.” |

### Claude Codeの文脈・計画・委譲・切替

| 要点 | 公式ページ（タイトル・URL） | 原文抜粋 |
|---|---|---|
| CLAUDE.mdは各200行未満が目安。局所的な規約はパス別に分離。 | [How Claude remembers your project](https://code.claude.com/docs/en/memory) | “target under 200 lines per CLAUDE.md file.” |
| 独立したツール呼出しは並列化できる。一斉実行による負荷にも注意。 | [Prompting best practices](https://docs.claude.com/en/docs/build-with-claude/prompt-engineering/claude-prompting-best-practices) | “Claude’s latest models run independent tool calls in parallel.” |
| 自律作業には成否を返すテストを渡す。 | [Best practices for Claude Code](https://code.claude.com/docs/en/best-practices) | “Give Claude something it can run that comes back pass or fail.” |
| Claude Codeの子は独立した文脈と専用system promptを持ち、役割ごとにmodelとeffortを指定可能。利用枠は共通。 | [Create custom subagents](https://code.claude.com/docs/en/sub-agents) | “Each subagent runs in its own context window with a custom system prompt” |
| 着手前に案を確認したい変更はPlan modeで調査と提案を先に行う。 | [Common workflows](https://code.claude.com/docs/en/common-workflows) | “Claude reads files and proposes a plan before starting the work.” |
| 多くのプランではOpus 5.5 Medium。会話が長くなると自動圧縮する。 | [Best practices for Claude Code](https://code.claude.com/docs/en/best-practices) | “It compacts the conversation as it grows.” |
| 親の起動時には --append-system-prompt で個別に補足可能。 | [CLI reference](https://code.claude.com/docs/en/cli-reference) | “Append custom text to the end of the default system prompt” |

## OpenAI

### 指示・世代差・モデル選択

| 要点 | 公式ページ（タイトル・URL） | 原文抜粋 |
|---|---|---|
| 目標・関連資料や例・制約・完了条件を渡す。6.2 Solは日常作業、6.3 Astraはパッケージ横断。両者はクライアントの初期値から、6 LunaはHighから。 | [Best practices](https://developers.openai.com/codex/learn/best-practices) | “For GPT-6 Luna, start with High.” |
| 6.3 Astraへの移行は既存指示から。書式・スタイル等の包括指示を一つずつ外し同条件で比較。無人作業は検証方法を指定し手段に裁量を残す。 | [Using GPT-6.3](https://developers.openai.com/api/docs/guides/latest-model?model=gpt-6.3-astra) | “Try removing broad instructions about formatting, coding style, and frontend design one at a time.” |
| 6.2 Solは元から簡潔。重ねた短答指定を見直し、読者と完了確認を明示。 | [Using GPT-6.2](https://developers.openai.com/api/docs/guides/latest-model?model=gpt-6.2-astra) | “The model’s writing tends to be more concise and direct by default.” |
| APIで応答の語調や正答例を明示できる。 | [Prompt engineering](https://developers.openai.com/api/docs/guides/prompt-engineering?api-mode=responses) | “including tone, goals, and examples of correct responses.” |

### 推論量と用途

| 要点 | 公式ページ（タイトル・URL） | 原文抜粋 |
|---|---|---|
| 6.1 Solは複雑な実装や画面操作。APIはLow〜Max、既定Medium。 | [GPT-6.1 Sol Model](https://developers.openai.com/api/docs/models/gpt-6.1-sol) | “Use GPT-6.1 Sol for complex coding, computer use, and professional work.” |
| 6.1 Terraは図面読解・画面操作・文章。APIはNone〜Max、既定Medium。 | [GPT-6.1 Terra Model](https://developers.openai.com/api/docs/models/gpt-6.1-terra) | “interpret technical drawings, act on application screens, or draft and revise text.” |
| 6 Lunaは反復する限定作業。APIはNone〜Max、既定Medium。 | [GPT-6 Luna Model](https://developers.openai.com/api/docs/models/gpt-6-luna) | “GPT-6 Luna is our most efficient model for focused, high-volume tasks.” |
| APIのLowは速度優先、Mediumは計画と判断、Highは難しいデバッグ、XHighは長期で実益がある場合、MaxはXHighと比較。6.2 SolはNone不可。 | [Reasoning models](https://developers.openai.com/api/docs/guides/reasoning) | “Only use when your evals show a clear benefit that justifies the extra latency and cost.” |
| 6.3 AstraのAPIで固定値はLow〜Max。Persistent使用時は固定値を省く。 | [GPT-6.3 Astra Model](https://developers.openai.com/api/docs/models/gpt-6.3-astra) | “Omit reasoning effort when you use persistent reasoning.” |

### Codexの文脈・計画・委譲・切替

| 要点 | 公式ページ（タイトル・URL） | 原文抜粋 |
|---|---|---|
| Codexのプロジェクト指示は合計で既定32 KiB。 | [Custom instructions with AGENTS.md](https://developers.openai.com/codex/guides/agents-md) | “the limit defined by `project_doc_max_bytes` (32 KiB by default)” |
| AGENTS.mdには実際の検証方法などを短く残し、詳細は参照。複雑な変更は計画、長い会話は /compact を利用可能。 | [Best practices](https://developers.openai.com/codex/learn/best-practices) | “A short, accurate `AGENTS.md` is more useful than a long file full of vague rules.” |
| 独立した調査・テストは並列化。子にdeveloper_instructionsとモデル・Effortを設定でき、両方未指定なら原則継承。 | [Subagents](https://developers.openai.com/codex/subagents) | “Run specialized subagents in parallel for exploration, tests, or log analysis.” |
| CLIの --profile でモデルと指示を含む設定層を明示選択できる。 | [Advanced Configuration](https://developers.openai.com/codex/config-advanced) | “Use top-level config keys in the profile file” |
| developer_instructionsは追加。model_instructions_fileは組み込み指示の置換なので安易に使わない。 | [Configuration Reference](https://developers.openai.com/codex/config-reference) | “Additional developer instructions injected into the session” |
| 実装後に該当テストと結果確認を依頼する。 | [Best practices](https://developers.openai.com/codex/learn/best-practices) | “run the relevant checks, confirm the result, and review the work before you accept it.” |
| model_verbosityの説明はGPT-5向け。GPT-6系の推論量から回答の長さを決めつけない。 | [Configuration Reference](https://developers.openai.com/codex/config-reference) | “Optional GPT-5 Responses API verbosity override” |

## Google

### 指示と世代差

| 要点 | 公式ページ（タイトル・URL） | 原文抜粋 |
|---|---|---|
| 規約やテストコマンドはGEMINI.md等に置き、依頼には対象・合否・検証手段を記す。 | [Prompting and instructions](https://antigravity.google/docs/learn/prompting/) | “The specific goal, target files, and acceptance criteria for the task in front of you.” |
| API一般は少数例を推奨。簡潔で説得調を避け、XMLかMarkdownに統一する助言はGemini 3向け。 | [Prompt design strategies](https://ai.google.dev/gemini-api/docs/prompting-strategies) | “We recommend to always include few-shot examples in your prompts.” |
| Neonでは3.8 Flashと違い入力・思考・出力で枠を共有。ツールは生JSON出力を指示せずネイティブ定義を使う。 | [What's new in Gemini 4 Neon](https://ai.google.dev/gemini-api/docs/whats-new-gemini-4-neon) | “Neon shares one 1,048,576-token window across input, thinking, and output tokens” |

### Gemini 4の用途と思考量

| 要点 | 公式ページ（タイトル・URL） | 原文抜粋 |
|---|---|---|
| AntigravityのGemini 4は日常保守にHydrogen、各段階の深い推論にNeon・Carbon。3種ともMedium既定、Low・Highに加えてNeon・HydrogenにExtra。 | [Choose a model](https://antigravity.google/docs/models/) | “Gemini 4 Neon and Gemini 4 Hydrogen add a fourth level labeled `Extra`” |
| APIではLowは低遅延、Mediumは対話実装（Carbon既定）、Highは複雑な実装（Neon・Hydrogen既定）、XHighはHighで足りない多段問題。 | [Gemini thinking](https://ai.google.dev/gemini-api/docs/thinking) | “Reserve for hard, multi-step coding and agentic problems where `high` falls short” |
| HydrogenのXHighは時間とトークンを多く使い、簡単な依頼では考えすぎる場合がある。 | [What's new in Gemini 4 Hydrogen](https://ai.google.dev/gemini-api/docs/whats-new-gemini-4-hydrogen) | “can cause overthinking on simpler prompts.” |

### Antigravityの文脈・計画・委譲・切替

| 要点 | 公式ページ（タイトル・URL） | 原文抜粋 |
|---|---|---|
| 展開後1ファイル24,000バイトまで。グローバル・常時規則は計20,000トークン。model_decisionは説明に応じた読込。 | [Rules](https://antigravity.google/docs/rules-workflows/) | “The agent reads the full rule on demand when your task matches the description.” |
| 複雑な変更は探索・計画・実行に分け、ローカルでテスト。節目で /compact。 | [CLI best practices - Antigravity CLI](https://antigravity.google/docs/cli/best-practices/) | “Compact between milestones with `/compact`” |
| 並列の子は親の履歴を引き継がない。Markdown本文がsystem promptで、modelはinherit・flash・proの区分。 | [Custom subagents](https://antigravity.google/docs/subagents/) | “does not inherit the parent’s existing conversation history” |

## 3社の共通点

合否を実行可能な形で示し、独立した調査を分け、深い推論による改善と待ち時間を比べる。複雑な作業では計画や検証方法を共有する。常設指示には繰り返し必要な情報を残す。

## 違いと確認範囲

- Anthropicはモデルごとに思考量を再調整し、OpenAIは移行時に広い指示を一つずつ減らす比較を勧める。Googleの一般的な例示推奨は、Gemini 4全機種の常設ファイルに例を入れる根拠にはならない。
- CodexのLunaは開始推奨HighとAPI既定Mediumが異なる。AntigravityのExtraはCLIでXHighに相当する。推論量の同名段階を製品間で換算しない。
- 役割・プロファイルで指示とモデルを組にできる範囲は上表の通り。親のモデル名だけで任意の指示ファイルに自動切替する仕様は3社とも今回確認できず。Antigravityのmodel_decisionは作業内容で選ぶ。CodexとAntigravityの並列委譲から単一エージェント内の同時ツール数は推定できない。
- 6.1 Sol・Terra・6 LunaやGemini 4各機種で別々のXML書式・語調を要求する資料は確認できず。6.3 Astra・6.2 Solの開始値はクライアント依存として扱う。

## 手元の計測との比較

以下はCodex CLI 0.177.1の観測。公式推奨の検証範囲は限定的で、他社には外挿しない。

| 観測 | 解釈・仮説 |
|---|---|
| [汎用10課題](../../wiki/verification/2026-12-13-generic-task-min-config.md)は短い指示で265/268合格。 | この範囲では短い依頼を起点にできそう。詳しい依頼との優劣は未測定。 |
| [retry-trace](../../wiki/verification/2026-12-13-instruction-depth-retry-trace.md)は短い指示で9構成とも3/3。Lunaは手順付きで1/3、[同時実行試験](../../wiki/verification/2026-12-13-codex-concurrency.md)では短い指示でも7/11、汎用10課題でも不合格2件。Lunaは全試験でEffort未指定（クライアント初期値）。 | 手順追加が常に有利とは言えない。Lunaの不安定さは公式の開始推奨Highを使っていないことが一因の可能性（仮説）。次はLuna Highで同じ課題を比較する。 |
| [同時実行99回](../../wiki/verification/2026-12-13-codex-concurrency.md)では同一構成を4本まで実行できた。別試験ではSolの再接続あり。 | 独立した作業を分ける候補。4本は公式上限でも他環境の保証でもない。 |

## 変更と見送り

- この調査票を新設し、[Wiki索引](../../wiki/index.md)と[ログ](../../wiki/log.md)に各1行追加。[短い常設指示から詳細を参照する方針](https://developers.openai.com/codex/learn/best-practices)に合わせた。
- [選択表](../../wiki/models/current.md)に上記3社のモデル別開始目安を追加。[依頼例](../03-HUMAN-AND-MICRO.md)の導入を、[Astraの削減比較](https://developers.openai.com/api/docs/guides/latest-model?model=gpt-6.3-astra)と[Haikuの検証漏れ対策](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-haiku-5-5)、retry-traceに沿って修正。
- [共通指示](../../config/global/instructions.md)と未適用の `~/.codex/AGENTS.md` 案（scratchの `live-edits.diff`）は各1行置換、純増0。[Codexのモデル別開始推奨](https://developers.openai.com/codex/learn/best-practices)を優先し、低めを試す条件を簡単で確認しやすい作業に絞った。
- `~/.claude/CLAUDE.md` は既に短くWikiを参照し、[メモリ指針](https://code.claude.com/docs/en/memory)と整合。Geminiのグローバルファイルは存在せず新設しない。両CLIの役割4件は上表の役割別指定と矛盾せず維持。モデル別テンプレート、推論値の固定、自動委譲、API経路、保留中のFable・Carbonの試用は追加しない。
