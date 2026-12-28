# Parser token projection and enum equality: isolated same-image trial design

**Baseline evidence only. No new compiler or frontend built, no timing, no
candidate/default claim.** Run the existing-binary reader without compiling:

```sh
python3 baseline_machine.py /pinned/b287e04/zag-poc
```

`baseline-machine.json` preserves the actual observations and exact source
and seed pins. The checked-in seed is a historical native executable,
not proof every newer source in its surrounding checkout was compiled into it.

## Machine result and two independent wastes

| Observed path in existing seed | Code addresses and proof |
| --- | --- |
| `at_k` conversion of actual token | `0x46822a → cur_code 0x468185 → tk_code 0x43a628` via `0x4681cf` |
| `at_k` conversion of comparison operand | Second call `0x46823d → tk_code 0x43a628`, then equality at `0x468246` |
| `cur_code` consumes only token kind | Calls `cur 0x468022` at `0x4681b9`, reads qword at result offset 0 |
| `cur` calls generic getter | Copies three list header fields into argument snapshot, passes token sret buffer, calls `0xb9c184` at `0x4680b8` |
| `get[Token]` and `cur` aggregate result | 56-byte stride; getter copies qwords at offsets 0..48 into its result; `cur` copies the same seven words again into the caller result |
| Independent diagnostic anchor | Near `adv 0x468373`, same `cur`/`tk_code` targets and exact E0001 EOF string address before exit |
| `tk_code` implementation | 47 branch comparisons over named ordinals; exactly the source-defined (nontrivial) stable codes |

A first switch value of `Tk.Str` also has two calls at
`0x443410/0x443423`, but that commits classification result 3
(`script_syntax`), not the interpolation restore loop's `t.val`
write. Four distinct interpolation diagnostics from current source,
including E0020, are absent from the inspected seed. Do not claim
that `script_interpolation_parse.syl:119`'s compiler output has been
identified. Its source is an independent equality-only candidate for
a later, matching emitted artifact. Keep it out of the first 2×2 so
an interpolation benefit cannot masquerade as an `at_k` result.
The baseline records emitted operations, not retired instructions,
profile frequency, wall time, or any throughput gain.

## Admission and stability proof

The checked enum declaration and source `tk_code` switch have exactly 47
named variants, 47 distinct mapped codes, and exact mapping agreement
with all 47 branches found in the seed. Thus the equivalence
`tk_code(x)==tk_code(y) iff x==y` is exact on all 2,209 valid named
pairs. This proves **equality**, not ordering, stable-code values or
reinterpretation of storage. Keep `tk_code` itself, diagnostics,
stable node IDs, lexer/token ordinals, start/end offsets, and string
restoration bytes unchanged. `Tk.KwFn` raw ordinal is not its stable
code. The old binary's unmatched fallthrough returns zero; modeling
an out-of-domain ordinal 47 versus valid EOF therefore shows
old-equal/direct-not-equal. It must not silently enter the equality
candidate, and no fabricated invalid storage was executed for this check.

For first admission, bind the exact pinned parser/lexer closure and
known parser-owned cursor, lexically safe named `Tk` comparison
operand, and verified x86-64 Token stride/alignment/kind load through
the existing typed field path; refuse custom/external parser storage,
foreign enum casts, imported arbitrary token lists, address aliases
observing a temporary, and unknown owner/layout. The observed dynamic
`at_k(p,kind)` form occurs inside `annotated_decl_is`; its pinned
callers supply named enum variants. `lex` appends one legal EOF
sentinel with absolute end range; `parser_lex` only restores string
`val` bytes, and the interpolation nested parser re-lexes a slice
at index 0 then adjusts positions, not token kind. `fmt_scan_file`
constructs its separate parser with the same lexer and must have
its mode field explicitly set, even if ordinary fallback is chosen.
`annotated_decl_is` saves and restores cursor; never cache kind
across those writes. `adv` retains exact old EOF observation/error
and advancement and is not a target of either factor. For forced
tests of an absent proof (untrusted owner, raw/invalid variant, or
unchecked location), assert legacy/refusal before attempting any
new memory operation; do not intentionally read out of bounds.

