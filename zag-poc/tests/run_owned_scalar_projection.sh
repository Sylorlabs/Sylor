#!/bin/bash
# A scalar copied from owned storage can cross an ordinary call boundary.
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd -P)
compiler=${ZNC:-"$root/archimedes"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-owned-scalar.XXXXXX")
trap 'rm -rf "$work"' EXIT
cd "$work"
mkdir empty-path
printf 'name = "owned-scalar"\nversion = "0"\nedition = "2027"\n' >sylor.mod
printf '\002' >data.bin
invoke() {
    /usr/bin/env -i PATH="$work/empty-path" "$compiler" "$@" \
        --no-zagd --no-foreground-cache --no-analyze
}

cat >scalar.syl <<'SYLOR'
fn read_int(x: i32) i32 { return x; }
fn main() i32 {
    unsafe {
        let values: *i32 = _zag_malloc(16) as *i32;
        values[0] = 40;
        let left: i32 = read_int(values[0]);
        _zag_free(values as *i8);
        let bytes: []u8 = _zag_read_file("data.bin");
        let right: i32 = read_int(bytes[0] as i32);
        _zag_free(_zag_slice_ptr(bytes));
        return left + right - 42;
    }
}
SYLOR
invoke scalar.syl -o scalar
./scalar

reject() {
    local file=$1 marker=$2
    if invoke check "$file" >reject.out 2>&1; then
        printf 'Ownership checker accepted %s\n' "$file" >&2
        exit 1
    fi
    grep -Fq 'error[E0204]:' reject.out && grep -Fq "$marker" reject.out ||
        { cat reject.out >&2; exit 1; }
}
cat >address.syl <<'SYLOR'
extern fn capture(x: *i32) void;
fn main() i32 {
    unsafe {
        let values: *i32 = _zag_malloc(16) as *i32;
        capture(&values[0]);
        _zag_free(values as *i8);
        return 0;
    }
}
SYLOR
reject address.syl 'escapes through uncontracted call'

cat >pointer_element.syl <<'SYLOR'
extern fn capture(x: *i8) void;
fn main() i32 {
    unsafe {
        let values: **i8 = _zag_malloc(16) as **i8;
        capture(values[0]);
        _zag_free(values as *i8);
        return 0;
    }
}
SYLOR
reject pointer_element.syl 'escapes through uncontracted call'

cat >pointer_bits.syl <<'SYLOR'
extern fn capture(x: i64) void;
fn main() i32 {
    unsafe {
        let values: *i32 = _zag_malloc(16) as *i32;
        capture(values as i64);
        _zag_free(values as *i8);
        return 0;
    }
}
SYLOR
reject pointer_bits.syl 'escapes through uncontracted call'

cat >freed.syl <<'SYLOR'
fn read_int(x: i32) i32 { return x; }
fn main() i32 {
    unsafe {
        let values: *i32 = _zag_malloc(16) as *i32;
        _zag_free(values as *i8);
        return read_int(values[0]);
    }
}
SYLOR
reject freed.syl 'use after free'

printf 'Owned scalar projections and ownership escape controls passed\n'
