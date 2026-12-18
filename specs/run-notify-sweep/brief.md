# Implementation brief: run-notify-sweep

Implement `specs/run-notify-sweep/spec.html` (sha256 9a5b7917514ca210a25ae348f4c8862ebcfc11e6f35f16154d6150db22db1c6a) in this repository. Read the spec in full first; it is the contract. Take the time the work needs: this changes a script every agent session relies on, so correctness and safety come before speed.

## Supervisor clarifications (agreed after the 5th cold read; they refine, never override, the spec)

- C1: the run record is always closed. The Orca task is closed when Orca accepts the update; otherwise the original launcher receives the close command; if that delivery also fails, the task stays open, and the report must say so as a known limit. AC2's "task becomes failed" is checked with an accepting fake Orca.
- C2: after taking the exclusive lock on `live.lock`, compare `fstat(fd)` with `lstat(<run_dir>/live.lock)` (st_dev and st_ino) and reread the generation mark from the locked file. If they differ, do not close. Add an AC3 test where the run_dir is removed and recreated with a new live run after the sweeper opened the old `live.lock` (use a test-only wait hook that is inert unless a test sets it).
- C3: when closing later, remove `running.json` after creating `completion.json`, as `finish()` does; check it in AC2.
- C4: AC5 forbids reading, writing or deleting anything outside the registry, except these files of an own, non-symlink run_dir that closing needs: `live.lock`, `running.json`, `show.json`, `completion.json` and its temp file.
- C5: one live check, recorded in the report with commands and exit status: start a sweep from a different Orca session's terminal against a run whose wrapper and monitor you killed, and confirm the handoff reaches the original launcher or that `notify` records why not. Use a throwaway run started for the check; never touch other people's runs.
- C6: test that rewriting the entry's `wrapper_pid` to a live unrelated PID does not prevent or cause closing wrongly (the lock decides).
- C7: a run counts as `--show` when its `show.json` has a task, as `finish()` does.
- C8: with `--no-notify` and a failed task update, write the close command to `sweep.log`.
- C9: build the close command with `shlex.join`; test that `shlex.split` of the body's command gives back the intended arguments.
- C10: writers on the launch path wait at most 0.5 s for the registry lock, so `--detach` still returns within 2 s.
- C12: update the run-notify text in `docs/02-MACRO.md` (later sweep, state folder location, `RUN_NOTIFY_STATE_DIR`).

## Working agreement

- Checkpoints: commit each coherent step in your worktree with a message that starts with the acceptance criteria it serves (e.g. `AC2: ...`). Get the whole thing working end to end before polishing. The supervisor checks your worktree periodically and may message you.
- Supervisor messages can arrive mid-turn. Read them at once: correct course (do it first) or stop (commit nothing more and reply with where you stand). Reply to each with `orca orchestration reply` saying you started on it. If you disagree, say why with evidence, then follow the decision.
- The spec is fixed. If it looks wrong or contradicts the repository, ask with `orca orchestration ask` and continue with independent parts; do not guess silently or change requirements.
- Scope: edit only `scripts/run-notify`, `tests/test_run_notify.py` and `docs/02-MACRO.md`. Put extra ideas in the report as proposals.
- AC6: the reproduction test must fail on the base commit for the stated reason and pass after; record both runs. Never weaken, skip or delete tests.
- Tests must point the state folder at a temporary directory and never touch the real `~/.local/state/run-notify`. Do not run your worktree's run-notify against the real state folder except for the C5 live check, and clean up what that check creates.
- Subagents are allowed for isolated parts; keep judgement, integration and commits yourself.
- Finish with `orca orchestration worker-done` whose summary is in Japanese: per acceptance criterion, pass/fail with evidence (commit, test command and exit status), and anything unverified.
