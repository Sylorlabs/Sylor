# Carry one compact-CST token witness into two actual parser consumers

At the exact Sylor b287e04 parser source pin, parser_source_line_col
and parser_cst_overlaps each binary-search the same compact CST token
sequence for the first token whose byte_end is strictly greater than
the same projected_start. The first search resolves location, the
second applies the half-open-overlap test before parser_mark's exact
provenance bit. Nothing in between mutates that sequence. Consume both
observations from the same first lookup and already-loaded token. This
carries a local scalar overlap witness, **not** a table cache or interval
index, startup scan, token sort, hash scheme, or inferred AST rewrite.

The candidate keeps the other binary search unchanged: it finds the first
possibly overlapping origin segment, scans local segments, trims inexact
ranges, and falls back exactly to the original projected byte positions.
Gap locations still use the next token's line and base column; locations
after the final token default to the last token's line and base column;
empty CST defaults to line/column 1. A token contributes overlap only when
byte_start < end AND byte_end > start, which does not imply the queried
start lies within that token. The seam source preserves the downstream
short-circuit, but that full AST caller is not part of the native test.

## What ran

One strict 2026 x86-64 ELF compiled by the pinned ordinary historical seed
with the actual unchanged script_syntax_normalize_with_origins and lexer,
plus narrowly extracted bodies of both parser consumers, before and after
the local result-shape change. A small probe struct supplies only their
three original inputs. Generated queries follow the real normalized tokens
(nonempty spans, zero-width positions and one post-EOF sentinel). These
are **not** actual parser_mark/AST query counts.

* 137,786 native before/after projected tuples (start, end, line, column,
  projection-exact, overlap) matched, with independent token-interval
  witnesses and exact order. Actual source texts include the parser, x86
  encoder, ARM ISA and ARM optimizer; fixtures include compact Script,
  Unicode CRLF, shifted positions, edited type spelling and invalid NUL.
* The baseline visits 4,008,206 compact-token binary-search midpoints;
  the candidate's one search visits 2,004,103. Counters come from the
  executed extracted search bodies with identical queries, not measured
  instructions or time. Both versions execute inside the comparison
  fixture. No additional index is built. Comment-only input has no CST
  tokens and the post-EOF query performs zero midpoint steps. Invalid NUL
  does not reach the queries.
* Emitted CST token IDs are checked independently against the original
  source bytes and positions. Same-width i32→u32 keeps measured token
  positions/kinds but changes the corresponding IDs. This is **token
  provenance**, not full AST NodeOrigin identity.
* The independent boundary model checks 294,516 combinations including
  gaps, EOF, empty input and tied endpoints. It falsifies inclusive-end
  handling and a stale witness carried across changed compact token tables.

The richer ordinary-seed observer that would emit full native AST origins
did not build (native: field access on non-struct value in its main; one
revision also reported a legacy aggregate initializer failure). These
receipts are preserved separately. The successful fallback is **exact
helper/native normalizer extraction** only. It does not claim that a
changed full parser emits identical AST origins or that any part of the
shipping compiler now builds or runs faster. Struct passing/storage and
instrumentation overhead were not timed.

## Reproduce without changing a checkout

~~~sh
python3 -B extract_build.py "$PINNED_ZAG_POC" "$NEW_EXTERNAL_WORK" --cpu 2
python3 -B extract_verify.py "$PINNED_ZAG_POC" "$NEW_EXTERNAL_WORK" --cpu 2 > replay.json
cmp evidence.json replay.json
~~~

PINNED_ZAG_POC is a clean checkout at b287e04 with its exact checked-in
Linux x86-64 seed. Both front-end excerpts and pinned normalizer files
are staged in the new work directory. Native build, generated copies,
fixtures and binaries are not checked into this package.
