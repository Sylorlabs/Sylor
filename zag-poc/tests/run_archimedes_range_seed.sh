#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
host=${SYLOR_TEST_TARGET:-$(zag_native_platform)}
flags=(--target "$host" --no-zagd --no-analyze --no-foreground-cache)
exe=("${flags[@]}")
case "$host" in
    macos-arm64|linux-arm64) ;;
    linux-x86_64) exe+=(--static-pie) ;;
    *) exit 77 ;;
esac
work=$(mktemp -d "${TMPDIR:-/tmp}/seed-range.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [[ $status == 0 ]]; then rm -rf "$work"
    else printf 'Retained range-seed evidence in %s\n' "$work" >&2; fi
}
trap cleanup EXIT
ulimit -c 0
mkdir "$work/empty" "$work/home"
offline() {
    /usr/bin/env -i PATH="$work/empty" HOME="$work/home" TMPDIR="$work" "$@"
}
cd "$root"
offline "$compiler" tests/seed_range_prefix_proof.syl "${exe[@]}" -o "$work/proof" >"$work/proof.log" 2>&1 ||
    { cat "$work/proof.log" >&2; exit 1; }
cd "$work"
printf '6250\n' >proof.expected
offline ./proof | cmp - proof.expected
printf 'name = "seed-range"\nedition = "2027"\n' >sylor.mod
witness='Archimedes reduction=seed-guarded-i64-range-sum'
build() {
    local src=$1 output=$2 mode=$3
    shift 3
    offline "$compiler" "$src" "${exe[@]}" --archimedes-report "--archimedes-math=$mode" \
        -o "$output" "$@" >"$output.build" 2>&1 || { cat "$output.build" >&2; return 1; }
}
compare() {
    local app=$1 expected=$2
    shift 2
    (ulimit -t 3; offline "./$app" "$@") >actual 2>diagnostics
    test ! -s diagnostics
    cmp "$expected" actual
}
cat >large.syls <<'SRC'
def seed(value: i64) -> i64:
    print_i64(37)
    return value

def ascend(initial: i64) -> i64:
    total: i64 = seed(initial)
    for point in range(-4000000000, 4000000001):
        total += point
    return total

def descend(initial: i64) -> i64:
    total: i64 = seed(initial)
    for point in range(4000000000, -4000000001, -1):
        total += point
    return total

def upper(initial: i64) -> i64:
    total: i64 = seed(initial)
    for point in range(4294967296):
        total += point
    return total

def lower(initial: i64) -> i64:
    total: i64 = seed(initial)
    for point in range(0, -4294967296, -1):
        total += point
    return total

argument: i64 = _zag_str_to_i64(arg(1))
mode = arg(2)
if @strEq(mode, "ascend"):
    print(ascend(argument))
elif @strEq(mode, "descend"):
    print(descend(argument))
elif @strEq(mode, "upper"):
    print(upper(argument))
else:
    print(lower(argument))
SRC
cat >two-sided.syls <<'SRC'
def seed(value: i64) -> i64:
    print_i64(37)
    return value
total: i64 = seed(_zag_str_to_i64(arg(1)))
for point in range(-9, 12, 2):
    total += point
print(total)
SRC
cat >small.syls <<'SRC'
def seed(value: i64) -> i64:
    print_i64(37)
    return value
total: i64 = seed(_zag_str_to_i64(arg(1)))
for point in range(12, -12, -5):
    total += point
print(total)
SRC
cat >unproved.syls <<'SRC'
total: i64 = _zag_str_to_i64(arg(1))
for point in range(-4300000000, 4300000001):
    total += point
print(total)
SRC
cat >endpoints.syls <<'SRC'
argument: i64 = _zag_str_to_i64(arg(1))
upper: i64 = argument
for point in range(9223372036854775806, 9223372036854775807):
    upper += point
print(upper)
lower: i64 = 0 - argument
for point in range(-9223372036854775807, -9223372036854775808, -1):
    lower += point
print(lower)
SRC

for safety in default checked; do
    safety_flags=()
    if [[ $safety == checked ]]; then safety_flags+=(--safety=checked); fi
    build large.syls large on ${safety_flags[@]+"${safety_flags[@]}"}
    test "$(grep -Fxc "$witness" large.build)" = 4
    printf '%s\n' 37 -1223372034854775808 >expected
    compare large expected -1223372034854775808 ascend
    printf '%s\n' 37 1223372034854775807 >expected
    compare large expected 1223372034854775807 descend
    printf '%s\n' 37 9223372036854775807 >expected
    compare large expected 2147483647 upper
    printf '%s\n' 37 -9223372036854775808 >expected
    compare large expected -2147483648 lower

    build two-sided.syls ordinary off ${safety_flags[@]+"${safety_flags[@]}"}
    build two-sided.syls guarded on ${safety_flags[@]+"${safety_flags[@]}"}
    grep -Fxq "$witness" guarded.build
    for seed in -9223372036854775784 -9223372036854775783 17 9223372036854775796 9223372036854775797; do
        offline ./ordinary "$seed" >expected 2>diagnostics
        test ! -s diagnostics
        compare guarded expected "$seed"
        test "$(grep -Fxc 37 actual)" = 1
    done

    build small.syls small-off off ${safety_flags[@]+"${safety_flags[@]}"}
    build small.syls small-on on ${safety_flags[@]+"${safety_flags[@]}"}
    if grep -Fxq "$witness" small-on.build; then exit 1; fi
    cmp small-off small-on
    printf '%s\n' 37 17 >expected
    compare small-on expected 7

    build unproved.syls unproved on ${safety_flags[@]+"${safety_flags[@]}"}
    if grep -Fxq "$witness" unproved.build; then exit 1; fi

    build endpoints.syls endpoints on ${safety_flags[@]+"${safety_flags[@]}"}
    if grep -Fxq "$witness" endpoints.build; then exit 1; fi
    printf '%s\n' 9223372036854775807 -9223372036854775808 >expected
    compare endpoints expected 1
done

# One below the admissible seed for the ascending symmetric range. Both
# algebraic totals are equal to their seeds, so observe the ordered fallback
# with a CPU limit instead of trying to distinguish it by its final value.
status=0
{
    (
        ulimit -t 1
        exec /usr/bin/env -i PATH="$work/empty" HOME="$work/home" TMPDIR="$work" \
            ./large -1223372034854775809 ascend
    ) >actual 2>diagnostics || status=$?
} 2>limit.log
case "$status" in 137|152) ;; *) exit 1 ;; esac
printf '37\n' | cmp - actual

cat >library.syl <<'SRC'
@cabi_export pub fn seeded(initial: i64) i64 {
    let total: i64 = initial;
    for (-4000000000 .. 4000000001 .. 1) |point| { total = total + point; }
    return total;
}
SRC
offline "$compiler" library.syl "${flags[@]}" --emit-obj --archimedes-math=on \
    --archimedes-report -o seed.o >seed.log 2>&1 || { cat seed.log >&2; exit 1; }
grep -Fxq "$witness" seed.log
test -s seed.o
if [[ $host == macos-arm64 ]]; then
    offline "$compiler" library.syl "${flags[@]}" --emit-static --archimedes-math=on \
        --archimedes-report -o libseed.a >archive.log 2>&1 || { cat archive.log >&2; exit 1; }
    grep -Fxq "$witness" archive.log
    test "$(head -c 7 libseed.a)" = '!<arch>'
fi
printf 'Literal range sums with runtime seeds and ordered fallback passed on %s\n' "$host"
