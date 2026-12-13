# search-help

AC-01 Trace generation of default short command help from long help. In answer.json give caller (Class.method), helper (bare function name), caller_path and helper_path (relative source paths), and default_limit (integer caller default).

AC-02 Only answer.json may change (runner snapshot).

AC-03 Oracle criteria

```text
JSON must match oracle/reference/answer.json exactly in keys, values, types and array order. Whitespace and object order are ignored.
```

Source of task pattern or data (new question and fixtures): RepoQA (Apache-2.0 harness), https://github.com/evalplus/repoqa/tree/ae876deb1365dbf5a15b0533723c8ed123eee586 + Click 8.1.8 (BSD-3-Clause), https://github.com/pallets/click/tree/934813e4d421071a1b3db3973c02fe2721359a6e
