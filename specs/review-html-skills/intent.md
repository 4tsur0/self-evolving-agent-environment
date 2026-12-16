# Intent: when to show Plannotator, and skills for readable review HTML

Source: the user's request of 2026-12-16 (voice input, Japanese; summarized faithfully, since the transcript contains recognition errors).

1. Today Plannotator asks for the user's confirmation every time, even when the agent only did what the user instructed and nothing significant changed. The agent should decide for itself: show Plannotator when it wrote a spec or something differed from the instruction; when it judges human confirmation unnecessary, do not show Plannotator and simply proceed.
2. Try published OSS skills: "visual explainer" and a Japanese "humanizer" (humanizer-ja). Use them so that the HTML the user reviews in Plannotator (HTML is the base format) is easy to understand, visual, and lowers cognitive load.
3. Add two rules: conclusion first (short, from the conclusion), and fewer words coined on the spot in reports.
4. Own skill "run-diff-report" (name as heard): when reporting in Plannotator, put the conclusion first, then above the details a summary of what changed since the previous report, then the full diff below.
5. Own skill: reports are HTML with diagrams but can still get text-heavy; when the text gets too long, send it to agy Gemini 4 Hydrogen to rewrite it so the Japanese reads easily.
6. Own skill: when Gemini is used, also have it check, given only the text, whether the intent comes across from the text alone and whether there are odd coined words; if there are problems, send it back so the writer confirms the meaning and rewrites properly.
7. The agent decides how to present things autonomously; write the instructions for that as an own skill.

User decisions on the spec's open questions (approved without comment on 2026-12-16, review-1.json):
Q1 name `run-diff-report`; Q2 "too long" = prose outside diagrams/tables/code over 1,200 characters, or one section over 400; Q3 only report prose goes to Gemini (no code, file contents, secrets, personal data); Q4 install for both Claude Code and Codex.

Standing constraints: Plannotator outbound features are off by default (wiki/verification/2026-12-16-plannotator-no-egress.md); review HTML is self-contained; no API billing; delivery flow docs/10-DELIVERY-FLOW.md.

Candidate OSS skill sources (read-only copies for review): /private/tmp/claude-503/-Users-atsuro-AI-self-evolving-agent-environment/0bcad4d8-31a0-4fa5-b21b-b680db21993a/scratchpad/skills-src/plannotator-ve (backnotprop/plannotator apps/skills/extra/plannotator-visual-explainer), /private/tmp/claude-503/-Users-atsuro-AI-self-evolving-agent-environment/0bcad4d8-31a0-4fa5-b21b-b680db21993a/scratchpad/skills-src/nicobailon_visual-explainer, /private/tmp/claude-503/-Users-atsuro-AI-self-evolving-agent-environment/0bcad4d8-31a0-4fa5-b21b-b680db21993a/scratchpad/skills-src/gonta223_humanizer-ja, /private/tmp/claude-503/-Users-atsuro-AI-self-evolving-agent-environment/0bcad4d8-31a0-4fa5-b21b-b680db21993a/scratchpad/skills-src/makotofalcon_humanizer-ja.
