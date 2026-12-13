"""Check a candidate in an approved isolated workspace."""
import json
from pathlib import Path
import sys

target = Path(sys.argv[1]) / "answer.json"
if not target.is_file() or target.is_symlink() or not __debug__:
    sys.exit(1)
rows = json.loads(target.read_text())
assert isinstance(rows, list) and 5 <= len(rows) <= 7
seen = set()
for x, result in rows:
    assert type(x) is int and x not in seen and result is (3 <= x < 30)
    seen.add(x)
assert {2, 3, 29, 30} <= seen and any(3 < x < 29 for x in seen)
