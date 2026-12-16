- id: C1
  severity: blocking
  where: spec.html:53, 111–112, 133–135, 147
  finding: The proposed Gemini invocation does not establish the approved data boundary. A secret scan alone cannot exclude personal information, file contents, or project instructions automatically loaded by Antigravity. The intent check could also receive context beyond the text being evaluated.
  evidence: intent.md:14, docs/context-cache-and-lazy-loading.md:81–83, spec.html:147
  suggestion: Require an isolated, fresh invocation with no project context or workspace access. Define the permitted input format, test it with synthetic prohibited content, and prohibit transmission when isolation or filtering cannot be verified.

- id: C2
  severity: blocking
  where: spec.html:120–121, 136, 141
  finding: The permitted installation paths exclude the repository's documented Codex global skill directory and the Skills CLI's default global lockfile. Additionally, `skills list` without `-g` checks project installations. Following the documented installation procedure would exceed scope or fail AC2 and AC3.
  evidence: docs/05-TOOLS-AND-MODELS.md:35–47, mise.toml:9, installed skills@1.9.1/dist/cli.mjs:1359–1378 and dist/_chunks/remove.mjs:1541–1547, 4496–4503
  suggestion: Authorize the precise global installation and lockfile paths, or specify another verified installation method. Require global listing and native discovery checks for both clients.

- id: C3
  severity: blocking
  where: spec.html:57–75, 119, 126
  finding: The show and skip rules overlap without precedence. A requested one-file deletion, a small specification change, or a failed minor correction satisfies both columns. The unchanged specification review after a cold read is also ambiguous. Treating every unspecified implementation decision as requiring confirmation would preserve much of the original problem.
  evidence: intent.md:5, spec.html:62–72, docs/10-DELIVERY-FLOW.md:48–54, docs/09-SUPERVISION.md:7
  suggestion: Give mandatory approval and material-deviation rules precedence over skip rules. Preserve the unchanged-specification agreement gate explicitly. Test overlapping cases, ordinary implementation discretion, and both positive and negative outcomes.

- id: C4
  severity: blocking
  where: spec.html:84–100, 106–109, 119–121
  finding: The autonomous workflow lacks an explicit activation policy compatible with both clients. Their installed instructions restrict optional skills to explicit requests, and the selected Plannotator skill disables model invocation. Installation and manual loading can pass while ordinary review tasks never engage the workflow.
  evidence: ~/.claude/CLAUDE.md:6, ~/.codex/AGENTS.md:6, plannotator-ve/SKILL.md:2–3, docs/context-cache-and-lazy-loading.md:65
  suggestion: Define a narrowly authorized automatic entry point and how it consumes the other skills, including reference-only use where appropriate. Verify both clients with requests that do not name any skill.

- id: C5
  severity: blocking
  where: spec.html:85, 106–107, 122, 132
  finding: Avoiding externally dependent templates does not make the proposed upstream workflow safe. The selected visual-explainer renderer injects Google Fonts and JavaScript, then normally previews the generated page. The Plannotator skill's diff path explicitly requires a CDN. Checking the final HTML afterward could be too late.
  evidence: nicobailon_visual-explainer/plugins/visual-explainer/SKILL.md:17–19 and kit/render.mjs:173–180, 279–288, plannotator-ve/SKILL.md:19, 93, docs/10-DELIVERY-FLOW.md:20
  suggestion: Specify which upstream instructions are overridden. Permit reviewed offline layout and SVG references, prohibit incompatible rendering and preview paths, and validate before any browser opens the output.

- id: C6
  severity: blocking
  where: spec.html:89–100, 110–112, 133
  finding: Step ⑥ requires Gemini on every review, including short documents and specifications. The intent describes a conditional check when Gemini is used, and Q3 permits report prose only. The specification silently expands both external processing and subscription usage.
  evidence: intent.md:9–10, 14, spec.html:94, 100
  suggestion: Define the Gemini trigger separately for short reports, long reports, and specifications. Restrict processing to the approved cases unless the broader policy receives explicit approval.

- id: C7
  severity: blocking
  where: spec.html:110, 123
  finding: “Previous report” and “full diff” have no defined comparison operands. An implementer could compare report prose, rendered HTML, Git changes, or worktree snapshots. Comparing rendered reports that already contain earlier diffs would recursively enlarge subsequent reports. AC5 checks section placement without checking completeness or correctness.
  evidence: intent.md:8, spec.html:110, 123
  suggestion: Define the comparison content, project and task identity, baseline advancement event, first report, unchanged report, and retry behavior. Test three successive reports against independently known expected changes.

