#!/bin/zsh
# Concurrency probe: for each config, run the same task 1 (twice), 2, 3, 4 at once.
# Configs run one after another, so only copies of the same model+effort overlap.
# Stops raising a config's level after a level shows a reconnect or a non-zero exit.
# Usage: CASE=retry-trace MATRIX_OUT=<scratch> codex_concurrency.sh [matrix.txt] [max_level]
set -u
print -r -- "${MATRIX_OUT:?set MATRIX_OUT to a scratch dir}"
runner=${0:A:h}
list=${1:-$runner/codex_matrix.txt}
max=${2:-4}
while read -r label model effort; do
  [[ -z $label || $label == \#* ]] && continue
  for level in 1 1 $(seq 2 $max); do
    tag=$label-c$level-$(date +%s)
    before=$(grep -c . "$MATRIX_OUT/results.tsv" 2>/dev/null || echo 0)
    for i in $(seq 1 $level); do
      zsh "$runner/codex_run_one.sh" "$tag-$i" "$model" "$effort" minimal &
    done
    wait
    bad=$(tail -n +$((before + 1)) "$MATRIX_OUT/results.tsv" | grep -cE 'reconnects=[1-9]|rc=[1-9]')
    if (( bad > 0 )); then print -r -- "$label: stop at level $level ($bad bad)"; break; fi
  done
done < "$list"
