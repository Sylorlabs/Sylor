#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd)
pin=$(realpath "$1"); out=$(realpath -m "$2")
python3 -B "$here/../native_affine_quotient/prepare.py" "$pin" "$out" --sources-only
python3 -B "$here/reuse.py" "$out"
(cd "$out"; timeout -k 5s 120s "$pin/znc" build probe.syl --strict --no-analyze --no-zagd --no-foreground-cache -o probe)
# Both targets return three eight-byte words, matching native storage width.
sed 's/int32_t index;/int64_t index;/;s/,r.index);/,(int)r.index);/' "$here/../native_direct_range/cmain.c" > "$out/main.c"
gcc -std=c17 -O3 -march=native -c "$out/main.c" -o "$out/main.o"
for lane in matched reuse wide; do
    flags=()
    case "$lane" in reuse) flags=(-DREUSE);; wide) flags=(-DWIDE);; esac
    gcc -std=c17 -O3 -march=native "${flags[@]}" "$here/control.c" "$out/main.o" -o "$out/c17-$lane"
    g++ -std=c++20 -O3 -march=native "${flags[@]}" -x c++ "$here/control.c" -x none "$out/main.o" -o "$out/cpp20-$lane"
done
python3 -B "$here/test.py" "$out" "$3"
