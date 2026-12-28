# Same-binary layout reuse trial on renamed Sylor

This opt-in experiment ports the [historical layout candidate](../layout_prefix_lean/README.md)
to renamed-main snapshot `b287e04fe118595f577f877fae29f70bb87a8133`.
It is a focused checked x86-64 driver, not a full compiler bootstrap,
release claim, current live-main claim, or comparison against C++.
Both arms launch the same executable and use mode `base` or `memo`.
The candidate leaves ordinary default wrappers off and is selectable
only in this standalone focused probe. Direct ZIR does not create
the AST context and is unaffected.

The port records the first exact struct ordinal from the existing ordered
declaration walk, after generic expansion, rather than using the boolean
lookup result as identity. Field lookup stays raw and first-match;
the existing size code normalizes type spellings in the same places.
A compile-local prefix can grow when demanded; nested queries cannot
invalidate an index or stale arm by reallocating storage. No active
value is published across an ambiguous child. Templates with unresolved
parameters, C, packed, union/interface and unknown layout publications
are excluded. Empty layout behavior and final requested alignment keep
the legacy rules. This does not profile cache hit counts.

## Reproduce

Supply the pinned Git checkout and the [unaltered focused x86 stock driver](../compiler_workload_probe/SYLOR-SOURCE-ROUTES.md).
The harness makes an external archive and builds one instrument-free toggle
driver; the stock executable is independently used to check expected ELFs.

    bash tests/layout_main_toggle/run.sh /path/to/renamed-main-git /tmp/sylor-layout-toggle /path/to/stock-source-driver 2 3

The build script pins base and source provenance, then checks raw-byte
ELF parity for stock/off/on, layouts past the initial backing capacity,
different ordinal layouts, child/tail alignment, generic aliases,
representation fallback, the direct ZIR route, and missing diagnostics.
The by-value cycle exercise only tries the candidate non-default branch;
its error is not implied to match the old unsupported case. C/packed
under this focused v1 route is a defense-in-depth backend check, not a
new standard CLI language-support claim.

Run paired timing separately on the **pristine** pinned checkout (not
the patched archive), after the native checks above:

    python3 -B tests/layout_main_toggle/measure.py /tmp/sylor-layout-toggle/layout-toggle-driver --root /path/to/pristine-b287e04/zag-poc --out /tmp/sylor-layout-pairs --cpu 2

Toggle driver SHA-256:
`bc69fa875be1f00520a761c33998cfee6794070f3bd9e12a7c435861ab0142cf`.

## Results and decision

Xeon Platinum 8573C CPU 2, balanced paired serial processes. Every timed
compile (1,048) and preflight used exact compile route, stock ELF digest
and downstream-native output. The AArch64 encoder test is an x86-host
program checking emitted ARM bytes, not ARM execution. The four-pair
optimizer holdout uses distinct optimization code but shares AArch64
instruction definitions with the encoder.

| Workload | Wall baseline → memo medians | Paired wall change | Wins |
| --- | ---: | ---: | ---: |
| Parser | 10.282 → 8.123 s | −22.60% | 4/4 |
| AArch64 encoder | 2.038 → 1.909 s | −4.59% | 2/4 |
| AArch64 optimizer holdout | 1.490 → 1.193 s | −18.26% | 4/4 |
| Aggregate ABI, 16-process blocks | 488.0 → 397.8 ms | −18.51% | 16/16 |
| C/packed fallback, 16-process blocks | 56.4 → 60.3 ms | +0.89% | 8/16 |

Ratios are paired medians, distinct from the ratio of printed absolute
median times. Total CPU fell 22.61% parser and 18.16% optimizer; parser
peak RSS fell from 185,712 to 161,162 KiB. Encoder was inconclusive and
had one paired regression of about 11%. C/packed's descriptive
upper ratio was 1.0616, above the experiment's already permissive 1.05
screening bound. This is not a pass for the actual no-regression rule.
**Keep defaults unchanged.** Do not infer a universal win or tune the
screening bound to make this data pass.

See [paired blocks](blocks.csv), [per-process data](process.csv.gz), and
[untimed native controls](controls.txt).
