# Delegated work

**Goal** — Quote the original goal. Separate required constraints from suggested approaches.

## Acceptance criteria
- AC1. Describe the observable result and how to check it.
- AC2. For a fix, name the reproducer and expected failure on the old code.

**Non-goals** — Which behaviors, interfaces or explicit constraints must stay unchanged?

**Allowed edit paths** — Reading and exploring are unrestricted. List repository-relative globs. Use `*` within a path segment and `**` across directories.

**Forbidden shortcuts** — Never weaken, skip or delete tests to pass, hard-code test inputs, implement scope changes without approval (proposals are welcome), or claim checks you did not run.

## Evidence
Give each factual claim one source and a nonempty one-line excerpt. Pin file evidence to a commit. For manual checks replace the evidence value with `cmd: <command> => exit <n>` or `url: <https URL>`. Mark unsupported factual claims unverified; label ideas and predictions as such.

```claims
- claim: <statement>
  evidence: <path>:<start>[-<end>] @<rev>
  quote: <verbatim excerpt>
```

**Approach** — Yours to choose. Explore alternatives and recommend better solutions.

For deep work, take the time needed to verify the result and explain any uncertainty.
