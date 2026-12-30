#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
compiler=${ZNC:-"$root/archimedes"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
case "$(uname -s):$(uname -m)" in
    Darwin:arm64) host=macos-arm64 ;;
    Linux:aarch64|Linux:arm64) host=linux-arm64 ;;
    Linux:x86_64|Linux:amd64) host=linux-x86_64 ;;
    *) exit 77 ;;
esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-range-proof.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    if [[ $? != 0 ]]; then printf 'Range-sum optimization logs retained in %s\n' "$work" >&2
    else rm -rf "$work"; fi
}
trap cleanup EXIT
ulimit -c 0
mkdir "$work/Empty path" "$work/Fresh home"
cd "$work"
printf 'name = "range-proof"\nedition = "2027"\n' >sylor.mod
offline() {
    /usr/bin/env -i PATH="$work/Empty path" HOME="$work/Fresh home" TMPDIR="$work" "$@"
}
witness='Archimedes reduction=guarded-i64-range-sum'
build() {
    local fixture=$1 mode=$2 safety=$3 output=$4
    local flags=(--target "$host")
    if [[ $safety == checked ]]; then flags+=(--safety=checked); fi
    if [[ $host == macos-arm64 ]]; then
        flags+=(--archimedes=balanced "--archimedes-math=$mode" --archimedes-report)
    fi
    offline "$compiler" "$fixture.syls" "${flags[@]}" --no-analyze --no-zagd \
        --no-foreground-cache -o "$output" >"$output.build" 2>&1 ||
        { cat "$output.build" >&2; return 1; }
}
run() {
    local program=$1 status=0
    (ulimit -t 10; offline "./$program") >"$program.out" 2>"$program.err" || status=$?
    printf '%s\n' "$status" >"$program.status"
}
cat >eligible.syls <<'SRC'
def accumulate(n: i64, seed: i64) -> i64:
    total: i64 = seed
    for i in range(n):
        total += i
    return total
n: i64 = 12345
total = 0
for i in range(n):
    total += i
print(total)
print(accumulate(-4, 51))
print(accumulate(0, -8))
print(accumulate(1, 99))
print(accumulate(2, 1))
print(accumulate(10, -5))
print(accumulate(11, 20))
print(accumulate(3, 9223372036854775804))
print(accumulate(3, -9223372036854775807 - 1))
print(0.1 + 0.2)
SRC
printf '%s\n' 76193340 51 -8 99 2 40 75 9223372036854775807 -9223372036854775805 0.3 >eligible.expected
cat >overflow.syls <<'SRC'
def accumulate(n: i64, seed: i64) -> i64:
    total: i64 = seed
    for i in range(n):
        total += i
    return total
print(accumulate(3, 9223372036854775807))
SRC
cat >declined.syls <<'SRC'
def bound(n: i64) -> i64:
    print_i64(70)
    return n
n: i64 = 5
tiny: i64 = 0
for i in range(3):
    tiny += i
print(tiny)
from_call: i64 = 0
for i in range(bound(n)):
    from_call += i
print(from_call)
second: i64 = 0
for i in range(n):
    print(i)
    second += i
print(second)
stepped: i64 = 0
for i in range(0, n, 2):
    stepped += i
print(stepped)
continued: i64 = 0
for i in range(n):
    if i == 2:
        continue
    continued += i
print(continued)
shadowed: i64 = 14
for shadowed in range(n):
    shadowed += shadowed
print(shadowed)
narrow: i32 = 0
for i in range(n):
    narrow += i
print(narrow)
changed: i64 = 0
changed = 5
for i in range(n):
    changed += i
print(changed)
SRC
printf '%s\n' 3 70 10 0 1 2 3 4 10 6 8 14 10 15 >declined.expected

for safety in default checked; do
    for fixture in eligible overflow declined; do
        base="$fixture-$safety-off"
        build "$fixture" off "$safety" "$base"
        run "$base"
        if [[ $fixture != overflow ]]; then
            grep -Fxq 0 "$base.status"
            cmp "$fixture.expected" "$base.out"
        fi
        if grep -Fxq "$witness" "$base.build"; then exit 1; fi
        if [[ $host != macos-arm64 ]]; then continue; fi
        candidate="$fixture-$safety-on"
        build "$fixture" on "$safety" "$candidate"
        run "$candidate"
        cmp "$base.status" "$candidate.status"
        cmp "$base.out" "$candidate.out"
        cmp "$base.err" "$candidate.err"
        if [[ $fixture == declined ]]; then
            if grep -Fxq "$witness" "$candidate.build"; then exit 1; fi
        else
            grep -Fxq "$witness" "$candidate.build"
        fi
    done
done

if [[ $host == macos-arm64 ]]; then
    cat >boundary.syls <<'SRC'
n: i64 = 4294967296
total: i64 = -17
for i in range(n):
    total += i
print(total)
SRC
    for safety in default checked; do
        build boundary on "$safety" boundary
        grep -Fxq "$witness" boundary.build
        run boundary
        grep -Fxq 0 boundary.status
        printf '9223372034707292143\n' | cmp - boundary.out
    done
fi
printf 'Guarded i64 range sums and ordinary fallback passed on %s\n' "$host"
