#!/usr/bin/env bash
set -euo pipefail
src=$(realpath "$1")
seed=$(realpath "$2")
kit=$(cd -- "$(dirname -- "$0")" && pwd)
pin=b287e04fe118595f577f877fae29f70bb87a8133
test "$(sha256sum "$seed" | cut -d ' ' -f1)" = 498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
git -C "$src" archive "$pin" zag-poc/std zag-poc/selfhost | tar -x -C "$w"
cd "$w/zag-poc"
python3 -B "$kit/../native_cmov_backend/patch_backend.py" selfhost/native
python3 -B "$kit/patch_integration.py" selfhost/native
cp "$kit"/{zir_select_publish,required_select_probe}.syl selfhost/native/
cp "$kit/../native_zir_selection/zir_select.syl" selfhost/native/
sed -n '/^fn zsel_cli_request(/,/^fn zsel_equal_bytes(/{ /^fn zsel_equal_bytes(/d;p; }' selfhost/native/zir_select_publish.syl >cli_only.syl
sed '/^@import/d' "$kit/cli_select_probe.syl" >>cli_only.syl
"$seed" build cli_only.syl --no-zagd --no-analyze --no-foreground-cache -o cli-only
python3 -B "$kit/replay_cli.py" cli-only
python3 -B "$kit/extract.py" selfhost/native
python3 -B "$kit/make_fixture.py" "$kit/../native_zir_selection/stock_control.syl" expanded.syl
"$seed" check expanded.syl --strict --no-zagd
timeout -k 5s 155s "$seed" build selfhost/native/required_select_probe.syl --no-zagd --no-analyze --no-foreground-cache -o probe
./probe "$PWD/expanded.syl" "$PWD/expanded-raw" "$PWD/expanded-rank" "$PWD/expanded-clamp" "$PWD/expanded-rejected"
for f in expanded-raw expanded-rank expanded-clamp; do
    rc=0; "./$f" || rc=$?; test "$rc" -eq 42
done
test ! -e expanded-rejected
sha256sum -c "$kit/observed.sha256"
