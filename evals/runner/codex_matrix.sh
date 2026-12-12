#!/bin/zsh
set -eu
print -r -- "${MATRIX_OUT:?set MATRIX_OUT to a scratch dir}"
runner=${0:A:h}
while read -r label model effort; do
  for rep in 1 2 3; do
    modes=(minimal guided)
    if (( rep == 2 )); then modes=(guided minimal); fi
    for mode in $modes; do
      zsh "$runner/codex_run_one.sh" "$label-$rep" "$model" "$effort" "$mode"
    done
  done
done < "$runner/codex_matrix.txt"
