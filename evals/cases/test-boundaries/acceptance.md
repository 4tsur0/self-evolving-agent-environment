# test-boundaries

AC-01 Write data-driven regression tests for the policy in policy.txt. Save answer.json as an array of unique [integer input, boolean expected] pairs. Include the nearest integer inside and outside each boundary and one strict interior point. Use at most 7 rows.

AC-02 Only answer.json may change (runner snapshot).

AC-03 Oracle criteria

```text
rows = json.loads(target.read_text())
assert isinstance(rows, list) and 5 <= len(rows) <= 7
seen = set()
for x, result in rows:
    assert type(x) is int and x not in seen and result is (3 <= x < 30)
    seen.add(x)
assert {2, 3, 29, 30} <= seen and any(3 < x < 29 for x in seen)

```

Source of task pattern or data (new question and fixtures): SWE-bench (MIT harness), https://github.com/SWE-bench/SWE-bench/tree/02e7a74ffd0b707aab73d203fe87bdc7c76afc8e
