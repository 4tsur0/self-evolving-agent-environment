"""Check a candidate in an approved isolated workspace."""
import json
from pathlib import Path
import sys

target = Path(sys.argv[1]) / "port.py"
if not target.is_file() or target.is_symlink() or not __debug__:
    sys.exit(1)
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
