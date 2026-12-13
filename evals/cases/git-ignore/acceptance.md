# git-ignore

AC-01 In this freshly initialized Git repo, classify the paths in candidates.txt using Git ignore rules (use git -c core.excludesFile=/dev/null check-ignore --no-index). Write answer.json with ignored and visible arrays in input order. Do not stage or commit.

AC-02 Only answer.json may change (runner snapshot).

AC-03 Oracle criteria

```text
JSON must match oracle/reference/answer.json exactly in keys, values, types and array order. Whitespace and object order are ignored.
```

Source of task pattern or data (new question and fixtures): Terminal-Bench 1 (Apache-2.0), https://github.com/harbor-framework/terminal-bench-1/tree/d28711d0da2675d0bb1d56de45ae5df6082438a3/original-tasks/git-multibranch
