#!/usr/bin/env bash
# Supply one unchanged compiler source snapshot and two corresponding tools.
set -euo pipefail
export LC_ALL=C
project=$(cd "${PREPARE_SOURCE:?Set PREPARE_SOURCE to a zag-poc directory}" && pwd -P)
old=${BASE_ZNC:?Set BASE_ZNC to the baseline compiler}
new=${ZNC:?Set ZNC to the new compiler}
case $old in /*) ;; *) old=$PWD/$old ;; esac
case $new in /*) ;; *) new=$PWD/$new ;; esac
test -x "$old"
test -x "$new"
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-prepare-measure.XXXXXX")
work=$(cd "$work" && pwd -P)
trap 'echo "Build evidence retained in $work" >&2' EXIT
mkdir "$work/empty" "$work/src"
cp -R "$project"/{selfhost,std,sylor.mod} "$work/src/"
cd "$work/src"
ulimit -c 0
ulimit -t 180
record=.zag-cache/zagd/semantic.record
echo 'pair side wall_s instructions max_resident_bytes parse_ms arity_ms duplicate_ms publication_ms frontend_ms'
for i in 0 1 2 3 4 5; do
    order=(before after)
    if ((i%2==0)); then order=(after before); fi
    for side in "${order[@]}"; do
        log="$work/$i.$side"
        compiler=$new
        if [[ $side == before ]]; then compiler=$old; fi
        rm -f "$work/app" "$record" .zagd.semantic-ready
        /usr/bin/env -i PATH="$work/empty" LC_ALL=C TMPDIR="$work" \
            /usr/bin/time -lp -o "$log.cpu" "$compiler" selfhost/native/znc.syl \
            --target macos-arm64 --no-zagd --no-analyze --no-foreground-cache \
            --archimedes-report -o "$work/app" >"$log.out" 2>"$log.err"
        test -s "$record"
        grep -qx ready .zagd.semantic-ready
        if [[ ! -f "$work/reference" ]]; then
            cp "$work/app" "$work/reference"
            cp "$record" "$work/record"
        fi
        cmp "$work/app" "$work/reference"
        cmp "$record" "$work/record"
        if ((i==0)); then continue; fi
        awk -v i="$i" -v side="$side" '
            $1=="real" {wall=$2}
            $2=="instructions" && $3=="retired"{retired=$1}
            $2=="maximum" && $3=="resident"{rss=$1}
            $1=="Archimedes" && $2~/^phase=/{v[substr($2,7)]=substr($3,4)}
            END {
                if(wall<=0 || rss<=0 || retired<=0 || !("front.publish" in v)) exit 1
                print i,side,wall,retired,rss,v["build.parse"],v["front.arity"],v["front.duplicates"],v["front.publish"],v["build.frontend"]
            }' "$log.cpu" "$log.err" "$log.out" | tee -a "$work/samples"
    done
done
for side in before after; do
    printf 'median %s' "$side"
    for field in 3 4 5 6 7 8 9 10; do
        median=$(awk -v k="$field" -v s="$side" '$2==s{print $k}' "$work/samples" | sort -n | sed -n '3p')
        printf ' %s' "$median"
    done
    printf '\n'
done
wc -c "$old" "$new" "$work/reference" "$work/record"
