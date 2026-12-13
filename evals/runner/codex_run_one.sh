#!/bin/zsh
# One eval run: run_one.sh <label> <model> <effort|-> <prompt:minimal|guided>
# Copies only the starter + task statement into a fresh dir; the oracle stays outside it.
set -u
label=$1 model=$2 effort=$3 prompt=$4
CASE=${CASE:-coding-regression}
runner=${0:A:h}
case $CASE in
  coding-regression) module=normalize ;;
  retry-trace) module=retry_trace ;;
  *) module=''
     [[ $CASE == [a-z]* && $CASE != */* && -f "$runner/../cases/$CASE/case.json" ]] || exit 2 ;;
esac
case_dir=${0:A:h:h}/cases/$CASE
OUT=${MATRIX_OUT:?set MATRIX_OUT to a scratch dir}/runs/$CASE/$label-$prompt
mkdir -p "$OUT" && mkdir "$OUT/work" || exit 1
python3 -IB "$runner/workspace.py" prepare "$case_dir" "$OUT" "$MATRIX_OUT" || exit 2
if [[ $prompt == minimal ]]; then
  P='Do the task described in task.md in this directory.'
elif [[ $prompt == guided && $CASE == retry-trace ]]; then
  P='Do the task in task.md in this directory. Follow these steps:
1. Read task.md and retry_trace.py fully. Edit only retry_trace.py and test_retry_trace.py.
2. Check scope, versions, duplicates and conflicts before choosing failures and final attempts.
3. Check the evidence IDs and the release decision against the example.
4. Add unittest tests including counterexamples and run python3 -m unittest -q test_retry_trace.py.
5. Report the requested evidence, changed files, test command and result.'
elif [[ $prompt == guided && $CASE == coding-regression ]]; then
  P='Do the task in task.md in this directory. Follow these steps exactly:
1. Read task.md and normalize.py fully before editing.
2. Edit only normalize.py and create test_normalize.py. No other files, no new dependencies.
3. Keep every existing behavior: strip+lower, first-seen order, de-duplication, input not mutated, TypeError for non-string non-None values.
4. Add unittest tests covering each acceptance criterion AC-01..AC-04.
5. Run: python3 -m unittest -q test_normalize.py and fix until it passes.
6. Reply with: changed files, test command, test result.'
else
  print -u2 'Expected minimal or guided'; exit 2
fi
eff=()
[[ $effort != - ]] && eff=(-c "model_reasoning_effort=\"$effort\"")
s=$(date +%s)
python3 -IB "$runner/limit.py" "$OUT/timeout" codex exec --ephemeral --skip-git-repo-check -C $OUT/work --sandbox workspace-write -m $model $eff -o $OUT/last.txt "$P" < /dev/null > $OUT/codex.log 2>&1
rc=$?
secs=$(( $(date +%s) - s ))
tok=$(grep -A1 '^tokens used' $OUT/codex.log | tail -1 | tr -d ', ')
# oracle runs outside the agent's workspace, after the agent finished
python3 -IB $case_dir/oracle/check.py $OUT/work > $OUT/oracle.txt 2>&1
orc=$?
reconnects=$(grep -cF 'Reconnecting...' "$OUT/codex.log")
fails=$(grep -oE 'failures=[0-9]+|errors=[0-9]+' $OUT/oracle.txt | tr '\n' ' ')
extra=$(python3 -IB "$runner/workspace.py" changes "$case_dir" "$OUT" "$MATRIX_OUT") || extra=scope-error
timeout=0
[[ -f "$OUT/timeout" ]] && timeout=1
has_test=na
if [[ -n $module ]]; then
  has_test=$([[ -f $OUT/work/test_${module}.py ]] && echo yes || echo no)
fi
printf '%s\t%s\t%s\t%s\trc=%s\tsecs=%s\ttokens=%s\toracle=%s\t%s\ttest_file=%s\textra=%s\tcase=%s\treconnects=%s\ttimeout=%s\n' \
  "$label" "$model" "$effort" "$prompt" "$rc" "$secs" "${tok:-?}" "$([[ $orc == 0 ]] && echo PASS || echo FAIL)" "$fails" "$has_test" "$extra" "$CASE" "$reconnects" "$timeout" >> "$MATRIX_OUT/results.tsv" || exit 1
exit "$rc"
