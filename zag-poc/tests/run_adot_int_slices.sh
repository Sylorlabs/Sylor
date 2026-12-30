#!/usr/bin/env bash
# Apple Silicon integer slice dot products and portable fixture timing.
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
if [ "$(zag_native_platform)" != macos-arm64 ]; then
    printf '%s\n' 'Integer slice ADOT tests require macOS arm64'
    exit 77
fi
compiler=${ZNC:-$(zag_native_compiler "$root")}
previous=${BASE_ZNC:-}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
if [ -n "$previous" ]; then
    case "$previous" in /*) ;; *) previous="$PWD/$previous" ;; esac
    test -x "$previous"
fi
test -x "$compiler"
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-int-dot.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Integer slice dot results retained in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
ulimit -c 0
ulimit -t 120
mkdir -p "$work/project" "$work/legacy" "$work/empty-path"
cp "$root/tests/adot/"{native,int_slice_control,int_slice_kernels,int_slice_shape,int_slice_trap}.syl "$work/project/"
cp "$root/examples/integer_slice_correlation.syl" "$work/project/correlation_wide.syl"
printf 'name = "int-dot"\nversion = "0"\nedition = "2027"\n' >"$work/project/sylor.mod"
printf 'name = "int-dot-legacy"\nversion = "0"\nedition = "2026"\n' >"$work/legacy/sylor.mod"
cd "$work/project"
sed -e 's/) i64 {/) i32 {/' -e 's/let score: i64/let score: i32/' \
    -e 's/(samples\[i\] as i64) \* (coefficients\[i\] as i64)/samples[i] * coefficients[i]/' \
    correlation_wide.syl >correlation_low.syl
awk '
    /^    if \(_zag_argc\(\) == 3\)/ { sub("== 3",">= 3") }
    /^    let checksum:/ {
        print "    if (count > 0 && _zag_argc() == 4) {"
        print "        let phase: []u8 = _zag_arg(3);"
        print "        let at: i64 = count - 1;"
        print "        if (@strEq(phase,\"early\")) { at = 0; }"
        print "        if (@strEq(phase,\"middle\")) { at = count / 2; }"
        print "        if (@strEq(phase,\"late\") && count > 1) { at = count - 2; }"
        print "        if (@strEq(phase,\"sparse\")) {"
        print "            let bad: i64 = 1023;"
        print "            while (bad < count) { samples[bad] = 2147483647; bad=bad+1024; }"
        print "            if (count % 1024 != 0 && count > 1) { samples[count-2] = 2147483647; }"
        print "        } else if (@strEq(phase,\"dense\")) {"
        print "            let bad: i64 = 0;"
        print "            while (bad < count) { samples[bad] = 134217728; bad=bad+1; }"
        print "        } else { samples[at] = 2147483647; }"
        print "    }"
    }
    { print }
' correlation_wide.syl >correlation_outlier.syl
sed -E 's/@borrows(_mut)?[[:space:]]+//g' correlation_wide.syl >"$work/legacy/correlation_wide.syl"
flags=(--target macos-arm64 --no-zagd --no-foreground-cache --archimedes-report)
build() {
    local tool=$1 source=$2 image=$3
    shift 3
    if ! /usr/bin/env -i PATH="$work/empty-path" LC_ALL=C "$tool" "$source" "${flags[@]}" "$@" \
        -o "$image" >"$image.log" 2>&1; then
        cat "$image.log" >&2
        return 1
    fi
}
run() {
    local image=$1
    shift
    /usr/bin/env -i PATH="$work/empty-path" LC_ALL=C "$image" "$@" >"$image.stdout" 2>"$image.stderr"
    test ! -s "$image.stderr"
}
has_dot() {
    grep -Eq 'reduction=(dot-i32|smlal-i32-i64|guarded-smlal-i32-i64)' "$1.log"
}
no_dot() {
    if has_dot "$1"; then printf 'Unexpected integer dot in %s\n' "$1" >&2; return 1; fi
}
oracle() {
    local family=$1 count=$2 passes=$3 phase=${4:-late} i a b term block=0 tail=0 sum at b_block=0 b_tail=0
    for ((i=0;i<64;i++)); do
        a=$((((i+13)&63)-32))
        b=$((((5*i+17)&63)-32))
        term=$((a*b))
        block=$((block+term))
        b_block=$((b_block+b))
        if ((i<count%64)); then tail=$((tail+term)); b_tail=$((b_tail+b)); fi
    done
    sum=$(((count/64*block+tail)*8191*2731))
    if [ "$family" = outlier ] && ((count>0)); then
        case "$phase" in
            dense) sum=$(((count/64*b_block+b_tail)*2731*134217728)) ;;
            sparse)
                for ((at=1023;at<count;at+=1024)); do
                    a=$((((at+13)&63)-32))
                    b=$((((5*at+17)&63)-32))
                    sum=$((sum + (2147483647-a*8191)*b*2731))
                done
                if ((count%1024!=0 && count>1 && (count-1)%1024!=0)); then
                    at=$((count-2))
                    a=$((((at+13)&63)-32))
                    b=$((((5*at+17)&63)-32))
                    sum=$((sum + (2147483647-a*8191)*b*2731))
                fi
                ;;
            *)
                at=$((count-1))
                if [ "$phase" = early ]; then at=0; fi
                if [ "$phase" = middle ]; then at=$((count/2)); fi
                if [ "$phase" = late ] && ((count>1)); then at=$((count-2)); fi
                a=$((((at+13)&63)-32))
                b=$((((5*at+17)&63)-32))
                sum=$((sum + (2147483647-a*8191)*b*2731))
                ;;
        esac
    fi
    if [ "$family" = low ]; then sum=$((((sum+2147483648)&4294967295)-2147483648)); fi
    printf '%s\n' "$((sum*passes))"
}

build "$compiler" native.syl "$work/native" --archimedes=off
for mode in balanced performance off checked sanitizer debug hot; do
    options=(--archimedes=balanced)
    active=no
    case "$mode" in
        balanced) active=intslices ;;
        performance) options=(--archimedes=performance); active=intslices ;;
        off) options=(--archimedes=off) ;;
        checked) options+=(--safety=checked) ;;
        sanitizer) options+=(--sanitize=memory) ;;
        debug|hot) options+=("--$mode") ;;
    esac
    shape="$work/$mode.shape"
    build "$compiler" int_slice_shape.syl "$shape" "${options[@]}"
    run "$shape"
    "$work/native" "$shape" "$active"
    if [ "$active" = no ]; then no_dot "$shape"; fi

    control="$work/$mode.control"
    build "$compiler" int_slice_control.syl "$control" "${options[@]}"
    run "$control"
    printf '17179738134\n' | cmp - "$control.stdout"
    if [ "$active" = intslices ]; then
        [ "$(grep -Fc 'reduction=guarded-smlal-i32-i64' "$control.log")" -eq 4 ]
        if grep -Fq 'reduction=dot-i32' "$control.log"; then exit 1; fi
    else
        no_dot "$control"
    fi
done
cmp "$work/balanced.shape" "$work/performance.shape"

for mode in balanced off; do
    trap_image="$work/$mode.trap"
    build "$compiler" int_slice_trap.syl "$trap_image" "--archimedes=$mode"
    for width in low wide len; do
        for cell in left right negative; do
            case "$cell" in
                left) args=(6 8 0) ;;
                right) args=(8 6 0) ;;
                negative) args=(8 8 -1) ;;
            esac
            # A length-bound sum stops at the end of its left descriptor.
            if [ "$width.$cell" = len.left ]; then continue; fi
            status=0
            "$trap_image" "${args[@]}" "$width" >"$trap_image.out" 2>"$trap_image.err" || status=$?
            [ "$status" -eq 1 ]
            test ! -s "$trap_image.out"
            printf 'panic: slice index out of bounds\n' | cmp - "$trap_image.err"
        done
    done
    status=0
    # A forged test descriptor lets the observable first physical fault
    # distinguish executing the original loop from an eager bounds panic.
    { "$trap_image" 8 6 0 left-fault >"$trap_image.out" 2>"$trap_image.err"; } 2>/dev/null || status=$?
    [ "$status" -eq 138 ] || [ "$status" -eq 139 ]
    test ! -s "$trap_image.out"
    test ! -s "$trap_image.err"
done

(cd "$work/legacy" && build "$compiler" correlation_wide.syl "$work/legacy.correlation" --archimedes=balanced)
no_dot "$work/legacy.correlation"
run "$work/legacy.correlation"
oracle wide 9 1 | cmp - "$work/legacy.correlation.stdout"

for family in wide low outlier; do
    build "$compiler" "correlation_$family.syl" "$work/balanced.$family" --archimedes=balanced
    if [ "$family" != low ]; then has_dot "$work/balanced.$family"
    else no_dot "$work/balanced.$family"; fi
    for count in 0 1 2 3 4 5 7 8 9 65 1023 1024 1025 2048 2051 16381; do
        if [ "$family" = outlier ]; then
            for phase in early middle late tail sparse dense; do
                run "$work/balanced.$family" "$count" 7 "$phase"
                oracle "$family" "$count" 7 "$phase" | cmp - "$work/balanced.$family.stdout"
            done
        else
            run "$work/balanced.$family" "$count" 7
            oracle "$family" "$count" 7 | cmp - "$work/balanced.$family.stdout"
        fi
    done
    if [ -n "$previous" ]; then
        build "$previous" "correlation_$family.syl" "$work/previous.$family" --archimedes=balanced
        no_dot "$work/previous.$family"
    fi
done
printf '%s\n' 'Integer slice ADOT passed native bodies, wrap, widening, entry, guard pages and trap order'

if [ "${ADOT_TIMING:-0}" = 1 ]; then
    test -n "$previous" || { echo 'Set BASE_ZNC to a compiler without integer slice ADOT' >&2; exit 2; }
    printf 'family\tinput\tpair\tcompiler\twall_s\tinstructions\trss_bytes\n' >"$work/timing.tsv"
    sample() (
        local family=$1 size=$2 pair=$3 side=$4 count=3 passes=131072
        if [ "$size" = large ]; then count=16381; passes=2048; fi
        if [ "$size" = stream ]; then count=1048576; passes=1; fi
        local -a args=()
        if [ "$family" = outlier ]; then count=16381; passes=2048; args=("$size"); fi
        local stem="$work/$family.$size.$pair.$side"
        TIMEFORMAT='%3R'
        { time /usr/bin/env -i PATH="$work/empty-path" LC_ALL=C /usr/bin/time -lp -o "$stem.counts" \
            "$work/$side.$family" "$count" "$passes" ${args[@]+"${args[@]}"} >"$stem.stdout" 2>"$stem.stderr"; } 2>"$stem.wall"
        test ! -s "$stem.stderr"
        oracle "$family" "$count" "$passes" "$size" | cmp - "$stem.stdout"
        if [ "$pair" -gt 0 ]; then
            awk -v f="$family" -v n="$size" -v p="$pair" -v s="$side" -v wall="$(cat "$stem.wall")" '
                $2 == "instructions" && $3 == "retired" { retired=$1 }
                $2 == "maximum" && $3 == "resident" { rss=$1 }
                END {
                    if (wall <= 0 || retired <= 0 || rss <= 0) exit 1
                    printf "%s\t%s\t%s\t%s\t%s\t%s\t%s\n",f,n,p,s,wall,retired,rss
                }
            ' "$stem.counts" >>"$work/timing.tsv"
        fi
    )
    for ((pair=0;pair<=7;pair++)); do
        order=(previous balanced)
        if ((pair%2==0)); then order=(balanced previous); fi
        for size in tiny large stream; do
            for side in "${order[@]}"; do sample wide "$size" "$pair" "$side"; done
        done
        for phase in early middle late sparse dense; do
            for side in "${order[@]}"; do sample outlier "$phase" "$pair" "$side"; done
        done
    done
    cat "$work/timing.tsv"
fi
