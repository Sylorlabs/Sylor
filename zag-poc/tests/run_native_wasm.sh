#!/usr/bin/env bash
# Archimedes WebAssembly binary emission suite (self-contained — no wasm-ld/llvm).
set -eu
cd "$(dirname "$0")/.."
pass=0; fail=0
work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-wasm.XXXXXX")
trap 'rm -rf "$work"' EXIT
SCRIPT_DIR="$(dirname "$0")"

ZNC="${ZNC:-./znc}"
if [ ! -x "$ZNC" ]; then
    echo "  XX  $ZNC missing — run ./bootstrap.sh first or set ZNC"
    echo "════ native-wasm pass=0 fail=1 ════"; exit 1
fi

wasm_validate(){ local wf="$1"
    local ok=1
    # magic \0asm
    local b0 b1 b2 b3
    b0=$(od -An -tx1 -N1 "$wf" | tr -d ' ')
    b1=$(od -An -tx1 -j1 -N1 "$wf" | tr -d ' ')
    b2=$(od -An -tx1 -j2 -N1 "$wf" | tr -d ' ')
    b3=$(od -An -tx1 -j3 -N1 "$wf" | tr -d ' ')
    [ "$b0" = "00" ] && [ "$b1" = "61" ] && [ "$b2" = "73" ] && [ "$b3" = "6d" ] || { ok=0; echo "      bad magic"; }
    # version 1
    local v0 v1 v2 v3
    v0=$(od -An -tx1 -j4 -N1 "$wf" | tr -d ' ')
    v1=$(od -An -tx1 -j5 -N1 "$wf" | tr -d ' ')
    v2=$(od -An -tx1 -j6 -N1 "$wf" | tr -d ' ')
    v3=$(od -An -tx1 -j7 -N1 "$wf" | tr -d ' ')
    [ "$v0" = "01" ] && [ "$v1" = "00" ] && [ "$v2" = "00" ] && [ "$v3" = "00" ] || { ok=0; echo "      bad version"; }
    # must contain type(1), function(3), export(7), code(10) sections
    od -An -tx1 "$wf" | grep -q ' 01 ' || { ok=0; echo "      missing type section"; }
    od -An -tx1 "$wf" | grep -q ' 03 ' || { ok=0; echo "      missing function section"; }
    od -An -tx1 "$wf" | grep -q ' 07 ' || { ok=0; echo "      missing export section"; }
    od -An -tx1 "$wf" | grep -q ' 0a ' || { ok=0; echo "      missing code section"; }
    # exported symbol name for a future pure-Sylor runtime
    strings "$wf" 2>/dev/null | grep -qx 'main' || { ok=0; echo "      missing exported main"; }
    # no stub markers in binary (strings)
    if strings "$wf" 2>/dev/null | grep -qE 'unsupported|unimplemented|stub|TODO'; then
        ok=0; echo "      found stub marker string in wasm output"
    fi
    echo "$ok"
}

wasm_build(){ local src="$1" out="$2"
    "$ZNC" "$src" --target wasm --no-zagd --no-foreground-cache -o "$out" >"$work/znc_wasm_out" 2>&1
}

# Runtime execution must be implemented in Sylor. External engines are not a
# shipping path, fallback, or test oracle. Until the pure-Sylor runtime exists,
# emission is checked structurally and runtime evidence remains unsupported.
wasm_runtime_expect(){ local wf="$1" expect="$2" label="$3"
    : "$wf" "$expect"
    echo "  --  UNSUPPORTED runtime $label (pure-Sylor WASM runtime not implemented)"
    return 2
}

echo "── znc WASM backend (selfhost/native/wasm.syl) ──"

wasm_build examples/wasm_ret42.syl "$work/wasm_ret42.wasm"
r=$(wasm_validate "$work/wasm_ret42.wasm")
if [ "$(echo "$r" | tail -1)" = "1" ]; then
    echo "  ok  wasm_ret42.syl (magic/version/sections/export main)"; pass=$((pass+1))
