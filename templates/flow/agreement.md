# Agreement record: <task>

Spec: `<path to spec.html>` · Intent: `<path to intent>`

Implementation starts only when one revision of the spec has all three:
the user's approval (of the spec and of this record), a cold read with `blocking: none`, and the supervisor's agreement.
Cold readers never see this record; the supervisor matches their findings against it.
Only cold reads are capped (3 rounds, then the user decides); the user's Plannotator reviews have no limit and repeat until approved.

## Rounds

| Round | Spec revision (sha256, 12) | Who | Result | Findings and how they were handled |
|---|---|---|---|---|
| 1 | | user (Plannotator) | approved / changes requested | |
| 1 | | cold read (Astra Max) | blocking: n, should: n, note: n | C1 adopted (spec §…), C2 declined: <reason> |
| 1 | | supervisor (Opus) | agrees / open issues | |

## Agreement

- Revision (full SHA-256 for both handoffs):
- User approval: <date, private reports/<n>.md, full SHA-256>
- Cold read: <date, file, full SHA-256>, `blocking: none`
- Supervisor: <date> no open issues
