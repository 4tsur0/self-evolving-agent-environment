"""Check a candidate in an approved isolated workspace."""
import json
from pathlib import Path
import sys

target = Path(sys.argv[1]) / "tags.py"
if not target.is_file() or target.is_symlink() or not __debug__:
    sys.exit(1)
import ast

tree = ast.parse(target.read_text())
functions = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
for name in ("first", "count"):
    assert any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "parse"
               for n in ast.walk(functions[name]))
splits = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
          and isinstance(n.func, ast.Attribute) and n.func.attr == "split"]
assert len(splits) == 1 and splits[0] in list(ast.walk(functions["parse"]))
scope = {}
exec(compile(tree, str(target), "exec"), scope)
for text, expected in [("", []), (" , ,", []), (" A ,b,, A ", ["A", "b", "A"]), ("a b", ["a b"])]:
    assert scope["parse"](text) == expected
    assert scope["first"](text) == (expected[0] if expected else None)
    assert scope["count"](text) == len(expected)
