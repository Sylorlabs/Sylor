# Normalized local bounds for native induction

This extends the literal-bound experiment to the exact adjacent AST shape
`let n:i32 = expr; let i:i32 = 0; while (i < n) { ...; i=i+1; }`
in the strict, unchecked scalar x86 AST witness. Before each declaration
is emitted, its name must be absent from the current binding stack and
global namespace, and the initializer itself must be a value expression
without statement-bearing arms, calls, or alias-producing syntax. After those declarations the normal lowering has
materialized a canonical signed i32 in each distinct private qword slot.
The rule does not remove that initial normalization or infer it from a
formal parameter, field spelling, slice length, or raw pointer load.

The original loop comparison remains in place. If the body is reached,
`0 <= i < n <= INT32_MAX`. The audited body prefix cannot change either
binding, create an alias, or jump across the final update. Its simple
value expressions and direct assignments to other non-byref i32/i64
locals still use the stock lowering. Therefore the final updated i is
already canonical and can be emitted as load/add-immediate/store.
Nonpositive bounds remain zero-trip. Checked and sanitized paths,
edition-2027 dispatch, unknown effects, indirect writes, scope rebinding
and nonadjacent producers retain stock behavior. These gates depend on
the frozen built-in integer semantics, not just a source type string.

Run `bash replay.sh /path/to/pinned/zag-poc /path/to/new-scratch`.
Modes are stock, literal-only with the fresh binding gate, and runtime
normalized bound. The actual compiler's ownership-path ancestor walk
(`zt_agg_path_prefix`) is extracted verbatim with its two data types.
The harness constructs independent paths to test exact prefix outcomes;
it is not a whole-compiler throughput measurement. Other controls
exercise actual normalization of noncanonical raw qwords and require
byte-identical images for out-of-scope loops and checked mode.
The driver stops at focused scalar allocation/optimization/ELF
production. Compiler defaults and the production CLI route are unchanged.

The ownership-path body emitted 300 selected records in both stock and
literal-only mode, and 290 with the proved runtime bound. The harness
body is record-identical. All 37,636 path decisions (5,590 true) and 24
boundary outcomes match per mode. The 12 rejected shapes and the checked
images are byte-identical. For example, raw 4294967303 becomes 7 trips
and raw 2147483648 becomes zero trips after stock normalization.

The independent review caught a gap in the preliminary guard: a switch
initializer can create a same-spelling local in its default arm, take
its address, and leave the outer declaration reusing that slot. The
stock witness observes the outer 9 through the escaped pointer, and the
preliminary gate admitted it (same output, different binary). The final
guard rejects that initializer shape and the exact witness keeps stock
bytes. This is refusal evidence, not a claimed miscompile in the old
compiler.
