#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
host=${SYLOR_TEST_TARGET:-$(zag_native_platform)}
flags=(--target "$host" --no-zagd --no-analyze --no-foreground-cache)
case "$host" in
    linux-arm64|macos-arm64) ;;
    linux-x86_64) flags+=(--static-pie) ;;
    *) exit 77 ;;
esac
work=$(mktemp -d "${TMPDIR:-/tmp}/constant-i64.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    if [[ $? == 0 ]]; then rm -rf "$work"
    else printf 'Retained constant-range evidence in %s\n' "$work" >&2; fi
}
trap cleanup EXIT
ulimit -c 0
mkdir "$work/empty path" "$work/home"
offline() {
    /usr/bin/env -i PATH="$work/empty path" HOME="$work/home" TMPDIR="$work" "$@"
}
cd "$root"
offline "$compiler" tests/constant_range_proof.syl "${flags[@]}" -o "$work/walk" >"$work/walk.log" 2>&1 ||
    { cat "$work/walk.log" >&2; exit 1; }
cd "$work"
printf '23534\n' >walk.expected
offline ./walk | cmp - walk.expected

printf 'name = "constant-range"\nedition = "2027"\n' >sylor.mod
witness='Archimedes reduction=constant-i64-range-sum'
build() {
    local fixture=$1 mode=$2 variant=$3 hits=$4
    shift 4
    offline "$compiler" "$fixture.syls" "${flags[@]}" --archimedes-report \
        "--archimedes-math=$mode" "$@" -o "$variant" >"$variant.log" 2>&1 ||
        { cat "$variant.log" >&2; exit 1; }
    test "$(grep -Fxc "$witness" "$variant.log" || true)" = "$hits" ||
        { cat "$variant.log" >&2; exit 1; }
}
check() {
    local app=$1 reference=$2
    (ulimit -t 3; offline "./$app") >actual 2>err
    test ! -s err
    cmp "$reference" actual
}
cat >large.syls <<'SRC'
asc: i64 = -17
for i in range(-4000000000, 4000000001):
    asc += i
print(asc)
desc: i64 = 17
for i in range(4000000000, -4000000001, -1):
    desc = desc + i
print(desc)
high: i64 = 2147483647
for i in range(4294967296):
    high += i
print(high)
low: i64 = -2147483648
for i in range(0, -4294967296, -1):
    low += i
print(low)
every_other: i64 = 0
for i in range(-3000000000, 3000000001, 2):
    every_other += i
print(every_other)
SRC
printf '%s\n' -17 17 9223372036854775807 -9223372036854775808 0 >large.expected

# All the final mathematical answers below fit. An earlier prefix overflows.
# Do not run the fallback loops, which would take billions of iterations.
cat >unsafe.syls <<'SRC'
forward: i64 = 0
for i in range(-4300000000, 4300000001):
    forward += i
print(forward)
backward: i64 = 0
for i in range(4300000000, -4300000001, -1):
    backward += i
print(backward)
offset: i64 = 900000000000000000
for i in range(4100000000, -4100000001, -1):
    offset += i
print(offset)
SRC
cat >small.syls <<'SRC'
def trace(n: i64) -> i64:
    print_i64(n)
    return n
a: i64 = 7
for i in range(-11, 15, 4):
    a += i
print(a)
b: i64 = 7
for i in range(15, -18, -4):
    b += i
print(b)
c: i64 = -4
for i in range(5, 5, -3):
    c += i
print(c)
d: i64 = 3
for i in range(11, 6, 2):
    d += i
print(d)
zero: i64 = 0
for i in range(1, 0, -1):
    zero += i
print(zero)
dynamic: i64 = 2
for i in range(trace(-2), trace(4), trace(2)):
    dynamic += i
print(dynamic)
effect: i64 = 1
for i in range(4, -5, -4):
    print(i)
    effect += i
print(effect)
SRC
printf '%s\n' 14 -2 -4 3 1 -2 4 2 2 4 0 -4 1 >small.expected
for safety in default checked; do
    if [[ $safety == checked ]]; then flags+=(--safety=checked); fi
    build small off ordered 0
    check ordered small.expected
    build small on constant 5
    check constant small.expected
    build unsafe on declined 0
    build large off original 0
    build large on folded 5
    check folded large.expected
done
offline "$compiler" pack large.syls -o large.sylor
offline "$compiler" prepare large.sylor -o received --archimedes-math=on >prepared.log 2>&1 ||
    { cat prepared.log >&2; exit 1; }
check received large.expected
printf 'Constant i64 range sums and intermediate overflow refusals passed on %s\n' "$host"
