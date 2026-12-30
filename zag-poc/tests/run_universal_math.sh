#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
platform=${SYLOR_TEST_TARGET:-$(zag_native_platform)}
case "$platform" in
    macos-arm64|linux-arm64|linux-x86_64) ;;
    *) echo 'Native Universal math target required' >&2; exit 2 ;;
esac
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
previous=${ZAG_MATH_BASELINE:-}
case "$previous" in ''|/*) ;; *) previous="$PWD/$previous" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-universal-math.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local result=$?
    if [ "$result" -eq 0 ]; then rm -rf "$work"
    else printf 'Universal math artifacts retained in %s\n' "$work" >&2
    fi
}
trap cleanup EXIT
mkdir "$work/empty" "$work/home"
cd "$work"
printf 'name = "portable-math"\nedition = "2027"\n' >sylor.mod
cp "$root"/tests/exact_runtime_series/{package.syls,command.syls} .
ulimit -c 0
ulimit -t 60
sample_args=()
for ((i=0; i<31; i++)); do sample_args+=(sample); done

invoke() {
    local binary=$1
    shift
    /usr/bin/env -i PATH="$work/empty" HOME="$work/home" TMPDIR="$work" "$binary" "$@"
}
tool() { invoke "$compiler" "$@"; }
expect() {
    local output=$1 label=$2
    shift 2
    zag_run_bounded 20 "$@" >"$label.out" 2>"$label.err" ||
        { cat "$label.out" "$label.err" >&2; return 1; }
    printf '%s\n' "$output" | cmp - "$label.out"
}
launch() {
    local label=$1 state=$2 value=$3 scenario=$4
    shift 4
    local args=(bulk)
    if [[ $scenario = sample ]]; then args=("${sample_args[@]}"); fi
    zag_run_bounded 20 /usr/bin/env -i PATH="$work/empty" HOME="$work/home" TMPDIR="$work" "$compiler" \
        run app.sylor --report "$@" -- "${args[@]}" >"$label.out" 2>"$label.err" ||
        { cat "$label.out" "$label.err" >&2; return 1; }
    printf '%s\n' "$value" | cmp - "$label.out"
    grep -Fxq "archimedes universal: run cache=$state" "$label.err" ||
        { cat "$label.err" >&2; return 1; }
}
reject_pack() {
    local source=$1 message=$2 result=0
    tool pack "$source" -o rejected.sylor >rejected.out 2>rejected.err || result=$?
    if [[ $result != 1 || -e rejected.sylor ]] || ! grep -Fq "$message" rejected.err; then
        cat rejected.out rejected.err >&2
        return 1
    fi
}

tool pack package.syls -o app.sylor
cat >spoof.syls <<'SYL'
script;
fn fake(x: f64) f64 @inferred_decimal { return x; }
print(fake(0.1));
SYL
reject_pack spoof.syls 'portable Script exact helpers require compiler-inferred signatures'
printf 'fn main() i32 @inferred_decimal { return 0; }\n' >spoof.syl
reject_pack spoof.syl 'unsupported Script, resource, foreign, or machine-dependent construct'
printf 'print("@inferred_decimal")\n' >text.syls
tool pack text.syls -o text.sylor

# Cross-preparation validates every target's policy and image writer.
# Executing the native fast image with a large count proves the guard ran.
for target in macos-arm64 linux-arm64 linux-x86_64; do
    tool prepare app.sylor --target "$target" -o "$target-default"
    tool prepare app.sylor --target "$target" --archimedes-math=off -o "$target-off"
    tool command.syls --target "$target" --archimedes-math=on --archimedes-report \
        -o report-app --no-analyze --no-zagd --no-foreground-cache >report.out 2>report.err
    grep -Fq 'Archimedes exact_decimal_series_guarded=' report.err
    if [[ $target != macos-arm64 ]] && grep -Fq 'Archimedes mode=' report.err; then
        cat report.err >&2
        exit 1
    fi
    tool command.syls --target "$target" -o same --no-analyze --no-zagd --no-foreground-cache
    mv same default-bytes
    tool command.syls --target "$target" --archimedes-math=off -o same \
        --no-analyze --no-zagd --no-foreground-cache
    cmp default-bytes same
    if [[ -n "$previous" ]]; then
        # Compare direct default output with a compiler that predates the
        # portable exact-helper profile. Use the same native output name.
        invoke "$previous" command.syls --target "$target" -o same --no-analyze --no-zagd --no-foreground-cache
        cmp default-bytes same
    fi
    tool prepare app.sylor --target "$target" --archimedes-math=on -o "$target-fast"
done
tool command.syls --target linux-x86_64 --hot --archimedes-math=on -o hot \
    --no-analyze --no-zagd --no-foreground-cache >hot.out 2>hot.err
grep -Fq ';math=on' .zag_hotlayout
if tool hot-patch command.syls --target linux-x86_64 --archimedes-math=off \
    --no-analyze --no-zagd --no-foreground-cache >patch.out 2>patch.err; then
    echo 'Hot patch accepted a different math policy' >&2
    exit 1
fi
grep -Fq 'rebuild required' patch.err
test ! -s .zag_hotpatch
tool hot-patch command.syls --target linux-x86_64 --archimedes-math=on \
    --no-analyze --no-zagd --no-foreground-cache >patch.out 2>patch.err
test -s .zag_hotpatch
expect 3.35 implicit "./$platform-default" "${sample_args[@]}"
expect 3.35 ordinary "./$platform-off" "${sample_args[@]}"
expect 100000000000.25 prepared "./$platform-fast" bulk
tool prepare app.sylor --archimedes-math=on --safety=checked -o checked
expect 100000000000.25 checked ./checked bulk
expect 1 wide-empty ./checked wide
status=0
./checked wide sample >wide.out 2>wide.err || status=$?
test "$status" = 1
test ! -s wide.out
grep -Fxq 'E2705: exact decimal exceeds 4096 digits or available storage' wide.err

launch default miss 3.35 sample
launch math miss 100000000000.25 bulk --archimedes-math=on
launch default-hit hit 3.35 sample --archimedes-math=off
launch math-hit hit 100000000000.25 bulk --archimedes-math=on
launch checked-math miss 100000000000.25 bulk --archimedes-math=on --safety=checked
launch checked-math-hit hit 100000000000.25 bulk --archimedes-math=on --safety=checked
if [[ $platform = linux-x86_64 ]]; then
    tool prepare app.sylor --image-layout=fixed --archimedes-math=on -o fixed
    test "$(od -An -tx1 -j16 -N2 fixed | xargs)" = '02 00'
    expect 100000000000.25 fixed ./fixed bulk
    launch fixed miss 3.35 sample --image-layout=fixed
    launch fixed-math miss 100000000000.25 bulk --image-layout=fixed --archimedes-math=on
    launch fixed-hit hit 3.35 sample --image-layout=fixed
    launch fixed-math-hit hit 100000000000.25 bulk --image-layout=fixed --archimedes-math=on
    launch auto-math-retained hit 100000000000.25 bulk --archimedes-math=on
fi
printf 'Portable exact math prepared and cached on %s\n' "$platform"
