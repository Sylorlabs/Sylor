# Compiler-on-compiler layout demand shadow

This is measurement only: the shadow returns the original answers and
does not implement a cache or change compiler defaults. It counts
ordinary aggregate field-prefix work in the pinned, source-built Linux
x86 compiler at `ea97dbe2ab4582625db872f1dddd4dad60ef5bed`. This is the
historical research compiler with the interface count index, not
renamed main, a standard CLI bootstrap, or a generated-program speed
comparison.

From a Git checkout containing that commit, supply an empty external
output directory, the exact indexed baseline driver, and a CPU:

    bash tests/layout_prefix_shadow/run.sh . /tmp/sylor-layout-test /absolute/path/to/lean-driver 2

To rebuild the baseline, archive the same commit into a separate directory
and build `selfhost/native/peephole_source_probe.zag` using the archived
`./znc --no-analyze --no-foreground-cache --no-zagd ... -o DRIVER`.
The baseline driver SHA-256 is checked by the harness. See the [baseline
experiment](../compiler_workload_probe/IFACE-INDEX.md).

Rows use the declaration's actual ordinal after generic expansion, not
a normalized name as identity. Successful ordinary field offsets count
size work for **preceding** fields; field zero counts zero. Ordinary
size walks count each field once per request, including work done by
recursive calls; the nested subset isn't added again. C/packed cases
are excluded. Explicitly aligned structs may contribute ordinary
prefix work, but any candidate must preserve their tail alignment.
Misses are reported separately. The maximum of observed successful
prefix lengths (size demands all fields) is a count-only bound for
one accumulation per reached declaration; it excludes lookups, setup,
memory traffic, normalization and checks. It assumes all legacy
demands remain even if a materialized parent could eliminate some
recursive child demand. It is not net CPU work or elapsed speed.

The ordinary nested witness checks a recursive pointer, nested by-value
structure, an optional payload and late field offsets. C/packed fixture
has no admitted ordinary struct rows; aggregate argument copy follows
the existing exit-42 oracle. The harness checks exact paired ELFs and
the parser/encoder's downstream packed-byte smoke output.

Build provenance: seed SHA-256
`498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef`;
baseline `15a828bac7290c9a628c7549be2d7d78d37a3e2c7c5c04803ee4ac450dc01508`;
shadow `ed21cadec89f9694c3551386f25af668a95cbaa5662c2ef1d1e97020db5d304b`.

## Verified observation

| Source being compiled | Ordinary field steps observed | Sum of demanded prefixes | Distinct declarations |
| :--- | ---: | ---: | ---: |
| Nested control | 15 | 5 | 2 |
| Aggregate-copy control | 469 | 15 | 4 |
| Compiler parser/encoder | 110,550 | 380 | 97 |
| Compiler pixel backend | 111,977 | 393 | 100 |

All five pairs emitted byte-identical ELFs, and the downstream packed
output matched byte for byte. The nested control recorded three genuine
recursive ordinary-size calls. Raw per-declaration observations are in
[layout.csv](layout.csv).

The count warrants a small per-compilation candidate, not a default
change. Next prove against legacy the resolved child sizes and
ordinary field results, including an intentionally wrong late-field
result and a fresh compilation with the same spelling but another
layout. Preserve all misses and special representations. Then measure
the total compiler cost, including table construction and small-input
overhead, before any adoption.
