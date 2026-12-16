- id: C1
  severity: blocking
  where: spec.html:129–132, AC6
  finding: The comparison baseline is undefined when the first report is rejected. The rejection rule also changes the meaning of “since the previous report.” If A was approved, B rejected, and C restores A, the specified comparison reports no changes even though the user saw B most recently.
  evidence: intent.md:8, spec.html:129–132,155
  suggestion: Compare against the last presented revision for the requested change summary. Show the last approved revision separately when relevant. Define the baseline for first rejection, unanswered reviews, and implementation reports without a preceding approved specification. Test each sequence.

- id: C2
  severity: blocking
  where: spec.html:68,130,138–141, AC10
  finding: The proposed Gemini input checks cannot establish that file contents are excluded. A plain Japanese sentence copied from a Markdown file can be indistinguishable from original report prose. It can survive every specified pattern check, particularly when a full diff is rendered as text in the same document.
  evidence: intent.md:14, spec.html:130,139–140,159
  suggestion: Construct the Gemini payload exclusively from separately identified, author-written prose. Exclude diff, source, quotation, and attachment fields by origin before masking and scanning. Test an unmarked Japanese file excerpt through rewriting, checking, and retries.

- id: C3
  severity: blocking
  where: spec.html:130–133, AC6–AC7
  finding: The specification does not distinguish the canonical specification from its generated review presentation. Embedding the full specification diff into the specification itself creates a recursive comparison. Presenting a separately redacted copy also leaves unclear which revision the user approved. The existing delivery flow requires agreement on one exact specification hash.
  evidence: docs/10-DELIVERY-FLOW.md:20,29–34,49–51,57–61, spec.html:132,155–156
  suggestion: Define the canonical comparison input, generated presentation, and approval binding separately. Exclude generated reporting material from comparison inputs. Require a safe canonical revision before approval and verify that the revision approved, independently reviewed, and handed to the worker is identical.

- id: C4
  severity: should
  where: spec.html:141,144–145, AC10–AC11
  finding: The isolation test lacks an observable way to establish the absence of automatically loaded instructions and conversation history. Recording the outgoing prompt cannot detect context added by the CLI. The repository explicitly documents global and parent-directory Antigravity rules.
  evidence: docs/context-cache-and-lazy-loading.md:79–83, config/native/README.md:5–6, spec.html:141,159–160
  suggestion: Specify acceptable independent evidence of effective context isolation. Add a controlled test with an inherited rule containing a marker. Distinguish verified live isolation, verified refusal to send, and an unverified live rewrite capability.

- id: C5
  severity: should
  where: spec.html:73–85, AC1–AC2, AC13
  finding: The acceptance checks establish that the decision rules are documented and that an ordinary completion can avoid Plannotator. They do not establish that either CLI actually opens it for mandatory cases or prevents an irreversible action after rejection, closure, or no response. An implementation that always proceeds through chat could satisfy the stated decision-table exercise.
  evidence: spec.html:150–153,162, docs/10-DELIVERY-FLOW.md:34–35, config/policy.json:11–18
  suggestion: Exercise both CLIs with representative unnamed requests. Observe the actual launch decision, listener address, and whether a harmless simulated operation executes. Include an overlapping specification and irreversible-action case.

- id: C6
  severity: should
  where: spec.html:170,177–178
  finding: The prescribed Codex installation directory conflicts with the repository’s documented global distribution directory. The specification also requires links to the main checkout without reconciling this with the repository’s Skills CLI management policy. Support for the proposed alternative directory remains unverified.
  evidence: docs/05-TOOLS-AND-MODELS.md:8,35–47, spec.html:178
  suggestion: Resolve the installation convention explicitly. Require both temporary and production discovery checks to identify the actual loaded source path and revision, excluding pre-existing copies.

- id: C7
  severity: should
  where: spec.html:58,132, AC7
  finding: Private report records and snapshots are placed under ordinary project paths without a defined Git exclusion or access-control requirement. Redaction alone does not keep unpublished project material private.
  evidence: .gitignore:1–53, scripts/agent-project-init:34–42. `git check-ignore -v --no-index specs/demo/reports/001.md specs/demo/reports/snapshots/v1.html` exited 1 at repository revision `77d652cd135d`.
  suggestion: Require private storage permissions and verified Git exclusion before writing snapshots. Test that ordinary staging cannot include them and define what happens when private storage is unavailable.

- id: C8
  severity: should
  where: spec.html:142–145, AC9–AC11
  finding: The three-attempt limit permits presenting a result with outstanding issues without distinguishing awkward terminology from changed meaning. A rewrite can preserve every protected token while reversing a condition or negation. The writer must check for this, but the required recovery is unspecified.
  evidence: spec.html:142–145,158–160,185
  suggestion: Require restoration of the last factually verified text when meaning changes or a rewrite cannot be checked. Permit unresolved stylistic observations to accompany that verified text. Test a reversed negation with unchanged protected tokens.

- id: C9
  severity: should
  where: spec.html:116–119, AC3–AC4, AC12
  finding: The acceptance criteria allow all three published references to remain unused. Their presence, absence from CLI discovery, and the appearance of sample reports do not establish that the requested OSS techniques were actually tried.
  evidence: intent.md:6, spec.html:116–119,152–153,161
  suggestion: Require the sample reports to identify which reviewed visual patterns and Japanese editing checks were applied, with a concrete example of the resulting improvement. Keep this evidence outside the user-facing report.