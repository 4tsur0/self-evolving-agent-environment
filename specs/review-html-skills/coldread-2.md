```yaml
- id: C1
  severity: blocking
  where: spec.html:124–127,150 (AC6)
  finding: The report record cannot reliably reconstruct the previous specification. A revision hash identifies its contents but does not preserve them. The delivery workflow overwrites spec.html before committing the agreed revision. The record also lacks an approval state for selecting the retry baseline.
  evidence: docs/10-DELIVERY-FLOW.md:20,37,49,57. The current spec.html is untracked, confirmed by git ls-files --others --exclude-standard, exit 0.
  suggestion: Preserve recoverable, project-private snapshots of compared revisions. Record both endpoints and approval status. Test successive uncommitted drafts, an unchanged review, a rejected revision, and the transition to the first implementation report.

- id: C2
  severity: blocking
  where: spec.html:135–136,154 (AC10)
  finding: The proposed isolation test can pass when Gemini has access to project data but simply does not mention the marker. An empty working directory also leaves automatic instruction loading unresolved. The specification provides no observable standard for establishing that access was prevented.
  evidence: docs/context-cache-and-lazy-loading.md:79–83 documents always-active Antigravity rules and automatic skill discovery. docs/07-OPERATIONS.md:6–7 requires appropriate access boundaries.
  suggestion: Require evidence of an enforced read restriction, an accessible control fixture, and checks for automatically loaded instructions and previous-session context. Keep real report transmission disabled whenever those checks are inconclusive.

- id: C3
  severity: blocking
  where: spec.html:116,137,155 (AC11)
  finding: AC11 requires a summary mismatch for both test cases. An invented term can be perfectly understandable, and Gemini can correctly interpret an ambiguous sentence by chance. The specified prompt only requests a summary, so a correct implementation can fail AC11 while an implementation that never explicitly asks Gemini to identify invented words can pass.
  evidence: intent.md:10 requires Gemini to check both comprehensibility and odd coined words. spec.html:137 assigns detection to the writer after receiving a summary.
  suggestion: Require separate Gemini outputs for inferred meaning and suspected coined terms. Test each independently, including a correct summary containing an inappropriate term. Use controlled responses to verify the correction loop and record live observations separately.

- id: C4
  severity: blocking
  where: spec.html:68–79,146,157 (AC2, AC13)
  finding: The mandatory specification trigger is restricted to the docs/10 workflow. A user who requests only a specification, with no implementation, can receive exactly what they requested and fall through to rule 6, suppressing Plannotator.
  evidence: intent.md:5 explicitly requires showing Plannotator when the agent wrote a specification. docs/10-DELIVERY-FLOW.md:3 limits that workflow to implementation requests beyond small edits.
  suggestion: Cover every newly written or revised user-facing specification in rule 1. Add a standalone specification request to AC2 and qualify AC13 with the higher-priority exceptions.

- id: C5
  severity: blocking
  where: spec.html:145–148,166,172–174 (AC1, AC3, AC4)
  finding: Acceptance and integration have a circular dependency. The global installation, live instruction updates and CLI checks are assigned to the supervisor after integration, while the delivery workflow permits integrating only an accepted HEAD.
  evidence: docs/10-DELIVERY-FLOW.md:124–132. spec.html:173 explicitly schedules those operations after integration.
  suggestion: Separate pre-merge acceptance using isolated installations from post-merge activation and verification. Define when the task is complete and what the supervisor restores if either CLI fails its live checks.

- id: C6
  severity: should
  where: spec.html:63,134–137,153–154 (AC9, AC10)
  finding: The transmission tests cover secrets but omit other prohibited data. A quoted file excerpt, personal information in ordinary prose, or restored protected values in the second Gemini invocation could escape the specified checks.
  evidence: intent.md:14 prohibits code, file contents, secrets and personal data. spec.html:134 includes quotations in prose counting, and line 135 restores protected values locally.
  suggestion: Inspect the final outgoing payload of every rewrite, intent check and retry using synthetic examples of each prohibited category. Require refusal to send when safe extraction cannot be established.

- id: C7
  severity: should
  where: spec.html:128,149–154,181 (AC5, AC7, AC10)
  finding: No acceptance criterion verifies redaction or local-only serving. Sensitive content can also occur in filenames, summaries, report records and accompanying agreement documents. The ordinary Git review command could expose the original diff despite a sanitized HTML report.
  evidence: docs/10-DELIVERY-FLOW.md:29–36 documents multi-file review and unauthenticated LAN access by default. config/global/instructions.md:3 directs agents to use review for diffs. wiki/verification/2026-12-16-plannotator-no-egress.md:20–21 documents remaining browser-side exposure.
  suggestion: Test the actual review launch with synthetic sensitive content across all displayed and retained artifacts. Verify redaction, loopback-only binding and the absence of a second raw-diff view. Stop before opening if validation fails.

- id: C8
  severity: should
  where: spec.html:72–79,95,145–146
  finding: The decision table determines whether to display Plannotator but leaves authorization semantics undefined for irreversible actions. In particular, it does not specify what happens after rejection, dismissal or an unanswered review, or how approval from the intended user is established on the shared LAN.
  evidence: config/policy.json:11–18 requires human approval for specified operations. docs/03-HUMAN-AND-MICRO.md:29 prohibits treating dismissal or silence as approval. docs/10-DELIVERY-FLOW.md:35 states that anyone on the LAN can approve.
  suggestion: Explicitly preserve existing authorization requirements independently of the display decision. Require confirmation before expanding an operation's scope and test rejection, dismissal and missing authorization.

- id: C9
  severity: should
  where: spec.html:110–113,147–149 (AC3–AC5)
  finding: Global discovery of the published skills creates an additional invocation path. AC4 can pass even if a published skill is independently selected and executes the renderer or preview that the specification prohibits.
  evidence: The intent-listed nicobailon_visual-explainer/plugins/visual-explainer/SKILL.md:3,17–19 at 916b21212eac advertises review generation and directs the agent to render and open the result. docs/context-cache-and-lazy-loading.md:65,74 describes implicit invocation controls for both CLIs.
  suggestion: Specify how reference-only use is enforced in each CLI while retaining the reviewed upstream revision. Verify that unnamed review requests invoke review-html without independently invoking an upstream renderer or preview.

- id: C10
  severity: should
  where: spec.html:136,139,155,164
  finding: Model availability is checked, but no acceptance check establishes the effective subscription and overage settings. The required live AC11 runs also have no defined acceptance status when Gemini must be skipped for safety, availability or quota reasons.
  evidence: docs/01-SETUP.md:73–79 requires checking AI Credit Overages, account identity and billing route. docs/05-TOOLS-AND-MODELS.md:137–143 prohibits inference when the billing route is unverified.
  suggestion: Require verified subscription-only operation before live testing. Test safe fallback with controlled failures and mark unavailable live validation as unverified, with an explicit decision about whether activation may proceed.

- id: C11
  severity: should
  where: spec.html:62,133–134,152 (AC8)
  finding: The character-counting rule permits different results for nested list items, paragraphs inside quotations and prose preceding the first heading. The total-length boundary test can also pass accidentally because a single 1,200-character section already exceeds the section limit.
  evidence: intent.md:14 specifies two independent thresholds. spec.html:134 lists eligible elements without defining how nested text is counted.
  suggestion: Count each eligible text node once and define section ownership. Test 1,200 versus 1,201 characters with every section at most 400 characters, then independently test 400 versus 401 below the total limit.

- id: C12
  severity: should
  where: spec.html:118,149,155–156 (AC5, AC11, AC12)
  finding: The usability criteria establish layout and diagram presence but leave the readability outcome largely unchecked. A dense report with illegible diagram labels and unnecessary invented terminology could satisfy the stated screenshot checks. Width alone also leaves the first-screen test indeterminate.
  evidence: intent.md:6–10 calls for reduced cognitive load, fewer coined words and easier Japanese. AC12 specifies two widths without viewport heights or explicit reading-quality checks.
  suggestion: Define viewport dimensions and ask the final reviewer to identify the conclusion, requested decision and substantive changes from representative short and long reports. Include diagram legibility and unnecessary terminology in that assessment.
```