#!/usr/bin/env bash
# Validate standalone ELF headers on every native host and execute on x86-64 Linux.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
. "$root/tests/portable.sh"
host=$(zag_native_platform)
compiler=${ZNC:-$(zag_native_compiler "$root")}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
test -x "$compiler"

work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-static-pie.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    local result=$?
    if [ "$result" -ne 0 ] || [ "${ZAG_TEST_KEEP_WORK:-0}" = 1 ]; then
        printf 'Static PIE test files retained in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM
mkdir -p "$work/empty-path"
cd "$work"
cat >sylor.mod <<'SYL'
name = "static-pie-test"
version = "0"
edition = "2027"
SYL
cat >simple.syl <<'SYL'
fn main() i32 { return 23; }
SYL
cat >application.syl <<'SYL'
global let visits: i32;
global let total: i64;

fn populate(values: @borrows_mut []i32) void {
    // These three ordinary integers equal the old code, data and BSS bases.
    values[0] = 4194304;
    values[1] = 67108864;
    values[2] = 134217728;
    values[3] = 11;
}

fn report(values: @borrows []i32) void {
    let i: i32 = 0;
    while (i < 3) {
        let literal: i64 = values[i] as i64;
        print_i64(literal);
        i = i + 1;
    }
}

fn main() i32 {
    if (visits != 0 || total != 0) { return 30; }
    if (_zag_argc() != 2 || !@strEq(_zag_arg(1), "load bias")) { return 31; }
    let state: []i32 = zalloc_i(4);
    populate(state);
    visits = visits + 1;
    let contribution: i64 = state[3] as i64;
    total = total + contribution;
    _zag_println("static image state");
    report(state);
    zfree_i(state);
    let tally: i64 = visits as i64;
    print_i64(tally);
    let sum: i64 = total;
    print_i64(sum);
    return 0;
}
SYL
cat >application.expected <<'OUT'
static image state
4194304
67108864
134217728
1
11
OUT
: >empty.expected

compile() {
    local source=$1 image=$2
    shift 2
    zag_run_bounded 60 /usr/bin/env -i PATH="$work/empty-path" LC_ALL=C \
        "$compiler" "$source" --no-zagd --no-foreground-cache "$@" -o "$image"
}

# Read byte-sized values so both GNU and BSD od work without depending on host
# integer endianness. Bash functions read elf_bytes from check_elf's scope.
elf_le() {
    local offset=$1 width=$2 value=0 i
    for ((i=0;i<width;i++)); do
        value=$((value | (elf_bytes[offset+i] << (8*i))))
    done
    printf '%s\n' "$value"
}

elf_equal() {
    local offset=$1 width=$2 expected=$3 label=$4 actual
    actual=$(elf_le "$offset" "$width")
    if [ "$actual" -ne "$expected" ]; then
        printf '%s: %s was %s, expected %s\n' "$image" "$label" "$actual" "$expected" >&2
        exit 1
    fi
}

