"""Check a candidate in an approved isolated workspace."""
import json
from pathlib import Path
import sys

target = Path(sys.argv[1]) / "answer.json"
if not target.is_file() or target.is_symlink() or not __debug__:
    sys.exit(1)
expected = json.loads('{\n  "path": "docs/options.rst",\n  "parameter": "auto_envvar_prefix",\n  "example": "WEB_RUN_SERVER_HOST",\n  "derived": "APP_SYNC_FILES_TARGET_DIR"\n}\n')
actual = json.loads(target.read_text())
assert json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True)