else
    echo "  XX  wasm_ret42.syl"; echo "$r"; fail=$((fail+1))
fi
set +e
wasm_runtime_expect "$work/wasm_ret42.wasm" 42 "return literal 42"; rt=$?
set -e
case "$rt" in
    0) pass=$((pass+1)) ;;
    1) fail=$((fail+1)) ;;
    2) : ;;
esac

printf 'fn fib(n: i32) i32 { if (n < 2) { return n; } return fib(n - 1) + fib(n - 2); } fn main() i32 { return fib(10); }' > "$work/wasm_fib.syl"
wasm_build "$work/wasm_fib.syl" "$work/wasm_fib.wasm"
r=$(wasm_validate "$work/wasm_fib.wasm")
if [ "$(echo "$r" | tail -1)" = "1" ]; then
    echo "  ok  wasm recursion + if/else"; pass=$((pass+1))
else
    echo "  XX  wasm recursion + if/else"; echo "$r"; fail=$((fail+1))
fi
set +e
wasm_runtime_expect "$work/wasm_fib.wasm" 55 "fib(10)"; rt=$?
set -e
case "$rt" in
    0) pass=$((pass+1)) ;;
    1) fail=$((fail+1)) ;;
    2) : ;;
esac

printf 'fn main() i32 { let s: i32 = 0; let i: i32 = 1; while (i <= 10) { s = s + i; i = i + 1; } return s; }' > "$work/wasm_while.syl"
wasm_build "$work/wasm_while.syl" "$work/wasm_while.wasm"
r=$(wasm_validate "$work/wasm_while.wasm")
if [ "$(echo "$r" | tail -1)" = "1" ]; then
    echo "  ok  wasm while loop"; pass=$((pass+1))
else
    echo "  XX  wasm while loop"; echo "$r"; fail=$((fail+1))
fi
set +e
wasm_runtime_expect "$work/wasm_while.wasm" 55 "sum 1..10"; rt=$?
set -e
case "$rt" in
    0) pass=$((pass+1)) ;;
    1) fail=$((fail+1)) ;;
    2) : ;;
esac

printf 'struct P { x: i32, y: i32 } fn main() i32 { let p: P = P{ .x = 30, .y = 12 }; return p.x + p.y; }' > "$work/wasm_struct.syl"
wasm_build "$work/wasm_struct.syl" "$work/wasm_struct.wasm"
r=$(wasm_validate "$work/wasm_struct.wasm")
if [ "$(echo "$r" | tail -1)" = "1" ]; then
    echo "  ok  wasm struct fields"; pass=$((pass+1))
else
    echo "  XX  wasm struct fields"; echo "$r"; fail=$((fail+1))
fi
set +e
wasm_runtime_expect "$work/wasm_struct.wasm" 42 "struct field add"; rt=$?
set -e
case "$rt" in
    0) pass=$((pass+1)) ;;
    1) fail=$((fail+1)) ;;
    2) : ;;
esac

wasm_build examples/wasm_demo.syl "$work/wasm_demo.wasm"
r=$(wasm_validate "$work/wasm_demo.wasm")
if [ "$(echo "$r" | tail -1)" = "1" ]; then
    echo "  ok  wasm_demo.syl"; pass=$((pass+1))
else
    echo "  XX  wasm_demo.syl"; echo "$r"; fail=$((fail+1))
fi
set +e
wasm_runtime_expect "$work/wasm_demo.wasm" 0 "wasm_demo main"; rt=$?
set -e
case "$rt" in
    0) pass=$((pass+1)) ;;
    1) fail=$((fail+1)) ;;
    2) : ;;
esac

wasm_build examples/numeric.syl "$work/wasm_numeric.wasm"
r=$(wasm_validate "$work/wasm_numeric.wasm")
if [ "$(echo "$r" | tail -1)" = "1" ]; then
    echo "  ok  numeric.syl → .wasm"; pass=$((pass+1))
