#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
source tests/portable.sh
native_compiler=$(zag_native_compiler "$PWD")
znc_bin=${ZNC:-$native_compiler}
case "$znc_bin" in
    /*) ;;
    *) znc_bin="$PWD/${znc_bin#./}" ;;
esac
repo_root=$PWD
tmp_dir=$(mktemp -d "${TMPDIR:-/tmp}/zag-script-accounting.XXXXXX")
trap 'rm -rf "$tmp_dir"' EXIT
mkdir -p "$tmp_dir/compiler"
ln -s "$znc_bin" "$tmp_dir/compiler/znc"
ln -s "$repo_root/selfhost" "$tmp_dir/compiler/selfhost"
ln -s "$repo_root/std" "$tmp_dir/compiler/std"
znc_bin="$tmp_dir/compiler/znc"

printf '1234567890' >"$tmp_dir/input.txt"
printf 'script_memory_bytes=1048576\nmode=off\n' >"$tmp_dir/.zagd.conf"
printf 'script;\nlet data:[]u8=read_file("input.txt");\nif(data.len!=10){return 1;}\nif(script_alloc_used()!=10){return 2;}\nreturn 0;\n' >"$tmp_dir/read_ok.syl"
(cd "$tmp_dir" && "$znc_bin" read_ok.syl -o read_ok --no-zagd >/dev/null && ./read_ok)

printf 'script_memory_bytes=1048576\nmode=off\n' >"$tmp_dir/.zagd.conf"
dd if=/dev/zero of="$tmp_dir/large.bin" bs=1048576 count=1 status=none
printf 'script;\nlet data:[]u8=read_file("large.bin");\nif(data.len!=1048576){return 1;}\nif(script_alloc_used()!=1048576){return 2;}\nreturn 0;\n' >"$tmp_dir/read_boundary.syl"
(cd "$tmp_dir" && "$znc_bin" read_boundary.syl -o read_boundary --no-zagd >/dev/null && ./read_boundary)

printf 'script_memory_bytes=1048576\nmode=off\n' >"$tmp_dir/.zagd.conf"
dd if=/dev/zero of="$tmp_dir/over.bin" bs=1048576 count=1 status=none
printf x >>"$tmp_dir/over.bin"
printf 'script;\nlet data:[]u8=read_file("over.bin");\nif(data.len!=0){return 1;}\nif(script_alloc_used()!=0){return 2;}\nreturn 0;\n' >"$tmp_dir/read_over.syl"
(cd "$tmp_dir" && "$znc_bin" read_over.syl -o read_over --no-zagd >/dev/null && ./read_over 2>read_over.err && grep -q 'memory limit exceeded by read_file result' read_over.err)

# A sparse file makes the preflight boundary observable without materializing a
# large test input. The Script allocator must reject twice before any root
# allocation is charged; the runtime must never stage the apparent 128 MiB
# file through the ordinary unbounded read helper.
truncate -s 134217728 "$tmp_dir/sparse-over-limit.bin"
printf 'script_memory_bytes=1048576\nmode=off\n' >"$tmp_dir/.zagd.conf"
printf 'script;\nlet first:[]u8=read_file("sparse-over-limit.bin");\nlet second:[]u8=read_file("sparse-over-limit.bin");\nif(first.len!=0||second.len!=0){return 1;}\nif(script_alloc_used()!=0){return 2;}\nreturn 0;\n' >"$tmp_dir/read_sparse_over.syl"
(cd "$tmp_dir" && "$znc_bin" read_sparse_over.syl -o read_sparse_over --no-zagd --no-foreground-cache >/dev/null && ./read_sparse_over 2>read_sparse_over.err && test "$(grep -c 'memory limit exceeded by read_file result' read_sparse_over.err)" -eq 2)

# A failed open must not charge the Script arena.  The native runtime also
# releases its temporary NUL-terminated path bridge on this failure path.
printf 'script;\nlet data:[]u8=read_file("does-not-exist");\nif(data.len>=0){return 1;}\nif(script_alloc_used()!=0){return 2;}\nreturn 0;\n' >"$tmp_dir/read_missing.syl"
(cd "$tmp_dir" && "$znc_bin" read_missing.syl -o read_missing --no-zagd >/dev/null && ./read_missing)

# The request includes the four-word result, worst-case 8-byte alignment,
# NUL-terminated command and one extra byte to detect stdout overflow.
for policy in script_process_arena script_bounded_heap; do
    overhead=0
    if [ "$policy" = script_bounded_heap ]; then overhead=16; fi
    command='printf bounded'
    capture=1048400
    expected=$((32 + 7 + ${#command} + 1 + capture + 1 + overhead))
    cat >"$tmp_dir/process_ok.syl" <<ZAG
script;
let result=process_run_timeout("$command",1000,$capture);
if(process_result_state(result)!=process_state_exited()){return 1;}
if(!@strEq(process_result_output(result),"bounded")){return 2;}
if(script_alloc_used()!=$expected){return 3;}
return 0;
ZAG
    (cd "$tmp_dir" && "$znc_bin" process_ok.syl -o process_ok --no-zagd \
        --script-allocator "$policy" >/dev/null && ./process_ok)

    cat >"$tmp_dir/process_over.syl" <<'ZAG'
script;
let result=process_run_timeout("printf launched > over-budget-marker",1000,1048576);
if(process_result_state(result)!=process_state_runtime_error() ||
   process_result_status(result)!=-1 ||
   process_result_output(result).len!=0){return 1;}
if(script_alloc_used()!=0){return 2;}
return 0;
ZAG
    (cd "$tmp_dir" && "$znc_bin" process_over.syl -o process_over --no-zagd \
        --script-allocator "$policy" >/dev/null && ./process_over 2>process_over.err &&
        grep -q 'memory limit exceeded by process capture' process_over.err &&
        test ! -e over-budget-marker)
done

printf 'script;\nstruct Pair{x:i64,y:i64}\nlet p:*Pair=new(Pair{.x=7,.y=9});\nif(p==null as *Pair){return 1;}\nif(p.*.x+p.*.y!=16){return 2;}\nif(script_alloc_used()!=16){return 3;}\nreturn 0;\n' >"$tmp_dir/new_ok.syl"
(cd "$tmp_dir" && "$znc_bin" new_ok.syl -o new_ok --no-zagd >/dev/null && ./new_ok)

printf 'script;\nstruct Pair{x:i64,y:i64}\nlet fill:*i8=script_alloc(1048570);\nlet p:*Pair=new(Pair{.x=7,.y=9});\nif(p!=null as *Pair){return 1;}\nif(script_alloc_used()!=1048570){return 2;}\nreturn 0;\n' >"$tmp_dir/new_over.syl"
(cd "$tmp_dir" && "$znc_bin" new_over.syl -o new_over --no-zagd >/dev/null && ./new_over)

# A strict imported helper keeps its explicit ordinary allocation behavior.
# Its `make` is neither rewritten nor falsely charged to the root ScriptContext.
cat >"$tmp_dir/strict_alloc.syl" <<'ZAG'
@import("std:list")
fn strict_make() ArrayList[u8] {
    let values:ArrayList[u8]=make[u8](2);
    push[u8](&values,7); push[u8](&values,9);
    return values;
}
ZAG
cat >"$tmp_dir/import_strict.syl" <<'ZAG'
script;
@import("strict_alloc.syl")
let before:i64=script_alloc_used();
let values:ArrayList[u8]=strict_make();
if(values.len!=2||values.data[0]!=7||values.data[1]!=9){return 1;}
if(script_alloc_used()!=before){return 2;}
return 0;
ZAG
(cd "$tmp_dir" && "$znc_bin" import_strict.syl -o import_strict --no-zagd >/dev/null && ./import_strict)

echo "script allocation accounting: PASS"
