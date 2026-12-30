#!/usr/bin/env bash
# The programs under test and both instruction encoders use only Sylor.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
host=$(zag_native_platform)
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-unsigned-word.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local rc=$?
    if [[ $rc = 0 && ${ZAG_TEST_KEEP_WORK:-0} = 0 ]]; then rm -rf "$work"
    else printf 'Word results kept in %s\n' "$work" >&2; fi
}
trap cleanup EXIT
ulimit -c 0
ulimit -t 120
mkdir "$work/home" "$work/empty"
offline() {
    /usr/bin/env -i PATH="$work/empty" HOME="$work/home" TMPDIR="$work" "$@"
}
build() {
    local name=$1 source=$2
    shift 2
    offline "$compiler" "$source" --target "$host" --no-analyze --no-zagd --no-foreground-cache \
        -o "$work/$name" "$@" >"$work/$name.log" 2>&1 || { cat "$work/$name.log" >&2; return 1; }
}
cd "$root"
# The encoder tests import the compiler itself (legacy manifest).
extra=()
if [[ $host = linux-x86_64 ]]; then extra+=(--static-pie); fi
build x86 selfhost/native/x86_unsigned_word_test.syl ${extra[@]+"${extra[@]}"}
build arm tests/unsigned_word/arm_encoder.syl ${extra[@]+"${extra[@]}"}
offline "$work/x86"
offline "$work/arm"
if [[ $host = linux-arm64 ]]; then build arm-caller tests/unsigned_word/arm_caller.syl; fi
if [[ $host = macos-arm64 ]]; then build word-shape tests/unsigned_word/word_shape.syl; fi

cp tests/unsigned_word/{pairs,words,constant,zero,library,client}.syl "$work/"
if [[ $host = macos-arm64 ]]; then cp tests/unsigned_word/shape_fixture.syl "$work/"; fi
cd "$work"
printf 'name = "words"\nedition = "2027"\n' >sylor.mod
printf '4457 word pairs passed\n' >pairs.expected
printf 'unsigned words ok\n' >words.expected
printf 'constant unsigned words ok\n' >constant.expected
printf 'panic: division by zero\n' >zero.expected
modes=(default checked)
if [[ $host = macos-arm64 ]]; then modes+=(off balanced performance sanitized); fi
for mode in "${modes[@]}"; do
    opts=()
    case "$mode" in
        default) ;;
        checked) opts+=(--safety=checked) ;;
        sanitized) opts+=(--sanitize=memory) ;;
        *) opts+=("--archimedes=$mode") ;;
    esac
    for src in words pairs constant zero; do
        build "$mode.$src" "$src.syl" ${opts[@]+"${opts[@]}"}
        if [[ $src != zero ]]; then
            offline "$work/$mode.$src" >"$mode.$src.out" 2>"$mode.$src.err" ||
                { rc=$?; cat "$mode.$src.out" "$mode.$src.err" >&2; echo "$mode $src failed ($rc)" >&2; exit 1; }
            cmp "$src.expected" "$mode.$src.out"
            test ! -s "$mode.$src.err"
        else
            for op in quotient remainder literal-quotient literal-remainder; do
                rc=0
                offline "$work/$mode.zero" "$op" >"$op.out" 2>"$op.err" || rc=$?
                [[ $rc = 134 && ! -s "$op.out" ]]
                cmp zero.expected "$op.err"
            done
        fi
    done
    echo "$host $mode passed 4457 unsigned pairs, unsigned constants, evaluation order, signed controls and zero traps"
done

if [[ $host = macos-arm64 ]]; then
    for mode in off balanced performance checked sanitized debug hot; do
        opts=()
        case "$mode" in
            off|balanced|performance) opts+=("--archimedes=$mode") ;;
            checked) opts+=(--safety=checked) ;;
            sanitized) opts+=(--sanitize=memory) ;;
            *) opts+=("--$mode") ;;
        esac
        build "shape.$mode" shape_fixture.syl "${opts[@]}"
        offline "$work/shape.$mode"
        offline "$work/word-shape" "$work/shape.$mode" >shape.actual
        if [[ $mode == balanced || $mode == performance ]]; then
            printf '1\n4\n' | cmp - shape.actual
        else
            test "$(head -1 shape.actual)" -ge 6
        fi
    done
    printf 'Darwin native shape confirmed four extracts and one shared quotient\n'
fi

check_library() {
    local binary=$1
    offline "$work/$binary" >"$binary.out" 2>"$binary.err"
    cmp words.expected "$binary.out"
    test ! -s "$binary.err"
    for op in quotient remainder signed; do
        rc=0
        offline "$work/$binary" "$op" >"$op.out" 2>"$op.err" || rc=$?
        [[ $rc = 134 && ! -s "$op.out" ]]
        cmp zero.expected "$op.err"
    done
}
for variant in ordinary checked; do
    flags=()
    if [[ $variant = checked ]]; then flags+=(--safety=checked); fi
    build "$variant.o" library.syl --emit-obj ${flags[@]+"${flags[@]}"}
    test -s "$variant.o"
    if [[ $host = linux-arm64 ]]; then
        for op in quotient remainder higher signed_remainder; do
            offline "$work/arm-caller" "$variant.o" "$op" normal "$work/library-call"
            offline "$work/library-call"
            [[ $op != higher ]] || continue
            offline "$work/arm-caller" "$variant.o" "$op" zero "$work/library-zero"
            rc=0
            offline "$work/library-zero" >"$op.out" 2>"$op.err" || rc=$?
            [[ $rc = 134 && ! -s "$op.out" ]]
            cmp zero.expected "$op.err"
        done
        echo "$host $variant passed four ELF exports and three object zero traps"
    fi
    if [[ $host = macos-arm64 ]]; then
        build "$variant.a" library.syl --emit-static ${flags[@]+"${flags[@]}"}
        for ext in o a; do
            build "client.$ext" client.syl --dynamic "$work/$variant.$ext" ${flags[@]+"${flags[@]}"}
            check_library "client.$ext"
        done
        build "$variant.dylib" library.syl --emit-dylib --install-name "$work/$variant.dylib" ${flags[@]+"${flags[@]}"}
        build client.dylib-exe client.syl --dynamic --needed "$work/$variant.dylib" ${flags[@]+"${flags[@]}"}
        check_library client.dylib-exe
        echo "$host $variant passed linked object, archive and dynamic word calls and zero traps"
    fi
done
