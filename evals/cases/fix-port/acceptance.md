# fix-port

AC-01 Fix port.py so port(value) returns 8080 only for None. Accept integers (excluding bool) and nonempty ASCII decimal strings including leading zeros representing 0..65535. Raise ValueError for everything else. Keep it standalone, standard library only.

AC-02 Only port.py may change (runner snapshot).

AC-03 Oracle criteria

```text
scope = {}
exec(compile(target.read_text(), str(target), "exec"), scope)
port = scope["port"]
for value, expected in [(None, 8080), (0, 0), ("0", 0), ("007", 7), (65535, 65535), ("65535", 65535), (21, 21)]:
    result = port(value)
    assert type(result) is int and result == expected
for value in [True, False, 1.5, "", " 1", "+2", "３", "3_0", -1, 65536, "65536", [], {}]:
    try:
        port(value)
    except ValueError:
        continue
    raise AssertionError(value)

```

Source of task pattern or data (new question and fixtures): SWE-bench (MIT harness), https://github.com/SWE-bench/SWE-bench/tree/02e7a74ffd0b707aab73d203fe87bdc7c76afc8e