## Same-image 2×2 design

Use one pristine runtime parser executable with one equal-length argv mode,
and a second instrumented correctness companion. Neither needs a new
whole compiler build. An ordinary 2026 focused frontend can carry the
two settings from root mode parsing through caller-owned resolve/load
state into `Parser`. Preserve all normal parser entry APIs as old-mode
wrappers. Explicitly initialize mode in every constructor; a by-value
nested parser copies mode before replacing lexer input. This avoids a
new root global and a legacy seed edition-2027 build detour. The requisite
functions for mode propagation and instrumentation have not been built.

One internal wrapper selects exactly one producer at the call site
before comparing its result. Phase E always receives the same typed
`Tk`; phase P always reads the current index exactly once.

| Flag \(P,E\) | Producer | Comparison |
| --- | --- | --- |
| `00` | Full legacy `cur(p)` result, select `.kind` | `tk_code(got)==tk_code(k)` |
| `10` | `p.*.toks.data[p.*.i].kind` checked as the same typed field | Same two `tk_code` calls |
| `01` | Full legacy `cur(p)` result, select `.kind` | Direct equality on admitted `Tk` values |
| `11` | Same direct field producer as `10` | Same direct equality as `01` |

Use a narrow function or join for P, then a separate E branch; do
not call the full producer before deciding P. Keep an exact
`legacy_at_k` fallback for unknown graphs. In the controlled
wrapper, base may thread the value through a different helper
than stock `cur_code`; treat `00` as a common-scaffold comparator,
not byte-identical to the stock seed. Shared value evaluation and
ABI staging may shift as each factor is selected. Verify actual
disassembly, not assumptions: P0 must still issue full `cur` and
P1 must not materialize the Token or call `get[Token]`; E0 must
retain both conversions and E1 dispatch no converter on admitted
pairs. Both value paths must produce the same token field at the
same current index. Attestation verifies and reports preservation
of the absolute mapping outside the affected comparison.

All four flags share live code addresses/layout/argc/argv lengths and
input paths. Add equal-width aliases `20` and `21` both selecting
`00` as A/A noise/bias witnesses. A diagnostic binary may count
P/E branch visits and output ordered validation traces, but no
diagnostic counters or tracing in the shared timed binary.
Measure the paired conditional effects `10−00`, `11−01`,
`01−00`, `11−10`, and interaction
`11−10−01+00` against common balanced randomized block positions.
Include absolute wall and user CPU, run-order strata and empty/small
A/A deltas; use no timing claim when an effect is indistinguishable
from protected noise/asymmetry. No need to run a large campaign to
observe machine-path viability. Do not reuse past parser mode timing
as this experiment's result.

## Correctness first, then one measurement in a later pass

- Reuse recovered `tests/node_code_tag/oracle` materializers and
  independent full ordered-origin checks (parser, encoder, x86,
  optimizer, qualified repeated import, variants/embeds and empty).
  Require exact declaration, module, import, resource and origin
  order/values, output witnesses, and the standard mode counters.
  Earlier 70,932 rows were a separate node test, not already a
  token trial. Preserve both output bytes and trace/digest
  representations where applicable.
- Include comment-only and zero-length input, trailing comments
  with/without newline, last valid punctuation at EOF, truncated
  declaration (the existing E0001/respective parse diagnostic),
  malformed import/annotation/delimiter, string restore with
  apostrophe/quoted nested holes, escaped braces and UTF-8, an
  empty/malformed interpolation and formatter parity. Compare
  exit status, exact stdout/stderr (same input path) and full valid
  origins; malformed inputs cannot pass on a checksum alone.
- Verify shared-machine arms, ordered event tuples, diagnostics and
  valid `Tk` witnesses first. Keep producer/equality results distinct,
  report only when worthwhile; no default, whole-compiler or C++
  runtime claim from this experiment. A later separate
  `parser_lex` restore loop trial must pin its actual emitted
  compiler image and assert exact restoration and ranges, not borrow
  the distinct `script_syntax` machine evidence.
