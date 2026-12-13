# search-env

AC-01 Locate the Option method implementing the automatic environment prefix fallback and its superclass implementation. Write answer.json with path (shared relative source path), override and base (Class.method each), guard (bare Option attribute enabling auto lookup), and explicit_first (boolean, whether a resolved explicit value wins).

AC-02 Only answer.json may change (runner snapshot).

AC-03 Oracle criteria

```text
JSON must match oracle/reference/answer.json exactly in keys, values, types and array order. Whitespace and object order are ignored.
```

Source of task pattern or data (new question and fixtures): RepoQA (Apache-2.0 harness), https://github.com/evalplus/repoqa/tree/ae876deb1365dbf5a15b0533723c8ed123eee586 + Click 8.1.8 (BSD-3-Clause), https://github.com/pallets/click/tree/934813e4d421071a1b3db3973c02fe2721359a6e
