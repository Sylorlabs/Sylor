#!/bin/bash
# Native record slices. Use --build TARGET DIR to cross-compile without
# execution, then --run DIR on the corresponding target host.
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
host=$(zag_native_platform)
ulimit -c 0
ulimit -t 90

variants=(default checked)
select_target() {
    variants=(default checked)
    case "$1" in
        macos-arm64|linux-arm64) ;;
        linux-x86_64) variants+=(fixed fixed-checked) ;;
        *) printf 'Unsupported record-slice target %s\n' "$1" >&2; return 2 ;;
    esac
}
build() {
    local target=$1 dest=$2
    local compiler=${ZNC:-$(zag_native_compiler "$root")} mode
    case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
    test -x "$compiler"
    select_target "$target"
    mkdir "$dest"
    dest=$(cd "$dest" && pwd -P)
    mkdir "$dest/project" "$dest/empty-path"
    cp "$root/tests/record_slices/main.syl" "$dest/project/"
    printf 'name = "record-slices"\nversion = "0"\nedition = "2027"\n' >"$dest/project/sylor.mod"
    local common=(--target "$target" --no-zagd --no-foreground-cache)
    for mode in "${variants[@]}"; do
        local flags=()
        case "$mode" in fixed|fixed-checked) flags+=(--image-layout=fixed) ;; esac
        case "$mode" in checked|fixed-checked) flags+=(--safety=checked) ;; esac
        if ! (
            cd "$dest/project"
            /usr/bin/env -i PATH="$dest/empty-path" LC_ALL=C "$compiler" main.syl \
                "${common[@]}" ${flags[@]+"${flags[@]}"} -o "$dest/$mode"
        ) >"$dest/$mode.build.log" 2>&1; then
            cat "$dest/$mode.build.log" >&2
            printf 'Record slices failed to build for %s (%s)\n' "$target" "$mode" >&2
            return 1
        fi
        test -x "$dest/$mode"
    done
    printf '%s\n' "$target" >"$dest/target"
}
expect() {
    local image=$1 diagnostic=$2 rc=0
    shift 2
    /usr/bin/env -i "$image" "$@" >"$work/stdout" 2>"$work/stderr" || rc=$?
    if [[ -n "$diagnostic" ]]; then
        if [[ $rc == 1 && ! -s "$work/stdout" ]] &&
            printf '%s\n' "$diagnostic" | cmp -s - "$work/stderr"; then return 0; fi
    elif [[ $rc == 0 && ! -s "$work/stderr" ]] &&
        printf 'record slices passed\n' | cmp -s - "$work/stdout"; then return 0
    fi
    printf '%s %s exited %s, expected %s\n' "$image" "$*" "$rc" "${diagnostic:-success}" >&2
    cat "$work/stdout" "$work/stderr" >&2
    return 1
}
run() {
    local dir mode target
    dir=$(cd "$1" && pwd -P)
    target=$(cat "$dir/target")
    if [[ "$target" != "$host" ]]; then
        printf 'Record slices were built for %s but this host is %s\n' "$target" "$host" >&2
        return 2
    fi
    select_target "$target"
    for mode in "${variants[@]}"; do
        expect "$dir/$mode" ""
        expect "$dir/$mode" 'panic: slice index out of bounds' read 1
        expect "$dir/$mode" 'panic: slice index out of bounds' read -1
        expect "$dir/$mode" 'panic: slice index out of bounds' write 1
        expect "$dir/$mode" 'panic: slice index out of bounds' write -1
    done
    for mode in "${variants[@]}"; do
        expect "$dir/$mode" 'panic: slice range out of bounds' negative-lo -1
        expect "$dir/$mode" 'panic: slice range out of bounds' past-hi 3
        expect "$dir/$mode" 'panic: slice range out of bounds' reverse 0
        expect "$dir/$mode" 'panic: slice range out of bounds' past-open-lo 3
    done
    printf 'Record slice values, range checks and index checks passed on %s\n' "$target"
}

case $#:${1:-} in
    0:) work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-record-slices.XXXXXX")
        trap 'rm -rf "$work"' EXIT
        build "$host" "$work/images"
        run "$work/images" ;;
    3:--build) build "$2" "$3" ;;
    2:--run) work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-record-slices.XXXXXX")
        trap 'rm -rf "$work"' EXIT
        run "$2" ;;
    *) printf 'Usage: %s [--build TARGET NEW_DIR | --run DIR]\n' "$0" >&2; exit 2 ;;
esac
