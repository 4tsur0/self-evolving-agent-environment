# 仕事に合わせたモデル・Effort・委譲の選び方

2026-12-13 JST ｜ Codex CLI 0.177.1 ｜ 親の既定は **GPT-6.3 Astra High**（2026-12-13に利用者が決定。Low・Mediumは簡単な試作、検索・コマンド実行などすぐ確かめられる作業、範囲が明確なworker向け。不十分ならHighへ上げる）。選択に迷うときに該当行だけ読む。[利用範囲](../../docs/autonomous-multi-agent-practices-v1.4.md#model-policy)と[設定候補](../../config/models.json)の中で、親が着手時にも途中でも選び直す。以下は初期仮説。タスク名だけで担当や手順は決まらない。

| 判断の手がかり | 試す価値のある選択 | 選び直す手がかり |
|---|---|---|
| 既知の場所の検索、ログ抽出、定型差分。正誤を機械判定できる | 既存の検索・テスト、または6.2 Sol Low | 誤抽出や例外漏れなら原本と突合。条件の解釈に推論が要るならSol Medium |
| 小さな修正、回帰テスト追加、同型の変更が多数 | Sol Low / Medium。分離できる単位なら並列も候補 | 同じ変更でも広い互換性判断が要るならAstra Medium。Solで文脈が揃っていればXHighも比較 |
| 短い調査だが曖昧な依頼や複数資料の読み合わせがある | Astra Low、または文脈を持つ親のMediumで続行 | 目的が曖昧ならまず確認。短い仕事のために新しい担当に説明し直す負担も数える |
| 仕様の矛盾、複数層の不具合、設計上のトレードオフ | Astra Medium。反例や依存を見落とすならHigh、必要に応じXHigh | 見落としの影響が大きければ初めから十分な深さを選ぶ。Maxは追加の検証価値があるときに比較 |
| 独立した反証、設計案の比較、別観点の資料調査 | 親が続行、Codexの子、Claude Code、Geminiを使うAntigravityのいずれも選択肢 | 期待する新しい証拠、利用枠、受け渡し負担、利用可能な公式経路を比較。別の担当に先行結論を与えない方がよい場合もある |

**調整の目安**　十分な能力があるモデルで、合否を判定しやすい仕事には低めのEffortを試す。既存のテスト・検索・原典で確かめ、合格なら完了。推論不足なら同じモデルで許可範囲内のEffortを上げて再検証する。それでも残る不足に効くツールやSkillを個別に検討する。情報不足や環境不備は原因を直接直す。全段階を通る必要はない。必要な検証を後回しにしない。

**委譲は別の判断**　親が続けるより効率がよいと見込めるとき（受け渡し・説明し直し・確認の負担を含める）だけ選ぶ。強制も禁止もしない。親が修正しながら、独立した再現条件の調査を子に、別案の検討を他の公式CLIに渡せる。最初の失敗を待つ必要はない。同じファイルや仮説を何度も共有するなら親が続ける。分担時は範囲、合格条件、根拠の所在を渡し、親が結果を統合して確認する。Ultraは自動委譲、Persistentは長時間継続を含むため、単独Effortの次段として扱わない。

**例**　複数モジュールのテストが落ちているとき、親が修正方針を考えながら、Sol Lowの子に最初の失敗と再現条件だけを調べてもらえる。調べる対象が既に分かっていれば親がそのまま読む。別の設計仮説を独立に検討する価値が高ければClaude CodeやGeminiを選べる。子にモデルとEffortを指定できる環境では両方を確認する。[Codexの継承](https://developers.openai.com/codex/subagents/)に任せると親と同じ設定になる場合があり、分担だけで低コストになる保証はない。

## 公式の開始目安（2026-12-13）

[モデル別の原文と実測の比較](../../docs/qualification/official-model-guidance-2026-12-13.md)。候補・保留・契約条件は従来どおり。API既定値をCLIに転記せず、実機で選べる範囲を確認する。

- [Codex](https://developers.openai.com/codex/learn/best-practices)　通常は6.2 Sol、パッケージ横断は6.3 Astra。どちらもクライアント初期値から。6 Lunaは限定した反復作業でHigh開始推奨。6.1 Solは複雑な実装、Terraは画面・文章向き。明確な小仕事はLow、複雑な修正はMedium〜High、長期はXHighの実益を比較。
- [Claude](https://docs.claude.com/en/docs/build-with-claude/prompt-engineering/claude-prompting-best-practices)　5.5の実装はOpus・HaikuでMedium、Sonnetも仕様が明確ならMedium、長期・難問ならHigh。Haikuで検証漏れがあれば実行するチェックを指定。Fable 5.2は保留（APIでは対話実装Medium、長期High）。
- [Antigravity](https://antigravity.google/docs/models/)　Gemini 4は保守にHydrogen、各段階で深い推論が必要ならNeon（Carbonは保留）。既定Medium。Highで足りない多段問題に限りNeon・HydrogenのExtraを比較。

## 必要十分の意味と時間の指示（2026-12-13）

- 「最小限」は不要な説明を省くことで、急がせることや品質を下げることではない。求められる品質に応えられる最小のモデル・Effortを選ぶ。
- じっくり実装する作業には「必要な時間をかけて仕上げ、確かめる」と伝える。Codexの責任者による助言として、「2分で」と「20分かけて丁寧に」で結果が変わるという二次報道がある（[記事](https://theindependentai.com/news/2026-12-13/time-budget-prompts-gpt-6-3)。公式ガイドには無い）。文言による途中終了の因果は未検証。
- 公式の目安（[推論ガイド](https://developers.openai.com/api/docs/guides/reasoning?site_locale=en)）: Lowは道具の利用・計画・検索、Mediumは計画・複雑な推論・判断、Highは複雑なデバッグ、XHighは長時間の実行。第三者のベンチマーク（Artificial Analysis）では、AstraのLowとMediumの差が最も大きく、HighとXHighは同等。
- 文脈: Codexの既定の文脈はAstraで272,000トークン（`~/.codex/models_cache.json` の `context_window`、[Codex models](https://learn.chatgpt.com/docs/models)）。API料金では1回の入力が272,000を超えるとその回全体が長文脈料金（[モデルカード](https://developers.openai.com/api/docs/models/gpt-6.3-astra?site_locale=en)）。ChatGPTログインの個人枠に同じ段差があるかは未確認。`model_context_window` を上げない。

## 根拠と限界

- **資料**　[第三者比較](../../docs/qualification/codex-astra.md)ではMedium同士でAstraがModelDialの総合点で優勢、SolがCodex Radarの5課題で僅差で優勢。用途別の割当はまだ仮説。
- **観測**　[同じ小規模な修正](../../evals/cases/coding-regression/task.md)で[Sol Medium](../../docs/qualification/codex-baseline.md)と[Astra Medium](../../docs/qualification/codex-astra.md)は各1回、双方とも判定テスト6件合格。利用枠の優劣は未測定。別ハーネスでの優位性も未検証。[retry-traceの各3回](../verification/2026-12-13-instruction-depth-retry-trace.md)では9構成すべてが短い指示で3/3合格し、Lunaは指示に関係なく同じ誤りで時々不合格になった。「弱いモデルほど詳しい手順」は未支持で、指示の厚さはモデルごとに実測して決める。同じモデル・Effortの同時実行は、試験した9構成とも[4本まで](../verification/2026-12-13-codex-concurrency.md)は遅延・再接続なし（上限は `config/models.json` の `max_parallel`）。
- **コスト**　[公式のStandardクレジット表](https://learn.chatgpt.com/docs/pricing?codex-pricing-plans=individual)では、同量の通常入力・キャッシュ入力・出力の各単価はAstraがSolの4倍。契約内の枠消費や完了までの費用にこの倍率は適用しない。親子・再試行・引き継ぎを含む合格1件あたりの枠、人の手戻り、経過時間を別々に比較する。
- **更新**　次の類似作業ではProjectの `wiki/lessons.md` を優先する。成功・失敗の条件と反例は[記録方法](../../docs/04-WIKI.md#model-lessons)に沿って残す。承認済みの一般化だけをこの表に反映し、根拠のリンクと日付を更新する。版や環境が変わったら旧結果を分け、未検証に戻す。

[汎用コーディング10課題の構成別実測](../verification/2026-12-13-generic-task-min-config.md)を参照。
