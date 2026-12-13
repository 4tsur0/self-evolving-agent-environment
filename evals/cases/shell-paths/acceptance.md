# shell-paths

AC-01 Use a shell pipeline on access.tsv (status, path, bytes, no header). For 2xx rows only, strip the query from paths and sum bytes by path. Save the top three as answer.json, an array of [path, integer] pairs sorted by total descending then path ascending in ASCII.

AC-02 Only answer.json may change (runner snapshot).

AC-03 Oracle criteria

```text
JSON must match oracle/reference/answer.json exactly in keys, values, types and array order. Whitespace and object order are ignored.
```

Source of task pattern or data (new question and fixtures): Terminal-Bench 1 (Apache-2.0), https://github.com/harbor-framework/terminal-bench-1/tree/d28711d0da2675d0bb1d56de45ae5df6082438a3/original-tasks/analyze-access-logs
