# Global Wiki log

- 2026-12-09: 4層+2の初期設計と記事の知見を記録。実機テスト・比較実験は未実施。
- 2026-12-12 · [Markdown運用手順](../docs/04-WIKI.md)と検査方法を索引に追加。Project固有の情報は各Projectで管理する。
- 2026-12-12 · [モデルと委譲の選び方](models/current.md)を追加。既存の比較資料と回帰試験を参照し、作業別の選択例は仮説として記載。
- 2026-12-12 · [Claude Code・Codexの連携、最小起動、worktreeでの受け渡し](harness/claude-codex-collaboration.md)を追加。呼び出し経路、承認を転送するフックで入れ子の非対話実行が止まる問題、最小起動の設定キー、worktree間でのローカルコミットによる受け渡しを記録。小規模な実測。
- 2026-12-12 · [Claude Code・Codex相互呼び出しと最小起動の検証](verification/2026-12-12-claude-codex-routes.md)を追加。stagentの承認転送が230秒の待機の原因だったこと、連携解除後の双方向テスト、codex-plugin-ccの確認、起動時の読み込みの削減を記録。
- 2026-12-12 · [検証記録](verification/2026-12-12-claude-codex-routes.md)を更新。stagentのpurgeが完了し、プロセス・ファイル・設定に残りが無いことを確認。
- 2026-12-13 · [指示の詳しさの予備試験](verification/2026-12-13-instruction-depth-pilot.md)を追加。18回全合格、手順付きはトークンを7/9組で削減し、範囲外ファイルを防いだ。6.2 Solの遅延は通信再試行。
- 2026-12-13 · [retry-traceでの指示の詳しさ比較](verification/2026-12-13-instruction-depth-retry-trace.md)を追加。54回中53回合格、失敗はLuna＋手順付きの2回。判定規則により既定は短い指示のまま。
- 2026-12-13 · [retry-traceの記録](verification/2026-12-13-instruction-depth-retry-trace.md)を訂正（実行は4並列）し、6.2 Solの再接続の調査を追加。並列で動く6.2 Solが多いときだけ起き、Astraでは起きない（相関、未検証）。
- 2026-12-13 · [Codexの同時実行数](verification/2026-12-13-codex-concurrency.md)を追加。9構成とも4本まで再接続・遅延なし、`max_parallel: 4` を構成ごとに記録。6.2 Solの再接続は再現せず時間帯依存の可能性。Lunaは短い指示でも同じ誤りで不合格があり、前回の結論を訂正。

- 2026-12-13 · [OrcaブラウザーとComputer Useの起動確認](verification/2026-12-13-orca-browser-computer-use.md)
- 2026-12-13 · [汎用コーディング10課題の最小構成と全9構成の比較](verification/2026-12-13-generic-task-min-config.md)
- 2026-12-13 · [3社の公式指針](../docs/qualification/official-model-guidance-2026-12-13.md)を整理し、モデル選択と指示の厚さに反映。
- 2026-12-13 · 委譲の条件を「親が続けるより効率がよいと見込めるときだけ（受け渡し・説明し直し・確認の負担を含む）、強制も禁止もしない」に統一。常時読み込む指示と役割の説明文を置換のみで更新（行数増なし）。
- 2026-12-13 · 言語の既定を追加。ユーザーとの入出力は日本語、エージェント内の推論とエージェント間のやり取り（指示書・プロンプト・報告）は英語。子への指示は要件を満たす最小限。Claude・Codex・共通指示に各1行。
- 2026-12-13 · [Opus 5.5とAstraのUI比較](verification/2026-12-13-ui-build-opus-vs-astra.md)を追加。両者とも仕様を満たし、見た目はAstra、網羅性・テスト・アクセシビリティはOpus。Astraは自動承認審査の拒否で1回停止し、指示どおり報告。
- 2026-12-13 · Claude Codeの `language` を `japanese` に設定し、ツール操作の説明や途中経過も日本語で表示する指示に修正。
- 2026-12-13 · Orcaの待機中の表示と依頼の遅れを確認し、docs/02に記録。Orcaに表示されるタスク名・タブ名・完了報告を日本語にする指示に更新。
- 2026-12-13 · [全工程を1件通した記録](verification/2026-12-13-full-workflow-run.md)を追加。読む範囲の明示、実データでの確認、伏せすぎを既定にする規則、拒否時の停止を確認。
- 2026-12-13 · [レビュー台帳](verification/review-ledger.md)を追加。workerが実データ・実環境で自己確認してから返し、独立レビューはリーダーが必要と判断したときに変更範囲へ絞って行う方針を、共通・Claude・Codexの指示に1行で追加。
- 2026-12-13 · 委譲の監督の仕組みを追加（[docs/09](../docs/09-SUPERVISION.md)、scripts/supervise、templates/supervision）。Astraの既定をHighに、「最小限」を必要十分の意味に、根拠付きの主張と修正前後のテストを指示に追加。Codexの文脈を272,000に固定。[試行](verification/2026-12-13-supervision-pilot.md)は逸脱なし、陰性対照で4種の近道を検出。
- 2026-12-13 · [OrcaのCodex workerの権限](verification/2026-12-13-orca-codex-permissions.md)を確認。worktreeのコミットはCodexのサンドボックスでは許可できないため、実装workerはfull-accessのまま。読むだけの作業用に `codex exec -p review`（読み取り専用＋一時フォルダー）を追加。Orcaの前置きは約4,000文字で固定。
- 2026-12-13 · 監督の仕組みが創造性を縛らないよう修正。新しいCodex（読み取り専用の `review`）の文言レビューで、事実の主張と提案の区別が無いことなど13箇所を指摘され、根拠は事実の主張だけに求め、方法は実装者に任せ、提案を歓迎する文言に変更。Codexの承認済みコマンド規則を43件から1件に整理（初期入力 67,151→61,983文字）。
- 2026-12-13 · [prompt-auditと言語の記録](verification/2026-12-13-prompt-audit-and-language.md)を追加。ClaudeとCodexの指示を監査して6件を反映。長いセッションで返答が英語に寄る問題に一文を追加。自動モードでgitのadd・commit・pushを許可し、強制pushは禁止。
- 2026-12-13 · READMEを現状に合わせて書き直し、Intent Workflow v5への言及と旧版の固定値ファイルを削除。`agent-project-init --replace` でクリーンインストール（退避してから置換、旧フォルダーは移動）を追加。[窓口の確認](verification/2026-12-13-entry-point-check.md)で、ClaudeとCodexのどちらからでも同じ流れで進むことを確認。
- 2026-12-13 · `scripts/run-notify` を追加し、`claude -p`・`codex exec`・`agy` の単発実行が終わったら記録を書いてOrcaで起動元を起こすようにした。ClaudeとCodexのどちらがリードでも自動で再開することを[確認](verification/2026-12-13-completion-notify.md)。
- 2026-12-13 · 公式CLI（agy・claude・codex）は常に最新版を使う方針に。miseには公開待機の設定は無く（`minimum_release_age` 未設定）、24時間は更新後に旧版を残す `upgrade.prune_after` だった。将来の待機設定から3つを除外し、claude 2.1.346・codex 0.177.4に更新。3時間ごとに `mise upgrade agy claude codex` を実行するlaunchdの雛形を追加し、利用者の承認で `~/Library/LaunchAgents/` に配置（Orcaの端末はBackgroundセッションのため読み込みは次回ログインかターミナル.appから）。
