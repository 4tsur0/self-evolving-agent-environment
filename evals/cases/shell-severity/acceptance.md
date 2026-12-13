# shell-severity

AC-01 Use shell text tools to aggregate logs/**/*.log (include files immediately in logs and hidden files). Count by first whitespace field only. Write answer.json mapping ERROR, WARNING and INFO to integer counts. Ignore other levels.

AC-02 Only answer.json may change (runner snapshot).

AC-03 Oracle criteria

```text
JSON must match oracle/reference/answer.json exactly in keys, values, types and array order. Whitespace and object order are ignored.
```

Source of task pattern or data (new question and fixtures): Terminal-Bench 1 (Apache-2.0), https://github.com/harbor-framework/terminal-bench-1/tree/d28711d0da2675d0bb1d56de45ae5df6082438a3/original-tasks/log-summary