else
    echo "  XX  numeric.syl → .wasm"; echo "$r"; fail=$((fail+1))
fi

wasm_build examples/wasm_float.syl "$work/wasm_float.wasm"
r=$(wasm_validate "$work/wasm_float.wasm")
if [ "$(echo "$r" | tail -1)" = "1" ]; then
    echo "  ok  wasm_float.syl (f32/f64 locals + add/mul)"; pass=$((pass+1))
else
    echo "  XX  wasm_float.syl"; echo "$r"; fail=$((fail+1))
fi
set +e
wasm_runtime_expect "$work/wasm_float.wasm" 8 "f32/f64 (1.5+2.5)*2"; rt=$?
set -e
case "$rt" in
    0) pass=$((pass+1)) ;;
    1) fail=$((fail+1)) ;;
    2) : ;;
esac

wasm_build examples/wasm_op.syl "$work/wasm_op.wasm"
r=$(wasm_validate "$work/wasm_op.wasm")
if [ "$(echo "$r" | tail -1)" = "1" ]; then
    echo "  ok  wasm_op.syl (enum + union switch)"; pass=$((pass+1))
else
    echo "  XX  wasm_op.syl"; echo "$r"; fail=$((fail+1))
fi
set +e
wasm_runtime_expect "$work/wasm_op.wasm" 0 "wasm_op enum/union switch"; rt=$?
set -e
case "$rt" in
    0) pass=$((pass+1)) ;;
    1) fail=$((fail+1)) ;;
    2) : ;;
esac

# union literal as call argument (expression position, not let binding)
printf 'enum OpClass { Numeric, Control, Memory } union WasmOp { local_get: i32, i32_const: i64, i32_add: bool } fn classify(op: WasmOp) OpClass { let cls: OpClass = OpClass.Control; switch (op) { .local_get => |_idx| { cls = OpClass.Memory; } .i32_const => |_v| { cls = OpClass.Numeric; } .i32_add => |_x| { cls = OpClass.Numeric; } } return cls; } fn code(c: OpClass) i32 { let r: i32 = 0; switch (c) { .Numeric => { r = 1; } .Control => { r = 2; } .Memory => { r = 3; } } return r; } fn main() i32 { return code(classify(WasmOp{ .i32_const = 42 })); }' > "$work/wasm_union_lit_arg.syl"
wasm_build "$work/wasm_union_lit_arg.syl" "$work/wasm_union_lit_arg.wasm"
r=$(wasm_validate "$work/wasm_union_lit_arg.wasm")
if [ "$(echo "$r" | tail -1)" = "1" ]; then
    echo "  ok  wasm union literal as call arg"; pass=$((pass+1))
else
    echo "  XX  wasm union literal as call arg"; echo "$r"; fail=$((fail+1))
fi
set +e
wasm_runtime_expect "$work/wasm_union_lit_arg.wasm" 1 "union literal call arg"; rt=$?
set -e
case "$rt" in
    0) pass=$((pass+1)) ;;
    1) fail=$((fail+1)) ;;
    2) : ;;
esac

