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
work=$(mktemp -d "${TMPDIR:-/tmp}/script-range-sum.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    if [[ $? != 0 ]]; then printf 'Range sum logs retained in %s\n' "$work" >&2
    else rm -rf "$work"; fi
}
trap cleanup EXIT
ulimit -c 0
ulimit -t 40
mkdir "$work/empty path" "$work/new home" "$work/Standalone compiler"
cp "$compiler" "$work/Standalone compiler/archimedes"
cd "$work"
printf 'name = "range-sum"\nedition = "2027"\n' >sylor.mod
offline() {
    /usr/bin/env -i PATH="$work/empty path" HOME="$work/new home" TMPDIR="$work" "$@"
}
native() { offline "$compiler" "$@"; }
build() {
    native "$@" --no-zagd --no-foreground-cache >build.log 2>&1 ||
        { cat build.log >&2; return 1; }
}
cat >main.syls <<'SRC'
def tap(x: i64) -> i64:
    print_i64(x)
    return x
def span(a: i64, b: i64) -> i64:
    return sum(range(a, b))
def bump(x: i64) -> i64:
    return x + 100
print(sum(range(tap(3), tap(11), tap(2))))
print(span(3, 5))
if true:
    let range: fn(i64) i64 = bump
    let sum: fn(i64) i64 = bump
    print(sum(range(1)))
print(sum(range(5)))
print(sum(range(2, 6)))
print(sum(range(3, 2)))
print(sum(range(2, 3, -1)))
print(sum(range(9, -9, -2)))

low = -9223372036854775807 - 1
high = 9223372036854775807
print(sum(range(high, low, -1)))
print(sum(range(low, high, 2)))
print(sum(range(high, low, low)))
print(sum(range(low, low + 1, 7)))
print(sum(range(high, high - 1, -7)))
SRC
printf '%s\n' 3 11 2 24 7 201 10 14 0 0 9 0 -9223372036854775808 \
    9223372036854775806 -9223372036854775808 9223372036854775807 >expected

# Independent iteration oracle on small signed ranges, including empty,
# mixed-sign and nondivisible intervals in both directions.
for ((start=-7;start<=7;start+=2)); do
    for ((stop=-8;stop<=8;stop+=4)); do
        for step in -5 -2 1 4; do
            total=0
            for ((i=start; (step>0 && i<stop) || (step<0 && i>stop); i+=step)); do
                total=$((total+i))
            done
            printf 'print(sum(range(%s, %s, %s)))\n' "$start" "$stop" "$step" >>main.syls
            printf '%s\n' "$total" >>expected
        done
    done
done

for target in macos-arm64 linux-arm64 linux-x86_64; do
    for mode in default checked; do
        flags=(--target "$target")
        if [[ $mode == checked ]]; then flags+=(--safety=checked); fi
        if [[ $target == linux-x86_64 ]]; then flags+=(--static-pie); fi
        build main.syls "${flags[@]}" -o "$target-$mode"
        if [[ $target == "$host" ]]; then
            offline "./$target-$mode" >actual
            cmp expected actual
        fi
    done
done

cat >bindings.syl <<'SRC'
pub fn sum(x: i64) i64 { return x + 100; }
pub fn range(x: i64) i64 { return x + 10; }
SRC
printf '%s\n' 'import "bindings.syl"' 'print(sum(range(1)))' >imported.syls
build imported.syls --target "$host" -o imported
offline ./imported | cmp - <(printf '111\n')
printf '%s\n' 'import "bindings.syl" as named' 'print(named.sum(named.range(1)))' \
    'print(sum(range(4)))' >qualified.syls
build qualified.syls --target "$host" -o qualified
offline ./qualified | cmp - <(printf '111\n6\n')
cat >named.syls <<'SRC'
def sum(x: i64) -> i64:
    return x + 100
def range(x: i64) -> i64:
    return x + 10
print(sum(range(1)))
SRC
build named.syls --target "$host" -o named
offline ./named | cmp - <(printf '111\n')
cat >ordinary.syl <<'SRC'
fn sum(x: i64) i64 { return x + 100; }
fn range(x: i64) i64 { return x + 10; }
fn main() i32 { print_i64(sum(range(1))); return 0; }
SRC
build ordinary.syl --target "$host" -o ordinary
offline ./ordinary | cmp - <(printf '111\n')
mkdir legacy
cp ordinary.syl legacy/
printf 'name = "legacy"\nedition = "2026"\n' >legacy/sylor.mod
build legacy/ordinary.syl --target "$host" -o legacy-run
offline ./legacy-run | cmp - <(printf '111\n')

bad_run() {
    local fixture=$1 expression=$2 expected_error=$3 status=0
    printf '%s\n' "$expression" >"$fixture.syls"
    build "$fixture.syls" --target "$host" --safety=checked -o "$fixture"
    offline "./$fixture" >actual 2>stderr || status=$?
    [[ $status == 1 ]]
    grep -Fxq "$expected_error" stderr
    test ! -s actual
}
bad_run zero 's = 0
print(sum(range(5, 1, s)))' 'sum(range(...)): step cannot be zero'
bad_run positive 'print(sum(range(0, 9223372036854775807)))' 'sum(range(...)): mathematical total is outside signed i64'
bad_run negative 'print(sum(range(-9223372036854775807 - 1, 9223372036854775807)))' 'sum(range(...)): mathematical total is outside signed i64'
printf '%s\n' 'print(sum(range(0, 5, 1e0)))' >invalid.syls
status=0
native check invalid.syls --no-zagd --no-foreground-cache >stdout 2>stderr || status=$?
[[ $status == 1 ]]
grep -Fq 'signed i64-compatible sum(range(...)) argument' stderr

cp "$root/examples/script27/range_sum.syls" example.syls
printf 'Total of snapshot timestamps in minutes\n330\n' >example.expected
native fmt example.syls >formatted.syls
grep -Fq 'sum(range(' formatted.syls
build formatted.syls --target "$host" -o formatted
offline ./formatted | cmp example.expected -
cp example.syls expansion.syls
printf '%s\n' 'print(sum(range(9, -9, -2)))' >>expansion.syls
native expand expansion.syls --to explicit >expanded.syl
grep -Fq 'fn __zag_script_sum_range_i64' expanded.syl
build expanded.syl --target "$host" -o expanded
offline ./expanded | cmp - <(cat example.expected; printf '9\n')
native pack example.syls -o example.sylor
mkdir 'Package receiver'
mv example.sylor 'Package receiver/'
cd 'Package receiver'
for state in miss hit disabled; do
    options=(--report)
    if [[ $state == disabled ]]; then options+=(--no-cache); fi
    offline "$work/Standalone compiler/archimedes" run example.sylor "${options[@]}" >actual 2>stderr
    cmp "$work/example.expected" actual
    grep -Fxq "archimedes universal: run cache=$state" stderr
done
printf 'Exact compact range sums, shadowing, checked builds and portable launch passed on %s\n' "$host"