check_elf() {
    local image=$1 kind=$2 base=$3
    local page=4096 headers=232 data=$((67108864-4194304+base)) bss=$((134217728-4194304+base))
    local raw entry code_size data_offset data_size image_size
    local -a elf_bytes
    raw=$(od -An -v -N "$headers" -t u1 "$image")
    # od emits only space-separated decimal bytes and newlines.
    elf_bytes=($raw)
    if [ "${#elf_bytes[@]}" -ne "$headers" ]; then
        printf '%s: incomplete ELF64 program header table\n' "$image" >&2
        exit 1
    fi
    elf_equal 0 4 1179403647 ELF-magic
    elf_equal 4 1 2 ELF-class
    elf_equal 5 1 1 ELF-byte-order
    elf_equal 6 1 1 EI-version
    elf_equal 16 2 "$kind" ELF-type
    elf_equal 18 2 62 ELF-machine
    elf_equal 20 4 1 ELF-version
    elf_equal 32 8 64 ELF-program-header-offset
    elf_equal 40 8 0 ELF-section-header-offset
    elf_equal 52 2 64 ELF-header-size
    elf_equal 54 2 56 ELF-program-header-size
    elf_equal 56 2 3 ELF-program-header-count
    elf_equal 58 2 0 ELF-section-header-size
    elf_equal 60 2 0 ELF-section-header-count
    elf_equal 62 2 0 ELF-section-name-index

    # The complete table consists of just these three PT_LOAD entries. A
    # PT_INTERP or PT_DYNAMIC entry (needed by DT_NEEDED) cannot be present.
    elf_equal 64 4 1 code-type
    elf_equal 68 4 5 code-permissions
    elf_equal 72 8 0 code-file-offset
    elf_equal 80 8 "$base" code-virtual-address
    elf_equal 88 8 "$base" code-physical-address
    code_size=$(elf_le 96 8)
    elf_equal 104 8 "$code_size" code-memory-size
    elf_equal 112 8 "$page" code-alignment

    elf_equal 120 4 1 data-type
    elf_equal 124 4 4 data-permissions
    data_offset=$(((code_size+page-1)/page*page))
    elf_equal 128 8 "$data_offset" data-file-offset
    elf_equal 136 8 "$data" data-virtual-address
    elf_equal 144 8 "$data" data-physical-address
    data_size=$(elf_le 152 8)
    elf_equal 160 8 "$data_size" data-memory-size
    elf_equal 168 8 "$page" data-alignment

    elf_equal 176 4 1 bss-type
    elf_equal 180 4 6 bss-permissions
    elf_equal 184 8 0 bss-file-offset
    elf_equal 192 8 "$bss" bss-virtual-address
    elf_equal 200 8 "$bss" bss-physical-address
    elf_equal 208 8 0 bss-file-size
    elf_equal 216 8 262144 bss-memory-size
    elf_equal 224 8 "$page" bss-alignment

    entry=$(elf_le 24 8)
    image_size=$(wc -c <"$image")
    if ((code_size <= headers || base + code_size > data ||
         entry < base + headers || entry >= base + code_size ||
         data_size < 0 || data + data_size > bss ||
         data_offset + data_size != image_size)); then
        printf '%s: inconsistent entry or segment extent\n' "$image" >&2
        exit 1
    fi
    if [[ "$image" = application.* ]] && ((data_size == 0)); then
        printf '%s: the application has no read-only data\n' "$image" >&2
        exit 1
    fi
}

expect_run() {
    local image=$1 wanted_status=$2 wanted_stdout=$3 status=0
    shift 3
    zag_run_bounded 30 /usr/bin/env -i PATH="$work/empty-path" LC_ALL=C "$work/$image" "$@" \
        >"$image.stdout" 2>"$image.stderr" || status=$?
    if [ "$status" -ne "$wanted_status" ] ||
       ! cmp "$wanted_stdout" "$image.stdout" ||
       ! cmp empty.expected "$image.stderr"; then
        printf '%s returned %s, expected %s\n' "$image" "$status" "$wanted_status" >&2
        cat "$image.stdout" "$image.stderr" >&2
        exit 1
    fi
}

for mode in ordinary checked; do
    for layout in fixed pie; do
        options=(--target linux-x86_64)
        if [ "$mode" = checked ]; then options+=(--safety=checked); fi
        kind=2
        base=4194304
        if [ "$layout" = pie ]; then options+=(--image-layout=pie); kind=3; base=0
        else options+=(--image-layout=fixed); fi
        for fixture in simple application; do
            image="$fixture.$layout.$mode"
            if ! compile "$fixture.syl" "$image" "${options[@]}" >"$image.build.log" 2>&1; then
                cat "$image.build.log" >&2
                exit 1
            fi
            check_elf "$image" "$kind" "$base"
            if [ "$host" = linux-x86_64 ]; then
                if [ "$fixture" = simple ]; then expect_run "$image" 23 empty.expected
                else expect_run "$image" 0 application.expected "load bias"; fi
            fi
        done
    done
done

for mode in ordinary checked; do
    options=(--target linux-x86_64)
    if [ "$mode" = checked ]; then options+=(--safety=checked); fi
    compile application.syl "application.default.$mode" "${options[@]}"
    compile application.syl "application.auto.$mode" "${options[@]}" --image-layout=auto
    compile application.syl "application.alias.$mode" "${options[@]}" --static-pie
    for spelling in default auto alias; do
        cmp "application.pie.$mode" "application.$spelling.$mode"
    done
done

