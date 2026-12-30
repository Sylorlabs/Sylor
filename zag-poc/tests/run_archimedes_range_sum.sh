#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
compiler=${ZNC:-"$root/archimedes"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
case "${SYLOR_TEST_TARGET:-$(uname -s):$(uname -m)}" in
    macos-arm64|Darwin:arm64) host=macos-arm64 ;;
    linux-arm64|Linux:aarch64|Linux:arm64) host=linux-arm64 ;;
    linux-x86_64|Linux:x86_64|Linux:amd64) host=linux-x86_64 ;;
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
target_flags=(--target "$host")
if [[ $host == linux-x86_64 ]]; then target_flags+=(--static-pie); fi
build() {
    local fixture=$1 mode=$2 safety=$3 output=$4
    shift 4
    local flags=("${target_flags[@]}" "--archimedes-math=$mode" --archimedes-report)
    if [[ $safety == checked ]]; then flags+=(--safety=checked); fi
    offline "$compiler" "$fixture.syls" "${flags[@]}" --no-analyze --no-zagd \
        --no-foreground-cache -o "$output" "$@" >"$output.build" 2>&1 ||
        { cat "$output.build" >&2; return 1; }
}
run() {
    local program=$1 status=0
    shift
    (ulimit -t 10; offline "./$program" "$@") >"$program.out" 2>"$program.err" || status=$?
    printf '%s\n' "$status" >"$program.status"
}
cat >eligible.syls <<'SRC'
def accumulate(n: i64, seed: i64) -> i64:
    total: i64 = seed
    for i in range(n):
        total += i
    return total
def self_bound(seed: i64) -> i64:
    total: i64 = seed
    for i in range(total):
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
print(self_bound(5))
print(self_bound(-1))
print(0.1 + 0.2)
SRC
printf '%s\n' 76193340 51 -8 99 2 40 75 9223372036854775807 -9223372036854775805 15 -1 0.3 >eligible.expected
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
short_count: i32 = 5
short_total: i64 = 1
for i in range(short_count):
    short_total += i
print(short_total)
unsigned_total: u64 = 1
for i in range(n):
    unsigned_total += i
print(unsigned_total)
aliased: i64 = 3
address: *i64 = &aliased
for i in range(n):
    address.* = address.* + i
print(aliased)
let _: i64 = 0
for i in range(n):
    _ += i
print(19)
SRC
printf '%s\n' 3 70 10 0 1 2 3 4 10 6 8 14 10 15 11 11 13 19 >declined.expected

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

for unsigned_type in u64 usize; do
    cat >unsigned-count.syls <<SRC
n: $unsigned_type = (5 as $unsigned_type)
total: i64 = 0
for i in range(n):
    total += i
print(total)
SRC
    if build unsigned-count on checked "invalid-$unsigned_type" 2>/dev/null; then exit 1; fi
    grep -Fq "expected a signed i64-compatible integer range argument, found $unsigned_type" \
        "invalid-$unsigned_type.build"
    test ! -e "invalid-$unsigned_type"
done

cat >contract.syls <<'SRC'
def __op_i64() -> i64:
    return 0
n: i64 = 5
total: i64 = 1
for i in range(n):
    total += i
print(total)
SRC
build contract on checked contract
if grep -Fxq "$witness" contract.build; then exit 1; fi
run contract
grep -Fxq 0 contract.status
printf '11\n' | cmp - contract.out

cat >boundary.syls <<'SRC'
def accumulate(n: i64, seed: i64) -> i64:
    total: i64 = seed
    for i in range(n):
        total += i
    return total
n: i64 = _zag_str_to_i64(arg(1))
print(accumulate(n, -17))
print(accumulate(n, 2147483647))
print(accumulate(n, -9223372036854775807 - 1))
SRC
printf '%s\n' 9223372034707292143 9223372036854775807 -2147483648 >boundary.expected
for safety in default checked; do
    build boundary on "$safety" boundary
    grep -Fxq "$witness" boundary.build
    run boundary 4294967296
    grep -Fxq 0 boundary.status
    cmp boundary.expected boundary.out
    test ! -s boundary.err
done

if [[ $host == linux-x86_64 ]]; then
    # The second declaration reuses the same scalar slot on x86. A preceding
    # let by itself is insufficient evidence that the accumulator is fresh.
    cat >redeclared.syls <<'SRC'
def compute(n: i64) -> i64:
    let total: i64 = 7
    let total: i64 = total + 3
    for i in range(n):
        total += i
    return total
print(compute(4))
SRC
    build redeclared on checked redeclared
    if grep -Fxq "$witness" redeclared.build; then exit 1; fi
    run redeclared
    grep -Fxq 0 redeclared.status
    printf '16\n' | cmp - redeclared.out

    # Warm each direct-source code cache profile. A warm math build still needs
    # to emit the optimization witness when the user requests a report.
    cache_build() {
        local mode=$1 output=$2
        shift 2
        offline "$compiler" boundary.syls "${target_flags[@]}" "--archimedes-math=$mode" \
            --no-analyze --no-zagd --cache-report -o "$output" "$@" >"$output.build" 2>&1
    }
    cache_build off ordered-cold
    cache_build off ordered-warm
    cache_build on guarded-cold
    cache_build on guarded-warm
    cache_build on guarded-report --archimedes-report
    grep -q 'cache: MISS stored.*lowering_calls=1' ordered-cold.build
    grep -q 'cache: HIT.*lowering_calls=0' ordered-warm.build
    grep -q 'cache: MISS stored.*lowering_calls=1' guarded-cold.build
    grep -q 'cache: HIT.*lowering_calls=0' guarded-warm.build
    grep -q 'lowering_calls=1' guarded-report.build
    grep -Fxq "$witness" guarded-report.build
    cmp ordered-cold ordered-warm
    cmp guarded-cold guarded-warm
    cmp guarded-cold guarded-report
    if cmp -s ordered-cold guarded-cold; then exit 1; fi
    run guarded-warm 4294967296
    grep -Fxq 0 guarded-warm.status
    cmp boundary.expected guarded-warm.out
    test ! -s guarded-warm.err
fi
printf 'Guarded i64 range sums and ordinary fallback passed on %s\n' "$host"
