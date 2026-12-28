# Caller-owned identity observations (source assessment only)

At b287e04, the original exact-fixture prototype successfully borrowed the
checked list on the pinned 2026 cone. The attempt to broaden admission used
root globals for diagnostic parser marks and validation's sticky write bit.
Checking/building these globals requires the seed's 2027 route. The candidate
attempt exceeded its 220s bound without phase output, so the exact time sink
is not established.

A local parser observation is cheap to thread without changing every caller:
add a report-valued internal path at parse_compilation_unit_dir and pass its
observer to resolve_src and load_module. That strongly connected component
contains all actual import and parser-entry decisions. Preserve the old public
parser wrapper for existing callers. For the operator write, all four
lo_operators / lo_block / lo_stmt / lo_expr methods carry the witness, across
26 pinned direct callsites.

The full type checker is not similarly localized. A direct call-graph walk
of pinned typed.syl (comments/string literals discarded, function labels
recognized at the start of lines) gives 44 methods, 283 calls on paths from
typed_check_program to zt_resolve_callee, zt_expr_type,
zt_script_map_assignment, or zt_expr_body (the four mutation-site owners).
This deliberately overapproximates run-time reachability. Pruning direct
entry edges into zt_check_v2_* at typed_check_program (validate the edition
early-outs per callee) still leaves 12 methods, 97 calls, mainly recursive
expression machinery and the always-active machine/body checks. This is too
large an API threading project for one proof run. Counters are pinned static
source-call occurrences, not timings.

A narrower alternative for the same ordinary cone is **a caller-owned sparse
observation record, not a global epoch**:

1. Reject operator declarations anywhere in the flattened closure, qualified
   aliases/Script modules, unresolved calls, special names, function-typed local
   bindings, casts, indexed access and Script types. Admit only the existing
   guarded direct i32 graph, plain lets and return from the same unit. Bind
   caller-local parser graph observation to the unit rather than relexing.
2. During the single preflight AST traversal record exactly those admitted
   nodes that could reach a write-owning form (ordinary direct call sites):
   original node discriminant and actual callee pointer, exact callee-facing
   bytes/private local signature and original argument/type-argument lists and
   slot pointers. Freeze root decl list pointers and order as before. Retained
   source bytes are immutable, not reloaded during the proof.
3. After common checking compare only those sparse records, not the tree and
   not a digest. Production operator edits require operator metadata; the
   current other typed writes are ScriptMap/interpolation specific, or
   rewrite a locally function-typed callee. Prove those conditions disjoint
   from the preflight cone from exact source. A pinned code change invalidates
   the proof until re-audited. Unsupported scope uses existing behavior,
   never assumes no new mutations. This sketch is unimplemented and there is
   no claim of semantic or cost floor.

If broadening to general ordinary functions, prefer an explicit checker
context or a result separating inferred facts from mutable AST rewrites.
That architecture can make AST-read-only behavior explicit rather than
keeping an ever-growing list of write sites in an experimental guard.
