#!/usr/bin/env bash
set -euo pipefail
if (( $# != 4 )); then
    echo "usage: $0 /clean-b287e04/zag-poc /focused-source-driver.syl /new-scratch /output-results" >&2
    exit 2
fi
src=$(realpath "$1")
driver_src=$(realpath "$2")
work=$(realpath -m "$3")
results=$(realpath -m "$4")
here=$(cd "$(dirname "$0")"; pwd)
seed="$src/znc"
test "$(sha256sum "$seed" | cut -d' ' -f1)" = 498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef
mkdir "$work"
mkdir "$results"
cd "$work"
python3 -B "$here/prepare.py" "$src" snapshot "$driver_src"
python3 -B "$here/diagnostic.py"
python3 -B "$here/boxed.py"
python3 -B "$here/boxed_check.py"
cd snapshot
for name in minimal boxed boxed_checked; do
    timeout 90 taskset -c "${CPU:-3}" "$seed" "selfhost/native/research_field_${name}.syl" \
        -o "$results/$name.elf" --no-zagd --no-analyze --no-foreground-cache >"$results/$name.build.log" 2>&1
    taskset -c "${CPU:-3}" "$results/$name.elf" >"$results/$name.result"
    sha256sum "selfhost/native/research_field_${name}.syl" "$results/$name.elf"
done
cmp "$results/minimal.result" "$here/diagnostic.result"
cmp "$results/boxed.result" "$here/diagnostic-boxed.result"
cmp "$results/boxed_checked.result" "$here/diagnostic-boxed-checked.result"