# nested union switch (outer capture feeds inner union literal payload)
printf 'enum OpClass { Numeric, Control, Memory } union WasmOp { local_get: i32, i32_const: i64, i32_add: bool } fn classify(op: WasmOp) OpClass { let cls: OpClass = OpClass.Control; switch (op) { .local_get => |_idx| { cls = OpClass.Memory; } .i32_const => |_v| { cls = OpClass.Numeric; } .i32_add => |_x| { cls = OpClass.Numeric; } } return cls; } fn code(c: OpClass) i32 { let r: i32 = 0; switch (c) { .Numeric => { r = 1; } .Control => { r = 2; } .Memory => { r = 3; } } return r; } fn main() i32 { let r: i32 = 0; switch (WasmOp{ .local_get = 7 }) { .local_get => |idx| { switch (WasmOp{ .i32_const = idx }) { .i32_const => |_v| { r = code(classify(WasmOp{ .i32_const = 99 })); } .local_get => |_i| { r = 0; } .i32_add => |_x| { r = 0; } } } .i32_const => |_v| { r = 0; } .i32_add => |_x| { r = 0; } } return r; }' > "$work/wasm_nested_union_sw.syl"
wasm_build "$work/wasm_nested_union_sw.syl" "$work/wasm_nested_union_sw.wasm"
r=$(wasm_validate "$work/wasm_nested_union_sw.wasm")
if [ "$(echo "$r" | tail -1)" = "1" ]; then
    echo "  ok  wasm nested union switch + literal subject"; pass=$((pass+1))
else
    echo "  XX  wasm nested union switch"; echo "$r"; fail=$((fail+1))
fi
set +e
wasm_runtime_expect "$work/wasm_nested_union_sw.wasm" 1 "nested union switch"; rt=$?
set -e
case "$rt" in
    0) pass=$((pass+1)) ;;
    1) fail=$((fail+1)) ;;
    2) : ;;
esac

# enum + union combo with struct literal call arg
printf 'enum Kind { A, B } union U { a: i32, b: Kind } struct P { x: i32, y: i32 } fn tag(u: U) i32 { let r: i32 = 0; switch (u) { .a => |v| { r = v; } .b => |k| { switch (k) { .A => { r = 10; } .B => { r = 20; } } } } return r; } fn add(p: P) i32 { return p.x + p.y; } fn main() i32 { return tag(U{ .b = Kind.B }) + add(P{ .x = 3, .y = 4 }); }' > "$work/wasm_enum_union_combo.syl"
wasm_build "$work/wasm_enum_union_combo.syl" "$work/wasm_enum_union_combo.wasm"
r=$(wasm_validate "$work/wasm_enum_union_combo.wasm")
if [ "$(echo "$r" | tail -1)" = "1" ]; then
    echo "  ok  wasm enum+union combo + struct literal arg"; pass=$((pass+1))
else
    echo "  XX  wasm enum+union combo"; echo "$r"; fail=$((fail+1))
fi
set +e
wasm_runtime_expect "$work/wasm_enum_union_combo.wasm" 27 "enum+union combo"; rt=$?
set -e
case "$rt" in
    0) pass=$((pass+1)) ;;
    1) fail=$((fail+1)) ;;
    2) : ;;
esac

# empty-payload union variant (bool placeholder) via expression-position literal
printf 'union W { noop: bool, val: i32 } fn pick(w: W) i32 { switch (w) { .noop => |_x| { return 0; } .val => |v| { return v; } } return -1; } fn main() i32 { return pick(W{ .noop = true }) + pick(W{ .val = 11 }); }' > "$work/wasm_union_empty.syl"
wasm_build "$work/wasm_union_empty.syl" "$work/wasm_union_empty.wasm"
r=$(wasm_validate "$work/wasm_union_empty.wasm")
if [ "$(echo "$r" | tail -1)" = "1" ]; then
    echo "  ok  wasm empty-payload union variant literal"; pass=$((pass+1))
else
    echo "  XX  wasm empty-payload union variant"; echo "$r"; fail=$((fail+1))
fi
set +e
wasm_runtime_expect "$work/wasm_union_empty.wasm" 11 "empty payload union"; rt=$?
set -e
case "$rt" in
    0) pass=$((pass+1)) ;;
    1) fail=$((fail+1)) ;;
    2) : ;;
esac

