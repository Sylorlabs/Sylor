#!/usr/bin/env bash
set -euo pipefail
root=$(realpath "$1")
seed=$(realpath "$2")
kit=$(cd -- "$(dirname -- "$0")" && pwd)
pin=b287e04fe118595f577f877fae29f70bb87a8133
test "$(sha256sum "$seed" | cut -d ' ' -f1)" = 498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
git -C "$root" archive "$pin" zag-poc/std zag-poc/selfhost | tar -x -C "$w"
cd "$w/zag-poc"
cp "$kit"/{encode_once,encode_once_probe,encode_actual_probe}.syl selfhost/native/
"$seed" build selfhost/native/encode_once_probe.syl --no-zagd --no-analyze --no-foreground-cache -o mini
./mini "$PWD/minimal-elf"
rc=0; ./minimal-elf || rc=$?; test "$rc" -eq 42
test "$(sha256sum minimal-elf | cut -d ' ' -f1)" = f722e33dbdb672ef1a95c13faffe34674ce6e43806868aace8978d86e49ffe4e
if [ "${3:-}" = "--actual" ]; then
    prior="$kit/../native_required_selection"
    python3 -B "$kit/../native_cmov_backend/patch_backend.py" selfhost/native
    python3 -B "$prior/patch_integration.py" selfhost/native
    cp "$kit/../native_zir_selection/zir_select.syl" selfhost/native/
    python3 -B "$prior/extract.py" selfhost/native
    python3 -B "$prior/make_fixture.py" "$kit/../native_zir_selection/stock_control.syl" expanded.syl
    "$seed" check expanded.syl --strict --no-zagd
    timeout -k 5s 155s "$seed" build selfhost/native/encode_actual_probe.syl --no-zagd --no-analyze --no-foreground-cache -o actual
    ./actual "$PWD/expanded.syl" "$PWD/expanded-raw" "$PWD/expanded-rank" "$PWD/expanded-clamp"
    for f in expanded-raw expanded-rank expanded-clamp; do rc=0; "./$f" || rc=$?; test "$rc" -eq 42; done
    sha256sum -c "$prior/observed.sha256"
fi
