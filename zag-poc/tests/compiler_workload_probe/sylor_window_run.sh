#!/usr/bin/env bash
# OUT ROW_FIXTURES MAIN_ZAG_POC BASE_DRIVER FP_ZAG_POC FP_DRIVER CPU
set -euo pipefail
test "$#" -eq 7
T=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$1"
out=$(realpath "$1")
fixtures=$(realpath "$2")
main=$(realpath "$3"); base=$(realpath "$4")
fp=$(realpath "$5"); region=$(realpath "$6")
python3 "$T/sylor_window_source.py" "$fixtures" "$out"
PYTHONPATH="$T" python3 -c 'import sylor_window_source as s; print(s.parts()[0])' > "$out/controls.syl"
cat "$T/sylor_window_controls.syl" >> "$out/controls.syl"
compile() {
    local name="$1" src="$2"
    (cd "$main"; "$base" "$src" "$out/$name-legacy")
    (cd "$fp"; "$region" "$src" "$out/$name-region")
}
compile controls "$out/controls.syl"
"$out/controls-legacy"; "$out/controls-region"
echo '10 guard fixtures, one known unsafe mutation and 504 guarded calls per Sylor path passed'
for kind in perf grid; do
    for shape in cursor window; do
        dir="$fixtures"
        if [[ "$shape" == window ]]; then dir="$out"; fi
        compile "$shape-$kind" "$dir/$shape-$kind.syl"
        for mode in legacy region; do mv "$out/$shape-$kind-$mode" "$out/$shape-$mode-$kind"; done
        flags=(-std=c++20 -O3 -march=native -ffp-contract=off -fno-fast-math)
        g++ "${flags[@]}" -fno-tree-loop-vectorize -fno-tree-slp-vectorize "$dir/$shape-$kind.cpp" -o "$out/$shape-scalar-$kind"
        g++ "${flags[@]}" "$dir/$shape-$kind.cpp" -o "$out/$shape-fast-$kind"
    done
done
python3 "$T/sylor_window_trial.py" "$out" --cpu "$7" --csv "$out/paired.csv"
