#!/usr/bin/env bash
# Verify the portable meter's exact results and its separate math launch profile.
set -euo pipefail
export LC_ALL=C
if [[ $# != 4 ]]; then
    echo 'Usage: meter-smoke.sh ARCHIMEDES METER.sylor SAMPLE.expected BULK.expected' >&2
    exit 2
fi
compiler=$1
package=$2
sample=$3
bulk=$4
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
case "$package" in /*) ;; *) package="$PWD/$package" ;; esac
case "$sample" in /*) ;; *) sample="$PWD/$sample" ;; esac
case "$bulk" in /*) ;; *) bulk="$PWD/$bulk" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-meter.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local status=$?
    if [ "$status" -eq 0 ]; then rm -rf "$work"
    else printf 'Meter verification files retained in %s\n' "$work" >&2
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
ulimit -c 0
mkdir "$work/empty" "$work/home"
cd "$work"

offline() {
    (
        ulimit -t 30
        /usr/bin/env -i PATH="$work/empty" HOME="$work/home" TMPDIR="$work" "$@"
    )
}
native() { offline "$compiler" "$@"; }

native prepare "$package" -o ordered >ordered.log 2>&1
native prepare "$package" --archimedes-math=on --safety=checked -o guarded >guarded.log 2>&1
native prepare "$package" --inferred-decimal=binary -o binary >binary.log 2>&1
offline ./ordered 1250 >ordered.out 2>ordered.err
offline ./guarded 1250 >guarded.out 2>guarded.err
cmp "$sample" ordered.out
cmp ordered.out guarded.out
test ! -s ordered.err
test ! -s guarded.err
for executable in ordered guarded binary; do
    offline "./$executable" --bulk 1000000000001 >bulk.out 2>bulk.err
    cmp "$bulk" bulk.out
    test ! -s bulk.err
done
printf 'Estimated charge (USD)\n320.15\n' >ordinary-limit.expected
offline ./ordered 1000000 | cmp ordinary-limit.expected -
offline ./guarded 1000000 | cmp ordinary-limit.expected -
bulk_value() {
    offline ./ordered --bulk "$1" >mixed.out
    printf 'Estimated charge (USD)\n%s\n' "$2" | cmp - mixed.out
}
bulk_value 1000001 320.15032
bulk_value 1000000000099 320000000.18168
bulk_value 10000000000000 3200000000.15

offline ./ordered --help >help.out
grep -Fxq 'Usage: archimedes run meter.sylor -- TICKS' help.out
grep -Fxq 'Usage: archimedes run meter.sylor -- --bulk TICKS' help.out
offline ./ordered | cmp help.out -
reject() {
    local message=$1 status=0
    shift
    offline ./ordered "$@" >invalid.out 2>invalid.err || status=$?
    test "$status" -eq 2
    grep -Fxq "$message" invalid.out
    test ! -s invalid.err
}
reject 'Ticks must be a nonnegative whole number.' -1
reject 'Ticks must be a nonnegative whole number.' 12.5
reject 'Standard use allows up to 1,000,000 ticks. See --help for bulk use.' 1000001
reject 'Bulk use allows up to 10,000,000,000,000 ticks.' --bulk 10000000000001
reject 'Enter one tick count. Use --help for usage.' 1250 extra
reject 'Enter one tick count. Use --help for usage.' --bulk

launch() {
    local name=$1 state=$2 expected=$3
    shift 3
    native run "$package" --report "$@" >"$name.out" 2>"$name.log"
    cmp "$expected" "$name.out"
    grep -Fxq "archimedes universal: run cache=$state" "$name.log"
}
launch normal miss "$sample" -- 1250
launch warm-default hit "$bulk" -- --bulk 1000000000001
launch math miss ordinary-limit.expected --archimedes-math=on -- 1000000
launch warm-math hit "$sample" --archimedes-math=on -- 1250
launch fresh-bulk disabled "$bulk" --no-cache -- --bulk 1000000000001
launch binary-bulk disabled "$bulk" --inferred-decimal=binary --no-cache -- --bulk 1000000000001
echo 'Verified the meter estimate, argument errors, bounded math example and exact bulk runs'