# f32/f64 edge cases: f32 add, f32→f64 cast, f64 mul, trunc to i32
printf 'fn main() i32 { let a: f32 = 1.5; let b: f32 = 2.5; let c: f32 = a + b; let d: f64 = c as f64; let e: f64 = d * 1.75; return e as i32; }' > "$work/wasm_float_edge.syl"
wasm_build "$work/wasm_float_edge.syl" "$work/wasm_float_edge.wasm"
r=$(wasm_validate "$work/wasm_float_edge.wasm")
if [ "$(echo "$r" | tail -1)" = "1" ]; then
    echo "  ok  wasm f32/f64 edge (cast + mul + trunc)"; pass=$((pass+1))
else
    echo "  XX  wasm f32/f64 edge"; echo "$r"; fail=$((fail+1))
fi
set +e
wasm_runtime_expect "$work/wasm_float_edge.wasm" 7 "f32/f64 edge"; rt=$?
set -e
case "$rt" in
    0) pass=$((pass+1)) ;;
    1) fail=$((fail+1)) ;;
    2) : ;;
esac

# negative f32 literal (unary minus on float)
printf 'fn main() i32 { let a: f32 = -1.5; return a as i32; }' > "$work/wasm_neg_f32_lit.syl"
wasm_build "$work/wasm_neg_f32_lit.syl" "$work/wasm_neg_f32_lit.wasm"
r=$(wasm_validate "$work/wasm_neg_f32_lit.wasm")
if [ "$(echo "$r" | tail -1)" = "1" ]; then
    echo "  ok  wasm negative f32 literal"; pass=$((pass+1))
else
    echo "  XX  wasm negative f32 literal"; echo "$r"; fail=$((fail+1))
fi
set +e
wasm_runtime_expect "$work/wasm_neg_f32_lit.wasm" -1 "negative f32 literal"; rt=$?
set -e
case "$rt" in
    0) pass=$((pass+1)) ;;
    1) fail=$((fail+1)) ;;
    2) : ;;
esac

# f64 literal call args (f32 + f64 parameters)
printf 'fn scale(x: f32, y: f64) f64 { return x as f64 * y; } fn main() i32 { let r: f64 = scale(1.25, 2.75); return r as i32; }' > "$work/wasm_f64_call_lit.syl"
wasm_build "$work/wasm_f64_call_lit.syl" "$work/wasm_f64_call_lit.wasm"
r=$(wasm_validate "$work/wasm_f64_call_lit.wasm")
if [ "$(echo "$r" | tail -1)" = "1" ]; then
    echo "  ok  wasm f64 literal call args"; pass=$((pass+1))
else
    echo "  XX  wasm f64 literal call args"; echo "$r"; fail=$((fail+1))
fi
set +e
wasm_runtime_expect "$work/wasm_f64_call_lit.wasm" 3 "f64 literal call args (1.25*2.75)"; rt=$?
set -e
case "$rt" in
    0) pass=$((pass+1)) ;;
    1) fail=$((fail+1)) ;;
    2) : ;;
esac

# mixed f32/f64 promotion in calls (f32 arg + f64 literal → f64 param)
printf 'fn mix(a: f32, b: f64) f64 { return a as f64 + b; } fn main() i32 { let x: f32 = 2.0; return mix(x, 3.5) as i32; }' > "$work/wasm_f32_f64_call.syl"
wasm_build "$work/wasm_f32_f64_call.syl" "$work/wasm_f32_f64_call.wasm"
r=$(wasm_validate "$work/wasm_f32_f64_call.wasm")
if [ "$(echo "$r" | tail -1)" = "1" ]; then
    echo "  ok  wasm mixed f32/f64 call promotion"; pass=$((pass+1))
else
    echo "  XX  wasm mixed f32/f64 call promotion"; echo "$r"; fail=$((fail+1))
fi
set +e
wasm_runtime_expect "$work/wasm_f32_f64_call.wasm" 5 "mixed f32/f64 call"; rt=$?
set -e
case "$rt" in
    0) pass=$((pass+1)) ;;
    1) fail=$((fail+1)) ;;
    2) : ;;
esac

