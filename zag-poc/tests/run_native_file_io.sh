#!/bin/bash
# Exercise the runtime's public file helpers in a private workspace.
set -euo pipefail
export LC_ALL=C
umask 077

root=$(cd "$(dirname "$0")/.." && pwd -P)
compiler=${ZNC:-"$root/archimedes"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
target=${SYLOR_TEST_TARGET:-}
if [[ -z "$target" ]]; then
    case "$(uname -s):$(uname -m)" in
        Darwin:arm64) target=macos-arm64 ;;
        Linux:aarch64|Linux:arm64) target=linux-arm64 ;;
        Linux:x86_64|Linux:amd64) target=linux-x86_64 ;;
        *) printf 'Unsupported native test host\n' >&2; exit 2 ;;
    esac
fi

work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-file-io.XXXXXX")
trap 'rm -rf "$work"' EXIT
cd "$work"
mkdir empty-path
printf 'name = "native-file-io"\nversion = "0"\nedition = "2027"\n' >sylor.mod
cat >main.syl <<'SYLOR'
extern fn _zag_write_file(path: []u8, content: @borrows []u8) i32 @io;
extern fn _zag_write_exec(path: []u8, content: @borrows []u8) i32 @io;

fn failure(path: []u8) bool {
    let data: []u8 = _zag_read_file(path);
    let failed: bool = data.len == 0 - 1 && _zag_slice_ptr(data) == null as *i8;
    unsafe { _zag_free(_zag_slice_ptr(data)); }
    return failed;
}

fn check(mode: []u8, data: @borrows []u8) i32 {
    if (data.len != 147456) { return 10; }
    let rc: i32 = 0;
    if (mode[0] == 115) {
        // Repeated failures under the shell descriptor limit would exhaust
        // that limit before the succeeding write if directory reads leaked.
        let i: i32 = 0;
        while (i < 64) {
            if (!failure("missing") || !failure("directory")) { return 11; }
            i = i + 1;
        }
        if (_zag_write_file("directory", data) != 0 - 1) { return 12; }
        if (_zag_write_file("missing/child", data) != 0 - 1) { return 13; }
        if (_zag_write_file("output.bin", data) != 0) { return 14; }
        if (_zag_write_file("empty.bin", "") != 0) { return 15; }
        let empty: []u8 = _zag_read_file("empty.bin");
        let empty_len: i32 = empty.len;
        unsafe { _zag_free(_zag_slice_ptr(empty)); }
        if (empty_len != 0) { return 16; }
        if (_zag_write_exec("exec.bin", data) != 0) { return 17; }
    } else if (mode[0] == 112) {
        if (_zag_write_file("limited.bin", data) != 0 - 1) { rc = 20; }
    } else {
        if (_zag_write_exec("limited-exec.bin", data) != 0 - 1) { rc = 21; }
    }
    return rc;
}

fn main() i32 {
    let data: []u8 = _zag_read_file("input.bin");
    let rc: i32 = check(_zag_arg(1), data);
    unsafe { _zag_free(_zag_slice_ptr(data)); }
    return rc;
}
SYLOR

# Binary data above 128 KiB exercises two read capacity increases.
for (( block=0; block<16384; block++ )); do printf '\000\377Sylor\n\002'; done >input.bin

check_build() (
    kind=$1
    shift
    mkdir "$kind"
    cd "$kind"
    mkdir directory
    cp ../input.bin .
    /usr/bin/env -i PATH="$work/empty-path" "$compiler" ../main.syl --target "$target" \
        --no-zagd --no-foreground-cache "$@" -o fixture
    (
        ulimit -n 32
        ./fixture success
    )
    cmp input.bin output.bin
    cmp input.bin exec.bin
    test -x exec.bin
    test -f empty.bin && test ! -s empty.bin

    # Ignore SIGXFSZ so the application sees EFBIG. The small per-file kernel
    # limit permits a prefix before the failure, with no need to exhaust a disk.
    (
        trap '' XFSZ
        ulimit -f 2
        ./fixture partial
    )
    test -s limited.bin
    bytes=$(wc -c <limited.bin)
    (( bytes < 147456 ))
    head -c "$((bytes))" input.bin | cmp - limited.bin

    # A zero-byte limit also covers failure on the first write. An incomplete
    # output from write_exec must never receive newly added execute bits.
    (
        trap '' XFSZ
        ulimit -f 0
        ./fixture exec
    )
    test -f limited-exec.bin && test ! -s limited-exec.bin
    test ! -x limited-exec.bin
    printf 'Native file I/O passed for %s (%s)\n' "$target" "$kind"
)
check_build standard
check_build checked --safety=checked
