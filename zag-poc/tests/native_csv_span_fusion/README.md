# Canonical CSV directly from validated source spans

Research fixture; no compiler, provider, or CLI defaults changed. In one
ordinary strict 2026 executable, the stock mode calls the unchanged pinned
`std/csv.syl` bounded parser and canonical encoder. The comparison mode is
a closed, private caller that only observes parse success, encode success
and committed bytes. It validates the original input and builds that output
directly without materializing a table or any decoded field.

* Unquoted fields carry their raw span; validation excludes quote and stops
  before comma, CR and LF.
* Quoted fields still check the *decoded* field bound, escaped pairs, final
  quote, and legal separator. If the value contains no canonical quote
  trigger, emit the span without its two wrapping quotes. Otherwise emit the
  exact raw span including both wrappers. Existing quote pairs are already
  in canonical doubled form. No quote-to-value decoding, value classification
  pass, or re-escaping is needed.
* The private output writer emits canonical row separators only at the first
  accepted cell of another row. The original final-comma empty cell and blank
  line behavior are retained, including the existing non-injectivity of a
  final one-empty-cell row. The output cap settles emission, not input
  validation. Either validation or emission failure publishes an empty
  result, and the separate parse status remains accurate.
* For 192 entirely quoted 64-byte plain cells the same 12,479 LF output
  bytes are produced without retaining 192 decoded field buffers or walking
  12,288 decoded bytes to decide quoting. For 192 escaped fields, the
  validated raw encoded spans need neither separate decoded payload buffers
  nor a rebuilt escaping pass. These are source-shape observations, not
  measured allocator events, memory use, retired instructions, or speed.

## Limits

There is no general compiler recognition, proof of alias/lifetime, or
behavioral guarantee for arbitrary calls. Input is retained and never
mutated, and the intermediate table is not escaped, inspected even when
absent or malformed, edited, or returned. The original parser may have
built a partial table and may continue scanning a row beyond the first
cell before a row-cap rejection; the fixture observes only its collapsed
parse success bit, not partial rows, allocation behavior, error identity
within the parser, or internal work on already invalid input. Speculative
output is private and released on failure. Allocation failure, resource
observers and different checked modules are outside scope; admission for
those requires an explicit workspace proof or legacy behavior. Output still
uses a growable ArrayList; eliminate work claimed only for the table and
field staging, not for output construction. The control is ordinary stock
Sylor compiled with the old pinned seed, not an optimized GCC comparison.

## Verified without timing

The same ordinary ELF ran 828 exact stock/fused pairs (including 259
exhaustively generated short byte strings under two cap profiles) and two
additional diagnostic executions. Every result matches the existing
independent decoded-table byte oracle in success bits, length and payload.
Cases include NUL and FF, real CSV quote/line-edge examples, LF/CRLF,
malformed input, tight parse and output caps, empty input/row/tail,
wholly gratuitous quotes and always-escaped rows.

At output cap 1, input `abc,"late"x` must be parse fail/encode fail even
after the first field exceeds the output cap. The near twin
`abc,"late",z` must be parse success/encode fail after parsing all three
fields. Both diagnostics observe the latched private cap with zero
published bytes. The second falsifies treating the output cap as parser
failure; the first falsifies treating it as parse success.

## Replay from this directory

```sh
python3 -B build.py "$PINNED_ZAG_POC" "$NEW_EXTERNAL_WORK" --cpu 8
python3 -B verify.py "$PINNED_ZAG_POC" "$NEW_EXTERNAL_WORK" --cpu 8 > replay.json
cmp evidence.json replay.json
```

The pin is Sylor b287e04fe118595f577f877fae29f70bb87a8133, ordinary checked-in
Linux x86-64 seed; the runner binds exact provider, list, runtime and
manifest bytes. Pick an allowed CPU as needed. The external output directory
must not exist. No executable or transient fixture data is checked in.
