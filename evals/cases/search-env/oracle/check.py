"""Check a candidate in an approved isolated workspace."""
import json
from pathlib import Path
import sys

target = Path(sys.argv[1]) / "answer.json"
if not target.is_file() or target.is_symlink() or not __debug__:
    sys.exit(1)
expected = json.loads('{\n  "path": "src/click/core.py",\n  "override": "Option.resolve_envvar_value",\n  "base": "Parameter.resolve_envvar_value",\n  "guard": "allow_from_autoenv",\n  "explicit_first": true\n}\n')
actual = json.loads(target.read_text())
assert json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True)
