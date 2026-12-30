#!/usr/bin/env bash
# Optional whole-process timing. The first argument is a new results directory.
# BASE_ZNC can point to a trusted older Sylor compiler for a separate output check.
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
if [ "$(zag_native_platform)" != macos-arm64 ]; then
    echo 'Widening dyadic dot timing requires macOS arm64' >&2
    exit 77
fi
if [ "$#" -ne 1 ]; then
    echo "Usage: ZNC=/path/to/archimedes [BASE_ZNC=/path/to/previous] $0 NEW_RESULTS_DIR" >&2
    exit 2
fi
compiler=${ZNC:-$(zag_native_compiler "$root")}
previous=${BASE_ZNC:-}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
test -x "$compiler"
if [ -n "$previous" ]; then
    case "$previous" in /*) ;; *) previous="$PWD/$previous" ;; esac
    test -x "$previous"
fi
mkdir -- "$1"
out=$(cd "$1" && pwd -P)
mkdir "$out/project" "$out/empty-path" "$out/captures"
cp "$root/tests/adot/dyadic_wide_bench.syl" "$out/project/main.syl"
printf 'name = "widening-dot-bench"\nversion = "0"\nedition = "2027"\n' >"$out/project/sylor.mod"
printf 'compiler=%s\nprevious=%s\n' "$compiler" "$previous" >"$out/compilers.txt"
cd "$out/project"
ulimit -c 0
ulimit -t 120

isolated() { /usr/bin/env -i PATH="$out/empty-path" LC_ALL=C "$@"; }
build() {
    local tool=$1 side=$2 mode=$3
    if ! isolated "$tool" main.syl --target macos-arm64 --archimedes=balanced \
        "--archimedes-math=$mode" --no-zagd --no-foreground-cache \
        -o "$out/$side" >"$out/$side.build.log" 2>&1; then
        cat "$out/$side.build.log" >&2
        return 1
    fi
}
build "$compiler" math-off off
build "$compiler" math-on on
if [ -n "$previous" ]; then build "$previous" previous off; fi

# Exact checksum numerator in units of 2^-18. Periodic terms need one
# 64-sample block and a tail. Each exceptional input replaces one term.
oracle() {
    local count=$1 passes=$2 kind=$3 seed=$4
    local i a b term block=0 tail=0 delta=0 replacement=131072
    for ((i=0; i<64; i++)); do
        a=$(((i+13)%64-32))
        b=$(((5*i+17)%64-32))
        case "$kind" in
            0) term=$((a*b*262144)) ;;
            2) term=$(((2*a+1)*(2*b-1))) ;;
            *) term=$((4*a*b)) ;;
        esac
        block=$((block+term))
        if ((i<count%64)); then tail=$((tail+term)); fi
    done
    if ((kind>=3 && count>0 && (kind<=5 || count>=4))); then
        case "$kind" in
            3) i=0 ;;
            4) i=$((count/2)) ;;
            5) i=$((count-1)) ;;
            6) i=$((count-4)) ;;
            7) i=$((count-4)); replacement=1 ;;
        esac
        a=$(((i+13)%64-32))
        b=$(((5*i+17)%64-32))
        delta=$(((replacement-2*a)*2*b))
    fi
    local magnitude=$(((count/64*block+tail+delta+seed)*passes))
    local negative=0 leading=0 scan mantissa high low
    if ((magnitude<0)); then
        negative=2147483648
        magnitude=$((-magnitude))
    fi
    if ((magnitude==0)); then printf '0\n0\n'; return; fi
    # All matrix checksums are exact binary64. Convert the independent
    # integer representation directly to IEEE bits, without host FP math.
    if ((magnitude>=9007199254740992)); then
        echo 'Oracle checksum exceeded its exact numerator range' >&2
        return 1
    fi
    scan=$magnitude
    while ((scan>1)); do
        leading=$((leading+1))
        scan=$((scan>>1))
    done
    mantissa=$(((magnitude<<(52-leading)) & 4503599627370495))
    high=$((negative | ((1023+leading-18)<<20) | (mantissa>>32)))
    low=$((mantissa & 4294967295))
    printf '%s\n%s\n' "$high" "$low"
}

cat >"$out/matrix.tsv" <<'MATRIX'
case	count	passes	kind	seed_in_2^-18_units
startup	0	0	1	0
tiny-integer	3	131072	0	0
tiny-dyadic	3	131072	1	0
block-integer	16381	2048	0	0
block-dyadic	16381	2048	1	0
block-halfsteps	16381	2048	2	0
block-first	16381	2048	3	0
block-middle	16381	2048	4	0
block-tail	16381	2048	5	0
block-late	16381	2048	6	0
block-late-halfstep	16381	2048	7	0
block-seeded	16381	2048	1	327680
block-off-lattice-seed	16381	2048	1	1
stream-integer	1048576	1	0	0
stream-dyadic	1048576	1	1	0
stream-halfsteps	1048576	1	2	0
stream-first	1048576	1	3	0
stream-middle	1048576	1	4	0
stream-tail	1048576	1	5	0
stream-late	1048576	1	6	0
stream-late-halfstep	1048576	1	7	0
stream-seeded	1048576	1	1	327680
stream-off-lattice-seed	1048576	1	1	1
MATRIX

check_output() {
    local stem=$1 expected=$2
    if [ -s "$stem.stderr" ] || ! cmp -s "$expected" "$stem.stdout"; then
        printf 'Output check failed for %s\n' "$stem" >&2
        cat "$stem.stderr" >&2
        diff -u "$expected" "$stem.stdout" >&2 || :
        return 1
    fi
}

printf 'case\tpair\tside\twall_s\tshell_wall_s\trss_bytes\tinstructions\n' >"$out/timing.tsv"
for ((pair=0;pair<=7;pair++)); do
    order=(math-off math-on)
    if ((pair%2==0)); then order=(math-on math-off); fi
    if ((pair==0)) && [ -n "$previous" ]; then order+=(previous); fi
    {
        read -r header
        while IFS=$'\t' read -r name n passes kind seed; do
            expected="$out/captures/$name.expected"
            if ((pair==0)); then oracle "$n" "$passes" "$kind" "$seed" >"$expected"; fi
            for side in "${order[@]}"; do
                stem="$out/captures/$name.$pair.$side"
                if ((pair==0)); then
                    isolated "$out/$side" "$n" "$passes" "$kind" "$seed" >"$stem.stdout" 2>"$stem.stderr"
                else
                    # Both outer and profiler-reported wall times are retained.
                    # Short cases often round to zero in the profiler.
                    TIMEFORMAT='%3R'
                    { time isolated /usr/bin/time -lp -o "$stem.time" \
                        "$out/$side" "$n" "$passes" "$kind" "$seed" \
                        >"$stem.stdout" 2>"$stem.stderr"; } 2>"$stem.wall"
                fi
                check_output "$stem" "$expected"
                if ((pair>0)); then
                    cmp "$out/captures/$name.0.math-off.stdout" "$stem.stdout"
                    awk -v name="$name" -v pair="$pair" -v side="$side" -v shell="$(cat "$stem.wall")" '
                        $1 == "real" { wall=$2 }
                        $2 == "maximum" && $3 == "resident" { rss=$1 }
                        $2 == "instructions" && $3 == "retired" { insns=$1 }
                        END {
                            if (wall == "" || shell !~ /^[0-9]+[.][0-9]+$/ || rss <= 0 || insns <= 0) exit 1
                            printf "%s\t%s\t%s\t%s\t%s\t%s\t%s\n",name,pair,side,wall,shell,rss,insns
                        }
                    ' "$stem.time" >>"$out/timing.tsv"
                fi
            done
        done
    } <"$out/matrix.tsv"
done
printf 'Seven paired trials per case passed exact output checks. Results in %s\n' "$out/timing.tsv"
