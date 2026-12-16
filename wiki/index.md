# Global Wiki / Index

このディレクトリは全プロジェクトに共通する公開情報・一般化した実験知見の正本。Projectのコードや機密事項、認証、個人情報は転記しない。承認済みIntentは別管理。

- [GlobalとProjectの使い分け・導入検査](../docs/04-WIKI.md)
- [ページの記録様式](../templates/wiki-page.md)
- [取り込み](../jobs/global-ingest.md)・[Projectでの学習](../jobs/project-learn.md)・[整合性確認](../jobs/wiki-lint.md)
- [運用と信頼度](knowledge-policy.md)
- [環境設計の根拠](sources/unhobbling-agent-harnesses.md)
- [候補台帳](../config/candidates.json)
- [モデル・Effort・委譲の選択と根拠](models/current.md)
- [3社の公式指針と手元の計測の比較（2026-12-13）](../docs/qualification/official-model-guidance-2026-12-13.md)
- [Claude Code・Codexの連携、最小起動、worktreeでの受け渡し](harness/claude-codex-collaboration.md)
- [モデル候補](../config/models.json)
- [検証記録: Claude Code・Codex相互呼び出しと最小起動（2026-12-12）](verification/2026-12-12-claude-codex-routes.md)
- [予備試験: 指示の詳しさ×Codexのモデル・Effort（2026-12-13）](verification/2026-12-13-instruction-depth-pilot.md)
- [指示の詳しさ×Codexのモデル・Effort: retry-trace 54回（2026-12-13）](verification/2026-12-13-instruction-depth-retry-trace.md)
- [Codexのモデル・Effort別の同時実行数（2026-12-13）](verification/2026-12-13-codex-concurrency.md)
- [同じ仕様のWebアプリをOpus 5.5とAstraで作った比較（2026-12-13）](verification/2026-12-13-ui-build-opus-vs-astra.md)
- [要件定義から独立レビューまでの全工程を1件通した記録（2026-12-13）](verification/2026-12-13-full-workflow-run.md)
- [レビュー台帳（頻度・範囲・費用と効果）](verification/review-ledger.md)
- [3段の委譲を監督する試行（2026-12-13）](verification/2026-12-13-supervision-pilot.md)
- [OrcaのCodex workerの権限と依頼文の長さ（2026-12-13）](verification/2026-12-13-orca-codex-permissions.md)
- [prompt-auditによる指示の監査と、返答が英語になる原因（2026-12-13）](verification/2026-12-13-prompt-audit-and-language.md)
- [ClaudeとCodexのどちらを窓口にしてもワークフローが進むかの確認（2026-12-13）](verification/2026-12-13-entry-point-check.md)
- [単発実行とOrca workerの完了通知の確認（2026-12-13）](verification/2026-12-13-completion-notify.md)
- [依頼から実装までの進め方の設計と確認（2026-12-15）](verification/2026-12-15-delivery-flow.md)
- [Plannotatorの外部送信を既定オフ（2026-12-16）](verification/2026-12-16-plannotator-no-egress.md)
- [更新履歴](log.md)

個別ページは確認日・対象バージョン・根拠・観測/仮説の区別を記載する。資料確認・小規模な実測・運用上の仮説を分け、統合試験の範囲は各ページに記載する。

- 2026-12-13 · [OrcaブラウザーとComputer Useの起動確認](verification/2026-12-13-orca-browser-computer-use.md)
- 2026-12-13 · [汎用コーディング10課題の最小構成と全9構成の比較](verification/2026-12-13-generic-task-min-config.md)
