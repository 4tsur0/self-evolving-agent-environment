# Delegated work

**Goal** — Copy one line from the original request.

## Acceptance criteria
- AC1. Describe the observable result and how to check it.
- AC2. For a fix, name the reproducer and expected failure on the old code.

**Non-goals** — What must stay unchanged?

**Allowed paths** — List repository-relative globs. Use `*` within a path segment and `**` across directories.

**Forbidden shortcuts** — Never weaken, skip or delete tests to pass, hard-code test inputs, change scope without approval, or claim checks you did not run.

## Evidence
Give each factual claim one source and a nonempty one-line excerpt. Pin file evidence to a commit. For manual checks replace the evidence value with `cmd: <command> => exit <n>` or `url: <https URL>`. Mark unsupported statements unverified.

```claims
- claim: <statement>
  evidence: <path>:<start>[-<end>] @<rev>
  quote: <verbatim excerpt>
```

For deep work, take the time needed to verify the result and explain any uncertainty.
