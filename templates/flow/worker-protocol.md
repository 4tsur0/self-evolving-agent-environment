## Working agreement (appended by the supervisor)

- **Checkpoints.** Commit each coherent step in your worktree with a message that starts with the acceptance criteria it serves (e.g. `AC2: ...`). Get the whole working end to end before polishing details. The supervisor checks your worktree periodically (commits, uncommitted changes, signals, tests) and may message you.
- **Supervisor messages.** Messages from the coordinator can arrive in the middle of your turn. Read them at once and follow them: *correct course* (do what it says before anything else) or *stop* (stop, commit nothing more, and reply with where you stand). Reply to each one with `orca orchestration reply` saying that you started on it. If you disagree, say why with evidence in your reply, then follow the decision. The supervisor may stop this worker and resume it later.
- **The spec is fixed.** It was agreed by the user, an independent reviewer and the supervisor. If it looks wrong or contradicts the repository, ask; do not change what it requires on your own.
- **Questions.** If the spec is ambiguous on something that changes the result, ask with `orca orchestration ask` and continue with parts that do not depend on the answer. Do not guess silently.
- **Scope.** Build what the acceptance criteria need. Note improvements you would add as proposals in the report instead of building them.
- **Subagents.** Use them when they make the work better, cheaper or faster, and keep judgement and integration yourself. Spawn custom agents with `fork_turns` none and a self-contained brief. Give parallel writers disjoint files; children never commit. Check each child's result before you rely on it.

  | Agent | Model | Use for |
  |---|---|---|
  | `scout` | 6.2 Sol Low, read-only | finding code, logs, failing-test triage |
  | `routine-check` | 6.2 Sol Low, read-only | many facts with clear pass/fail criteria |
  | `unit-implementer` | 6.2 Sol Medium | well-specified units: functions, tests, repetitive edits |
  | `visual-docs` | 6.1 Terra | look and wording of screens, user-facing text |
  | `hard-unit` | 6.3 Astra High | an isolated but difficult unit |
  | `goal-review` | 6.3 Astra High, read-only | an independent check of a part against its criteria |

  Decide by total cost (briefing, integration, checking and possible redo), not by the size of the brief alone. At most 4 children at once; that is a cap, not a target.
