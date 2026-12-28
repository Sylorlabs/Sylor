# Keep aggregate stack-slot evidence while emitting the call

The previous direct-access audit only covered the cheap functions, about
10% of pre-scan time. For aggregate calls, the compiler knows the span at
allocation time, before the address becomes a register value. This focused
shadow experiment carries that fact through the existing direct-call path,
without changing emitted code or the final stack size.

- For exact normalized-type argument copies on the observed non-dynamic
  direct path, derive capacity from the allocator's before/after word
  count and displacement. Independently read the actual contiguous
  source-load/destination-store pairs out of the emitted instruction
  span, confirm its address is formed, and compare its copied width to
  the resolved formal parameter layout. The copy sequence validates
  offsets, not source pointer provenance or later arbitrary callee uses.
- For an aggregate result on that direct path, check that the allocation
  supplies the R10 address immediately before the actual call. Join its
  capacity by native target label to the declared byte extent recorded
  separately when lowering the callee. For ordinary aggregate-value return
  copies, also read and join the actual saved-pointer load and indirect
  store sequence. Success is not a whole-body proof. Literal materialization,
  optional/error returns, unknown/external targets, and other indirect
  writes do not gain a certificate here.
- These probes do not establish register-allocation, SysV call alignment,
  slot lifetime, or complete access coverage. The original scan remains
  in place. The scratch diagnostic emits binary stderr records and is not
  intended for deployment.

## Reproduction

From repository root, apply `agg-slot.patch` using `git apply --unidiff-zero`
and copy `agg_slot_shadow.zag` from this directory into
`zag-poc/selfhost/native/`. Compile
`selfhost/native/peephole_source_probe.zag` with the pinned checked-in seed
before and after the patch, using `--no-analyze --no-foreground-cache --no-zagd`.
Run `agg_slot_trial.py BASE CANDIDATE --cpu 1 --csv results.csv` from the
Zag project. Run `agg_slot_controls.zag` with the same seed and flags.
Controls reject undersized capacity, a different expected width, a hole
in a copy, and reading the wrong saved pointer; a synthetic sret join also
checks a deliberately short allocation, wrong label, and short return copy.
No intentionally invalid machine instruction sequence is executed.

## Result

| Compiler source | Argument-copy matches | Caller result slots joined to callee layout | Emitted indirect value-return copy matches | Raw/canonical type-width differences |
| --- | ---: | ---: | ---: | ---: |
| Parser / encoder | 1847 | 1097 | 404 | 444 |
| Pixel backend | 1899 | 1118 | 405 | 468 |

All nine emitted ELF artifacts match baseline byte for byte. Seven executing
fixtures met expected stdout/exit status; the native negative control and
the separate join controls passed. The first diagnostic used raw spelling
to compute the formal width and refused 444 parser/encoder copies:
each had a 24-byte emitted and reserved span versus an 8-byte fallback
query. Examples resolve to `ArrayList[*Node]` and `ArrayList[[]u8]` parameters.
The struct classifier expects expanded concrete names, while formal AST
spelling may still be generic. Normalizing the formal at the query boundary
resolved all observed disagreements; no compiler output or production
behavior changed. Record kind 5 preserves these discrepancies (formal is
canonical; actual is the raw query, not the emitted copy width). For kind 2,
the sret target's independent width is the kind 3 record with the same
label; kind 4 is the observed simple returned-value copy only.

Diagnostic driver SHA-256:
`b7405bac9bb5066b86441bb66d64cfd1d6db2c864a408d5695cf3c438b79e4d2`.
Native control:
`11efbbad10cbbddd70f3e1854c595ff0b6052d29aa207e781c24dc39d5e16f06`.
This is evidence on the focused Linux x86-64 path, not a timing claim.
The next blocker is named-slot reuse: allocation code refreshes type/byref
on a name match while retaining its displacement. A frame-wide bound
cannot certify the lifetime and extent of that reused slot. Track reserved
extent and storage kind per binding, independently of the current type.
