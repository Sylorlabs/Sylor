# Reuse exact source origins during Sylor ZIR construction

The stock source ledger is an append log scanned backwards for each
lookup. The experimental on-demand projection sorts only pointer keys
and original ordinals. Equal pointers are ordered newest first. The
original ledger still owns the actual spans, provenance and stable IDs;
pointers are not serialized, and the projection dies when construction
finishes. It is never used across dumps, mutated ledgers, or compiler
runs. Independent source-policy checking retains the stock lookup.

```sh
bash replay.sh /path/to/Sylor /path/to/pinned/Sylor/zag-poc/znc
```

The focused native driver parses **actual compiler files** and imports,
runs the real effect analysis and ZIR builder twice, then checks equality
of every ordered function, operation, type, operand, attribute and
origin with the pinned structural comparison. Duplicate latest wins,
an unknown latest entry still shadows an older valid entry, missing
keys refuse, the verifier outcome is preserved, and the empty ledger
does no sorting or search work. This does not imply the entire input
compiler is built, emitted, or fully covered by this ZIR path.

The optimizer-source workload alone went from 23,464,730 pointer-key
comparisons to 142,047 including setup. The projection additionally
performed 109,005 row writes and used two compact working arrays during
sort. The captured comparison counts are in `observed.txt`; pointer
ordering can change with allocation layout. No timing, peak memory, or
whole-compiler speed claim. The format and default compiler path are
unchanged. The experiment uses only bounded, same-process compiler
ledgers holding live allocation identities.
