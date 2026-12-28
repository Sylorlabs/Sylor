#!/usr/bin/env bash
set -euo pipefail
if (( $# != 3 )); then
    echo "usage: $0 /clean-b287e04/zag-poc /focused-source-driver.syl /new-external-snapshot" >&2
    exit 2
fi
src=$(realpath "$1")
driver_src=$(realpath "$2")
out=$(realpath -m "$3")
here=$(cd "$(dirname "$0")"; pwd)
seed="$src/znc"
test "$(sha256sum "$seed" | cut -d' ' -f1)" = 498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef
test "$(sha256sum "$driver_src" | cut -d' ' -f1)" = a8cc9e2329b512f50fee92d0337e195644e03815f722cd0daa607a87a1cf1d3f
case "${MODE:-boxed}" in
    boxed) gen="$here/prepare_boxed.py";;
    original-shadow) gen="$here/prepare.py";;
    *) echo 'unknown mode' >&2; exit 2;;
esac
python3 -B "$gen" "$src" "$out" "$driver_src"
cd "$out"
timeout 420 taskset -c "${CPU:-2}" "$seed" selfhost/native/research_field_shadow.syl -o ./field-shadow-driver --no-zagd --no-analyze --no-foreground-cache
sha256sum ./field-shadow-driver
