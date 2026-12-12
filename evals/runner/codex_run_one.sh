#!/bin/zsh
# One eval run: run_one.sh <label> <model> <effort|-> <prompt:minimal|guided>
# Copies only the starter + task statement into a fresh dir; the oracle stays outside it.
set -u
label=$1 model=$2 effort=$3 prompt=$4
REPO=/Users/atsuro/AI/self-evolving-agent-environment
CASE=$REPO/evals/cases/coding-regression
OUT=${MATRIX_OUT:?set MATRIX_OUT to a scratch dir}/runs/$label-$prompt
rm -rf $OUT; mkdir -p $OUT/work
cp $CASE/starter/normalize.py $OUT/work/
# task statement without the oracle/admin paragraph
sed '/^`starter\/`/d' $CASE/task.md > $OUT/work/task.md
if [[ $prompt == minimal ]]; then
  P='Do the task described in task.md in this directory.'
else
  P='Do the task in task.md in this directory. Follow these steps exactly:
1. Read task.md and normalize.py fully before editing.
2. Edit only normalize.py and create test_normalize.py. No other files, no new dependencies.
3. Keep every existing behavior: strip+lower, first-seen order, de-duplication, input not mutated, TypeError for non-string non-None values.
4. Add unittest tests covering each acceptance criterion AC-01..AC-04.
5. Run: python3 -m unittest -q test_normalize.py and fix until it passes.
6. Reply with: changed files, test command, test result.'
fi
eff=()
[[ $effort != - ]] && eff=(-c "model_reasoning_effort=\"$effort\"")
s=$(date +%s)
codex exec --ephemeral --skip-git-repo-check -C $OUT/work --sandbox workspace-write -m $model $eff -o $OUT/last.txt "$P" < /dev/null > $OUT/codex.log 2>&1
rc=$?
secs=$(( $(date +%s) - s ))
tok=$(grep -A1 '^tokens used' $OUT/codex.log | tail -1 | tr -d ', ')
# oracle runs outside the agent's workspace, after the agent finished
python3 -I $CASE/oracle/check.py $OUT/work > $OUT/oracle.txt 2>&1
orc=$?
tests=$(grep -cE '^Ran [0-9]+' $OUT/oracle.txt)
fails=$(grep -oE 'failures=[0-9]+|errors=[0-9]+' $OUT/oracle.txt | tr '\n' ' ')
extra=$(cd $OUT/work && ls | grep -vE '^(normalize.py|task.md|test_normalize.py|__pycache__)$' | tr '\n' ' ')
has_test=$([[ -f $OUT/work/test_normalize.py ]] && echo yes || echo no)
printf '%s\t%s\t%s\t%s\trc=%s\tsecs=%s\ttokens=%s\toracle=%s\t%s\ttest_file=%s\textra=%s\n' \
  $label $model $effort $prompt $rc $secs ${tok:-?} $([[ $orc == 0 ]] && echo PASS || echo FAIL) "$fails" $has_test "$extra" >> $MATRIX_OUT/results.tsv
