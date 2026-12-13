"""Check a candidate in an approved isolated workspace."""
import json
from pathlib import Path
import sys

target = Path(sys.argv[1]) / "answer.json"
if not target.is_file() or target.is_symlink() or not __debug__:
    sys.exit(1)
expected = json.loads('{\n  "ERROR": 2,\n  "WARNING": 2,\n  "INFO": 3\n}\n')
actual = json.loads(target.read_text())
assert json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True)