reject() {
    local case_name=$1 result=0
    shift
    local image="reject.$case_name"
    compile simple.syl "$image" "$@" >"$image.stdout" 2>"$image.stderr" || result=$?
    if [ "$result" -ne 1 ] || ! grep -Eq '(^|[[:space:]])A2713:' "$image.stderr" ||
       [ -e "$image" ]; then
        printf 'Expected A2713 and no image for %s, got exit %s\n' "$case_name" "$result" >&2
        cat "$image.stdout" "$image.stderr" >&2
        exit 1
    fi
}

reject duplicate --target linux-x86_64 --static-pie --static-pie
reject duplicate-target --target linux-x86_64 --target linux-x86_64 --static-pie
reject macos-target --target macos-arm64 --static-pie
reject linux-arm-target --target arm64 --static-pie
for option in hot debug run emit-obj dynamic; do
    reject "$option" --target linux-x86_64 --static-pie "--$option"
done
reject duplicate-layout --target linux-x86_64 --image-layout=auto --image-layout=auto
reject invalid-layout --target linux-x86_64 --image-layout=static
reject empty-layout --target linux-x86_64 --image-layout=
reject bare-layout --target linux-x86_64 --image-layout
reject conflicting-layout --target linux-x86_64 --image-layout=fixed --static-pie
reject redundant-layout --target linux-x86_64 --image-layout=pie --static-pie
reject arm-layout --target linux-arm64 --image-layout=auto
reject macos-layout --target macos-arm64 --image-layout=fixed
reject object-layout --target linux-x86_64 --image-layout=auto --emit-obj
reject pie-debug --target linux-x86_64 --image-layout=pie --debug
reject external-pie --target linux-x86_64 --image-layout=pie -l missing
reject receipt-pie --target linux-x86_64 --image-layout=pie --build-receipt unused

for option in hot debug; do
    compile simple.syl "simple.$option" --target linux-x86_64 "--$option"
    test "$(od -An -j16 -N2 -tx1 "simple.$option" | tr -d '[:space:]')" = 0200
done

cat >cabicall.syl <<'SYL'
extern fn getpid() i64 @cabi;
fn main() i32 { unsafe { if (getpid() > 0) { return 0; } } return 1; }
SYL
compile cabicall.syl cabicall --target linux-x86_64 --dynamic --needed libc.so.6
test "$(od -An -j16 -N2 -tx1 cabicall | tr -d '[:space:]')" = 0200

# Cache hits are keyed by resolved layout, and shared by aliases.
cat >cache_fixture.syl <<'SYL'
fn cached() i32 { return 42; }
fn main() i32 {
    _zag_println("independent cache payload");
    return cached();
}
SYL
compile cache_fixture.syl cache-fresh-fixed --target linux-x86_64 --image-layout=fixed
compile cache_fixture.syl cache-fresh-pie --target linux-x86_64 --image-layout=pie
build_cached() {
    local image=$1
    shift
    zag_run_bounded 60 /usr/bin/env -i PATH="$work/empty-path" LC_ALL=C \
        "$compiler" cache_fixture.syl --target linux-x86_64 --no-zagd --cache-report \
        "$@" -o "$image" >"$image.log" 2>&1
}
build_cached cache-fixed --image-layout=fixed
grep -Fq 'cache: MISS stored machine code and data; lowering_calls=1' cache-fixed.log
build_cached cache-fixed-hit --image-layout=fixed
grep -Fq 'lowering_calls=0 payload_substituted=true' cache-fixed-hit.log
build_cached cache-pie
grep -Fq 'cache: MISS stored machine code and data; lowering_calls=1' cache-pie.log
build_cached cache-pie-hit --static-pie
grep -Fq 'lowering_calls=0 payload_substituted=true' cache-pie-hit.log
build_cached cache-fixed-again --image-layout=fixed
grep -Fq 'cache: MISS stored machine code and data; lowering_calls=1' cache-fixed-again.log
for image in cache-fixed cache-fixed-hit cache-fixed-again; do
    cmp cache-fresh-fixed "$image"
done
for image in cache-pie cache-pie-hit; do
    cmp cache-fresh-pie "$image"
done

printf '%s\n' 'x86-64 fixed and static PIE layouts and option diagnostics passed'
if [ "$host" = linux-x86_64 ]; then
    printf '%s\n' 'Native Linux x86-64 fixed and static PIE execution passed'
else
    printf '%s\n' 'Cross-build only. The executable checks run on Linux x86-64.'
fi
