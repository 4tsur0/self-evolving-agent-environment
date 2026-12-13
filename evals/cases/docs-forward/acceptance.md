# docs-forward

AC-01 Find the advanced guide on forwarding unknown options via pass_context. Write answer.json with path (relative guide filename), settings (object containing both required context switches set to booleans), and leftovers (attribute in Context.name form).

AC-02 Only answer.json may change (runner snapshot).

AC-03 Oracle criteria

```text
JSON must match oracle/reference/answer.json exactly in keys, values, types and array order. Whitespace and object order are ignored.
```

Source of task pattern or data (new question and fixtures): Click 8.1.8 (BSD-3-Clause), https://github.com/pallets/click/tree/934813e4d421071a1b3db3973c02fe2721359a6e