# Library mode exports only explicitly named public functions and never adds
# print imports. Compare with the equivalent literal-return module to catch a
# valid binary that silently substitutes zero for an unsupported field.
library_tmp="$work/library"
mkdir "$library_tmp"
wasm_library() {
    "$ZNC" "$library_tmp/input.syl" --target wasm --wasm-exports "$1" \
        --no-zagd --no-foreground-cache -o "$library_tmp/$2.wasm" >"$library_tmp/log" 2>&1
}
cat >"$library_tmp/input.syl" <<'EOF'
pub fn count() i32 { return "a\n\x42\0é".len; }
pub fn blank() i32 { return "".len; }
fn private_fn() i32 { return 9; }
fn main() i32 { return 0; }
EOF
wasm_library count,blank length
cat >"$library_tmp/input.syl" <<'EOF'
pub fn count() i32 { return 6; }
pub fn blank() i32 { return 0; }
fn private_fn() i32 { return 9; }
fn main() i32 { return 0; }
EOF
wasm_library count,blank constant
if cmp -s "$library_tmp/length.wasm" "$library_tmp/constant.wasm" &&
   strings "$library_tmp/length.wasm" | grep -qx count &&
   strings "$library_tmp/length.wasm" | grep -qx blank &&
   ! strings "$library_tmp/length.wasm" | grep -Eq 'main|print_|private_fn'; then
    echo "  ok  explicit exports and decoded string lengths"; pass=$((pass+1))
else
    echo "  XX  explicit exports or decoded string lengths"; fail=$((fail+1))
fi
for invalid in private_fn missing count,count; do
    if wasm_library "$invalid" invalid || ! grep -q 'wasm codegen error' "$library_tmp/log"; then
        echo "  XX  expected rejection for $invalid"; fail=$((fail+1))
    else
        echo "  ok  rejected $invalid"; pass=$((pass+1))
    fi
done
for field in len width; do
    printf 'struct Box { %s: i32 } pub fn read_box() i32 { let b: Box = Box{ .%s = 42 }; return b.%s; }\n' \
        "$field" "$field" "$field" >"$library_tmp/input.syl"
    wasm_library read_box "$field"
done
if cmp -s "$library_tmp/len.wasm" "$library_tmp/width.wasm"; then
    echo "  ok  struct field named len"; pass=$((pass+1))
else
    echo "  XX  struct field named len"; fail=$((fail+1))
fi

# The fixture verifier executes only its fixed freestanding modules.
set +e
ZNC="$ZNC" bash tests/wasm_fixture/run.sh; fixture_rc=$?
set -e
case "$fixture_rc" in
    0) echo "  ok  named export fixtures including lexical cleanup"; pass=$((pass+1)) ;;
    77) : ;;
    *) echo "  XX  named export or lexical cleanup fixture"; fail=$((fail+1)) ;;
esac

# The compiler must never fall back to Wasmtime, Cargo, Node, or another host
# implementation. `--run` is a stable hard error until Sylor owns the runtime.
if "$ZNC" examples/wasm_ret42.syl --target wasm -o "$work/wasm_no_external_run.wasm" --run \
    >"$work/wasm_no_external_run.log" 2>&1; then
    echo "  XX  wasm --run must fail closed without a pure-Sylor runtime"
    fail=$((fail+1))
elif grep -q 'E0800: WASM execution requires a pure-Sylor runtime' "$work/wasm_no_external_run.log" &&
     ! grep -Eqi 'wasmtime|cargo|node' "$work/wasm_no_external_run.log"; then
    echo "  ok  wasm --run fails closed without invoking another language/runtime"
    pass=$((pass+1))
else
    echo "  XX  wasm --run missing pure-Sylor fail-closed diagnostic"
    sed -n '1,8p' "$work/wasm_no_external_run.log"
    fail=$((fail+1))
fi

echo "════ native-wasm pass=$pass fail=$fail ════"
[ "$fail" -eq 0 ]
