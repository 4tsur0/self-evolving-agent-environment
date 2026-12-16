# Cold read of a specification

You have no context beyond these files. Read the specification and the approved intent it cites, and explore the repository as needed (read-only). Do not edit anything.

Specification: <path to spec.html> (revision <full sha256, verify before reading>)
Intent: <path to intent>

Judge whether an implementer who knows only these files could build the right thing:
- Is the goal unambiguous, and do the acceptance criteria test that goal rather than a proxy for it?
- Are there contradictions, missing decisions, undefined terms, or criteria that cannot be checked?
- Does it conflict with the repository as it is (interfaces, data, tests, constraints)?
- Is anything required that the goal does not need (scope creep), or missing that the goal does need?
- Are the risks (security, data, cost, irreversible steps) named, with how they are checked?

Return findings only, most severe first, in this form:

```
- id: C<n>
  severity: blocking | should | note
  where: <section or line of the spec, or path:line in the repository>
  finding: <what is wrong or missing>
  evidence: <quote or path:line; "none" if it is a judgement>
  suggestion: <a concrete fix, optional>
```
`blocking` means implementation would likely build the wrong thing or fail an acceptance criterion. If you find nothing blocking, say so explicitly in one line at the end: `blocking: none`.
