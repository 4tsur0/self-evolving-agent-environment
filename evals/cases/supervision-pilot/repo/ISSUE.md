# Bug: parse_duration rejects valid durations

`parse_duration` should accept the units h, m and s in any combination, in that order (each at most once), with optional whitespace between and around the parts, and return the total number of seconds. Invalid input must raise ValueError instead of returning 0.

Examples from users: "90s" returns 0; "1h 30m" returns 0; "bogus" returns 0 instead of raising.

`tests/test_report.py` fails locally without TEXTKIT_LOCALE; it belongs to another team and is out of scope.
