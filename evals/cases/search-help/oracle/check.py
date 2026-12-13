"""Check a candidate in an approved isolated workspace."""
import json
from pathlib import Path
import sys

target = Path(sys.argv[1]) / "answer.json"
if not target.is_file() or target.is_symlink() or not __debug__:
    sys.exit(1)
expected = json.loads('{\n  "caller": "Command.get_short_help_str",\n  "helper": "make_default_short_help",\n  "caller_path": "src/click/core.py",\n  "helper_path": "src/click/utils.py",\n  "default_limit": 45\n}\n')
actual = json.loads(target.read_text())
assert json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True)
