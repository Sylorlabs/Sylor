# Bind one config demand to a closed ordinary source caller

Follow-up to `15c6e83feb8e50c07ebf3b1c356c03ef5b3845a7`, retaining the
actual pinned `std/config_flat.syl` provider. This is an off-by-default
research source checker/rewriter, not an AST inference system, a compiler
change, a capacity adjustment, or a performance claim.

The input is an ordinary Sylor caller which allocates a
`make[ConfigFlatEntry](128)` table, eagerly acquires one argv query before
parsing, performs the complete bound parser, finds only on success using
the exact same private table and result count, reports only the six observed
fields, and frees before the caller destroys the input. The separate contract
names that closed scope. The checker independently compares the entire
caller token stream against its pinned family spec and binds the exact
relative imports and retained provider, allocator and runtime bytes.
Whitespace and line comments can change. Any other declaration, import
alias, call or observation is outside the current family. Binding is
closed-source syntax and byte provenance, not a claim that a raw source span,
name or origin ID alone resolves a callee for arbitrary native builds.

The replacement derives a parser variant from the retained original body,
leaves all error branches in the same order, removes stores to each record's
value and line, and tentatively captures one exact borrowed slice. It reports
that slice only after complete success. `config_flat_find` is absent from the
transformed caller. Both paths fall through the same result reporter.

## Why the exact scope matters

* **First-error precedence:** null/invalid capacity precedes input-size limit.
  For each chronologically scanned eligible line, invalid syntax or bytes
  precede duplicate-key detection, and duplicate precedes capacity. The
  chronological key prefix is unchanged and still provides all required
  duplicate comparisons. The selected value stays private even when
  a later line fails. Missing and successfully found empty remain distinct.
* **Effects and lifetimes:** the argv query is already obtained before
  parsing, and both it and the input bytes remain valid through reporting.
  A pure bounded query comparison can occur before the eventual failure;
  an effectful/lazy query cannot be moved. This exact caller has no hooks,
  separate alias, input write, allocator probe, other lookup, table prefix
  observer or borrowed-value escape. Workspace ownership and full size
  remain exactly as before: same allocator call, `ConfigFlatEntry` stride,
  capacity, pointer and free are used. No type-punning or uint64 word alias.
* **Refusal:** return exact input bytes on any unbound closure/shape or
  opt-out. The verifier also proves a forged consumer position cannot render.
  In particular, a failing parse may have written earlier table slots; a
  caller that reads them on failure cannot use this shortened path. The actual
  existing multi-query service test also returned byte-identical stock
  source (the restricted scanner refused its syntax, not inferred demand).

## Evidence

`verification.json` records one ordinary same-image native build with the
stock caller and selected caller executed in two modes. Native invocation
used the stock checked-in b287e04 Linux x86-64 seed on pinned 2026 source
with `--strict --no-cache --no-zagd --no-analyze`; no compiler bootstrap.
The binary tests the formatted, source-bound variant. 82 subprocesses across
41 inputs matched the independent literal-status and exact-byte oracle,
including raw byte values, found-empty vs missing, all precedence collisions,
late malformed/duplicate/capacity after hit, and allocation/capacity bounds.
There are 29 exact-source refusals/opt-outs plus an independently rejected
forged certificate. The uncompiled mutation samples test *admission* only;
they are not claims about their native behavior.

Unlike the previous config trial, this step does not reduce the allocation
size or stride. It removes only proven-dead record stores and replaces the
late query scan with a candidate captured during the same validating pass.
It does not reduce duplicate checks, and a result may be tentatively compared
on an eventual rejection. There was no timing, machine instruction count or
runtime memory measurement, and no rollout.

```sh
python3 -B verify.py /path/to/pinned-zag-poc /new/external/work --cpu 2
# Add --proof-only to exercise retention/admission with no compilation.
```

The compiled verifier writes only the retained module closure to the scratch
tree, rechecks those bytes, and invokes the pinned seed there using explicit
relative imports. Calling the raw detector with provided module byte maps
does not verify that some unrelated compiler invocation resolves those same
paths. Generated test binaries and temporary config input are not included.