- id: C8
  severity: should
  where: spec.html:97, 111–112, 125
  finding: The failure arrow returns directly to Gemini rewriting, whereas the intent requires the writer to confirm the intended meaning and revise the text. AC7 tests coined-word detection alone. It never checks whether the reader can recover the intended meaning or what happens after three unsuccessful attempts.
  evidence: intent.md:10, spec.html:97, 112, 125
  suggestion: Route failures through the original writer, require a fresh text-only check, and define the terminal outcome. Include an ambiguous but jargon-free example and compare the reader's interpretation with the intended meaning locally.

- id: C9
  severity: should
  where: spec.html:52, 111, 124
  finding: No acceptance criterion verifies that rewriting actually runs at the approved thresholds. Returning the original prose unchanged satisfies AC6. The specification also leaves section boundaries and the treatment of captions, inline code, and whitespace undefined.
  evidence: intent.md:9, 14, spec.html:52, 124
  suggestion: Define a reproducible counting rule and test 1,200 versus 1,201 characters and 400 versus 401 characters independently, including excluded content. Verify invocation and an actual readability improvement on a long example.

- id: C10
  severity: should
  where: spec.html:108, 111, 124, 148
  finding: Preserving numbers, paths, code, and proper names does not establish factual fidelity. A rewrite can reverse a conclusion or exchange two values while preserving every protected token. The chosen humanizer also directs writers to add personal experience or opinion, which could introduce unsupported claims.
  evidence: gonta223_humanizer-ja/SKILL.md:408–417, 440, config/global/instructions.md:20, spec.html:124
  suggestion: Define protected spans and how they are restored locally. Require the writer to verify factual relationships, qualifications, and negation after every editing stage. Explicitly prohibit invented experience and unsupported claims.

- id: C11
  severity: should
  where: spec.html:110, 122–123, 144–150
  finding: Saved reports and full diffs introduce unaddressed disclosure risks. They can contain deleted secrets, personal information, or literal HTML markup. Plannotator defaults to unauthenticated LAN access, and reviewed HTML can independently initiate browser requests.
  evidence: docs/10-DELIVERY-FLOW.md:35–36, 136, wiki/verification/2026-12-16-plannotator-no-egress.md:19–21
  suggestion: Define private project-local storage, retention, sensitive-content handling, and the conditions for local-only review. Require escaped diff content and test that embedded markup remains literal and initiates no requests.

- id: C12
  severity: should
  where: spec.html:119–126
  finding: The acceptance criteria do not directly assess the central presentation goal. A dense, entirely textual report can pass AC4 through AC7 without a useful diagram, clear visual hierarchy, or reduced reading burden.
  evidence: intent.md:6–7, 11, spec.html:46, 114, 122–125
  suggestion: Add representative rendered specification and report examples. Assess whether a reader can identify the conclusion, requested decision, and significant changes quickly, and whether diagrams accurately explain the relevant relationships.

- id: C13
  severity: should
  where: spec.html:125, 133–135, 144–150
  finding: The live Gemini test lacks a billing and availability verification procedure. The specification also leaves quota exhaustion, unavailable Hydrogen, malformed responses, and failed checks without defined outcomes.
  evidence: docs/01-SETUP.md:73–75, docs/05-TOOLS-AND-MODELS.md:137–143, config/models.json:177–184
  suggestion: Verify the effective model, subscription route, and disabled credit overages before execution. Define safe failure behavior and record unsuccessful checks as unverified without paid fallback.

- id: C14
  severity: should
  where: spec.html:136, 141
  finding: Global symlinks created from the implementation worker could point into its temporary worktree and break after integration. Repository-level supervision also cannot verify changes made directly to home-directory configuration.
  evidence: docs/10-DELIVERY-FLOW.md:63–66, 132, scripts/supervise/checkpoint.py:52–66, 91
  suggestion: Separate worktree verification from permanent installation. Link only to a durable integrated location, preserve existing installations, document rollback, and repeat native discovery checks after worktree cleanup.

- id: C15
  severity: note
  where: spec.html:48–55
  finding: The specification still presents Q1–Q4 as unresolved proposals although the approved intent records their answers. The specification itself also lacks a reference to that intent.
  evidence: intent.md:13–14, templates/flow/spec.html:42–46
  suggestion: Mark Q1–Q4 as decided and link the approved intent so future readers can distinguish settled requirements from genuinely open questions.