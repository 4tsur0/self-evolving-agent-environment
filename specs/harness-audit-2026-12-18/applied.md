# Harness audit 2026-12-18: what was applied

User approved report.html (all of P1–P8) in Plannotator with no comments. Backups: ~/.claude/backups/harness-audit-<timestamp>/.

- P1: removed `git push *` allows (Claude settings, Codex rules); added Claude deny rules for `git push * --force*`, `* -f*`, `*+*`, `--mirror`, `--delete`. GitHub ruleset 29902330 "main: no force push or deletion" (non_fast_forward, deletion) set on the default branch after the user confirmed; `gh api repos/<repo>/rules/branches/main` lists both.
- P2: `autoMode` added to ~/.claude/settings.json with `$defaults` kept; revised after `claude auto-mode critique`.
- P3: docs/10 (md and html): the full flow only for critical changes; one cold read by default (up to 3 when needed); mid-run timer checks optional; no fixed Astra Max default.
- P4–P7: ~/.claude/CLAUDE.md 8,440 → 3,104 bytes, ~/.codex/AGENTS.md 8,571 → 3,067 bytes, config/global/instructions.md rewritten to match. Review block reduced to one paragraph; tests/test_review_decision.py updated to the new approved block (identity and key phrases kept); skills/review-html step 1 matches.
- P8: sandbox trial with temporary settings (`claude -p --permission-mode auto --settings '{"sandbox":{...}}'` in a scratch folder): writes inside the folder worked; a write to the parent temp folder also succeeded (temp dirs are writable by default, so this does not test the repo boundary); `orca status` failed with EPERM. Not adopted as default because it blocks Orca coordination (run-notify, workers).
