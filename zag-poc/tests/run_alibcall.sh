#!/usr/bin/env bash
# Repeated, independently bound calls on macOS arm64.
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
[[ $(zag_native_platform) == macos-arm64 ]] || exit 2
compiler=${ZNC:-$(zag_native_compiler "$root")}
before=${BASE_ZNC:-}
case "$compiler" in /*) ;; *) compiler=$PWD/$compiler ;; esac
case "$before" in ''|/*) ;; *) before=$PWD/$before ;; esac
test -x "$compiler"
if [[ -n $before ]]; then test -x "$before"; fi
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-alibcall.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [[ $status != 0 || ${ZAG_TEST_KEEP_WORK:-0} == 1 ]]; then
        echo "Retained imported loop evidence in $work" >&2
    else rm -rf "$work"; fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
mkdir "$work"/{project,lib,bin,empty}
cp "$root"/tests/alibcall/*.syl "$work/project/"
cd "$work/project"
printf 'name = "libloop"\nversion = "1"\nedition = "2027"\n' >sylor.mod
ulimit -t 120
ulimit -c 0
sed 's/factor+17/factor+18/' provider.syl >updated.syl
sed 's/step/forwarded/g;s/seen/observed/g' client.syl >indirect.syl
sed 's/step/block/g;s/seen/observed/g' client.syl >nested.syl
flags=(--target macos-arm64 --no-zagd --no-foreground-cache --no-analyze --archimedes-report)
build() {
    local tool=$1 source=$2 output=$3
    shift 3
    if ! /usr/bin/env -i PATH="$work/empty" TMPDIR="$work" "$tool" "$source.syl" -o "$output" \
        "${flags[@]}" "$@" >"$output.log" 2>&1; then
        cat "$output.log" >&2
        exit 1
    fi
}
reports() {
    local image=$1 count=$2
    if [[ $(grep -c 'Archimedes calls=dyld-loop ' "$image.log" || true) != "$count" ]]; then
        cat "$image.log" >&2
        exit 1
    fi
}
install_provider() {
    cp "$work/$1.dylib" "$provider.next"
    mv -f "$provider.next" "$provider"
    cmp "$provider" "$work/$1.dylib"
}
provider=$work/lib/libstep.dylib
relay=$work/lib/librelay.dylib
batch=$work/lib/libbatch.dylib
arithmetic=$work/lib/libarithmetic.dylib
build "$compiler" shape "$work/inspect" --archimedes=off
for image in provider updated stateful; do
    build "$compiler" "$image" "$work/$image.dylib" --emit-dylib --install-name @rpath/libstep.dylib
done
install_provider provider
for image in relay batch; do
    output=$work/lib/lib$image.dylib
    build "$compiler" "$image" "$output" --emit-dylib --needed "$provider" \
        --install-name "@rpath/lib$image.dylib" --rpath @loader_path
    cp "$output" "$work/$image.frozen"
done
reports "$batch" 1
reports "$relay" 0
sed 's/fn block(/fn forwarded(/' batch.syl >expanded.syl
build "$compiler" expanded "$work/expanded.dylib" --emit-dylib --needed "$provider" \
    --install-name @rpath/librelay.dylib --rpath @loader_path
reports "$work/expanded.dylib" 1
build "$compiler" arithmetic "$arithmetic" --emit-dylib --install-name @rpath/libarithmetic.dylib

modes=(off balanced performance checked plain auto)
if [[ -n $before ]]; then modes+=(before); fi
for side in "${modes[@]}"; do
    tool=$compiler
    policy=(--archimedes=balanced)
    active=no
    case $side in
        off) policy=(--archimedes=off) ;;
        performance) policy=(--archimedes=performance); active=yes ;;
        balanced) active=yes ;;
        checked) policy+=(--safety=checked) ;;
        plain) policy+=(--archimedes-library-loops=plain) ;;
        auto) policy+=(--archimedes-library-loops=auto); active=yes ;;
        before) tool=$before ;;
    esac
    for form in direct relay batch; do
        case "$form" in
            direct) src=client; lib=$provider ;;
            relay) src=indirect; lib=$relay ;;
            batch) src=nested; lib=$batch ;;
        esac
        app=$work/bin/$side.$form
        build "$tool" "$src" "$app" --dynamic --needed "$lib" --rpath @loader_path/../lib "${policy[@]}"
        if [[ $active == yes ]]; then reports "$app" 1; else reports "$app" 0; fi
        "$work/inspect" "$app" "$active"
        cp "$app" "$work/$side.$form.frozen"
    done
    for src in widths refuse; do
        # The escaped-pointer refusal deliberately writes through an address
        # into its own frame. It only runs under ordinary raw access rules.
        if [[ $side == checked ]]; then continue; fi
        app=$work/bin/$side.$src
        build "$tool" "$src" "$app" --dynamic --needed "$arithmetic" --rpath @loader_path/../lib "${policy[@]}"
        if [[ $active == yes && $src == widths ]]; then reports "$app" 5; else reports "$app" 0; fi
        /usr/bin/env -i "$app"
    done
    echo "Passed $side caller instruction and policy checks"
done
for form in direct relay batch; do
    cmp "$work/bin/auto.$form" "$work/bin/balanced.$form"
    if [[ -n $before ]]; then cmp "$work/bin/plain.$form" "$work/bin/before.$form"; fi
done
for form in direct relay batch; do cmp "$work/bin/balanced.$form" "$work/bin/performance.$form"; done
build "$compiler" client "$work/bin/math" --dynamic --needed "$provider" --rpath @loader_path/../lib --archimedes-math=on
cmp "$work/bin/balanced.direct" "$work/bin/math"
for policy in --debug --hot --sanitize=memory; do
    status=0
    /usr/bin/env -i PATH="$work/empty" TMPDIR="$work" "$compiler" client.syl "${flags[@]}" "$policy" \
        --dynamic --needed "$provider" --rpath @loader_path/../lib -o "$work/rejected" >failure.log 2>&1 || status=$?
    test "$status" = 1
    test ! -e "$work/rejected"
    grep -Fq 'hot/debug/exit-sanitizer options and executable install names are not supported' failure.log
done
if [[ -n $before ]]; then cmp "$work/bin/before.refuse" "$work/bin/balanced.refuse"; fi

# Independent value and trace. The effectful implementation updates both
# observable fields on every call, including those inside a nested provider.
oracle() {
    local value=$1 factor=$2 first=$3 end=$4 change=$5 mult=$6
    local i=0 trace=0 delta=$change count=$(((end-first)*mult))
    while ((i<count)); do
        i=$((i+1))
        if [[ $change == state ]]; then
            trace=$(((trace*7+value+factor+i)&65535))
            delta=$i
        fi
        value=$(((value*factor+delta)&16777215))
    done
    if [[ $change == state ]]; then trace=$((i*65536+trace)); fi
    printf '%s\n%s\n' "$value" "$trace"
}
launches() {
    local change=$1 seed=$2 factor=$3 first=$4 end=$5 form side app mult
    for form in direct relay batch; do
        mult=1
        if [[ $form == batch ]]; then mult=3; fi
        if [[ $form == relay ]]; then mult=${6:-1}; fi
        oracle "$seed" "$factor" "$first" "$end" "$change" "$mult" >expected
        for side in "${modes[@]}"; do
            app=$work/bin/$side.$form
            /usr/bin/env -i "$app" "$seed" "$factor" "$first" "$end" >actual 2>err
            test ! -s err
            cmp expected actual
        done
    done
}
for version in provider updated stateful provider; do
    install_provider "$version"
    case $version in
        provider) change=17 ;;
        updated) change=18 ;;
        stateful) change=state ;;
    esac
    launches "$change" -2147483648 -71 0 0
    launches "$change" 66 12 9 -3
    launches "$change" -123 -33 -5 -4
    launches "$change" 2147483647 -271 -9 211
    launches "$change" -11 65537 2147483643 2147483647
    launches "$change" 73 -19 -2147483648 -2147483640
    echo "Passed $version direct, relay and nested register preservation"
done
install_provider stateful
launches state -77 109 -3 10
cp "$work/expanded.dylib" "$relay.next"
mv -f "$relay.next" "$relay"
launches state -77 109 -3 10 3
cp "$work/relay.frozen" "$relay.next"
mv -f "$relay.next" "$relay"
launches state -77 109 -3 10
cmp "$provider" "$work/stateful.dylib"
echo 'Passed independent relay replacement and rollback over a fixed stateful provider'
mv "$provider" "$work/shelved.dylib"
# A missing dependency must still fail through dyld, even on an empty loop.
launch_empty() (exec /usr/bin/env -i "$1" 0 0 0 0 >missing.out 2>missing.err)
for form in direct relay batch; do
    if launch_empty "$work/bin/balanced.$form" 2>shell.err; then exit 1; fi
    test ! -s missing.out
    grep -Fq 'Library not loaded: @rpath/libstep.dylib' missing.err
done
install_provider provider
launches 17 44 17 0 11
for side in "${modes[@]}"; do
    for form in direct relay batch; do cmp "$work/bin/$side.$form" "$work/$side.$form.frozen"; done
done
cmp "$relay" "$work/relay.frozen"
cmp "$batch" "$work/batch.frozen"
echo 'Passed missing import, rollback and immutable dependent images'

# This independent shell oracle is only for checking large measured answers.
# Compose the pure library's affine map on the low 24 bits. The measured
# executable still performs all N real calls through the original binding.
answer() {
    local x=$1 a=$2 n=$3 b=$4
    while ((n>0)); do
        if ((n&1)); then x=$(((x*a+b)&16777215)); fi
        b=$(((a+1)*b&16777215))
        a=$((a*a&16777215))
        n=$((n>>1))
    done
    printf '%s\n0\n' "$x"
}
sample() (
    local side=$1 form=$2 version=$3 pair=$4 seed=$5 factor=$6
    local log="$work/sample.$version.$form.$pair.$side"
    TIMEFORMAT='%3R'
    { time /usr/bin/env -i PATH="$work/empty" LC_ALL=C /usr/bin/time -lp -o "$log.cpu" \
        "$work/bin/$side.$form" "$seed" "$factor" 0 25000000 >"$log.out" 2>"$log.err"; } 2>"$log.wall"
    test ! -s "$log.err"
    cmp expected "$log.out"
    if ((pair>0)); then
        awk -v side="$side" -v version="$version" -v form="$form" -v pair="$pair" -v wall="$(cat "$log.wall")" '
            $2=="instructions" && $3=="retired" { inst=$1 }
            $2=="maximum" && $3=="resident" { rss=$1 }
            END {
                if(wall<=0 || inst<=0 || rss<=0) exit 1
                print version,form,pair,side,wall,inst,rss
            }' "$log.cpu" >>"$work/samples"
    fi
)
if [[ ${ALIB_TIMING:-0} == 1 ]]; then
    if [[ -z $before ]]; then echo 'Set BASE_ZNC for timing' >&2; exit 2; fi
    echo 'version path pair compiler seconds retired max_resident_bytes' >"$work/samples"
    for version in provider updated; do
        install_provider "$version"
        change=17
        if [[ $version == updated ]]; then change=18; fi
        for ((pair=0;pair<=7;pair++)); do
            seed=$((45637*pair-149991))
            factor=$((33+4*pair))
            answer "$seed" "$factor" 25000000 "$change" >expected
            for form in direct relay; do
                order=(before balanced)
                if ((pair%2==0)); then order=(balanced before); fi
                for side in "${order[@]}"; do sample "$side" "$form" "$version" "$pair" "$seed" "$factor"; done
            done
        done
    done
    install_provider provider
    cat "$work/samples"
    for version in provider updated; do
        for form in direct relay; do
            for side in before balanced; do
                printf 'median %s %s %s' "$version" "$form" "$side"
                for field in 5 6 7; do
                    median=$(awk -v v="$version" -v f="$form" -v s="$side" -v k="$field" \
                        '$1==v && $2==f && $4==s {print $k}' "$work/samples" | sort -n | sed -n '4p')
                    printf ' %s' "$median"
                done
                printf '\n'
                cmp "$work/bin/$side.$form" "$work/$side.$form.frozen"
            done
        done
    done
    cmp "$relay" "$work/relay.frozen"
fi
