# refactor-tags

AC-01 Replace duplicated parsing in tags.py with one shared top-level function parse(text) called directly by both public functions. Preserve their behavior. parse returns a list of stripped nonempty comma-separated strings, keeping order, duplicates and case. Use one split call site in parse and none elsewhere. No dependencies.

AC-02 Only tags.py may change (runner snapshot).

AC-03 Oracle criteria

```text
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

```

Source of task pattern or data (new question and fixtures): SWE-bench (MIT harness), https://github.com/SWE-bench/SWE-bench/tree/02e7a74ffd0b707aab73d203fe87bdc7c76afc8e
