# Preparing the native compiler input

These changes affect shared parsing, operator preparation, duplicate checks
and advisory publication. The measurements below cover Apple Silicon.
The typed checker, analyzer, runtime, machine backend and foreground cache
selection and validation rules are unchanged.

## How the work is reduced

### One token stream when both inputs are identical

The strict syntax path can lex the same bytes twice. The concrete syntax
tree (CST) needs token spans. The recursive-descent parser needs full
tokens. Both use the same lexer after masking, but their masks can differ
with Script comments, interpolation or parsing of rewritten source.

For a non-Script input with no possible interpolation opener at any byte,
the two masks copy every byte verbatim. The parser retains the CST lexer
array only in this case. A possible opener, even in trivia, declines reuse.
The original UTF-8 checks, normalization, CST reconstruction and projection
validation still run. The lexer always supplies an EOF token, including on
empty input, so zero retained tokens select ordinary parser lexing.
Token values reference separate source or literal storage. CST entries
and merged node origins copy numeric spans. The temporary token array,
projection and CST arrays can consequently be released after parsing each
module without invalidating names, source bytes or projected origins.

The cursor compares kinds directly. The existing diagnostic code mapping
is injective over enum variants and remains unchanged. For an exact
identity projection and a positive-width AST span within it, the parser
also tries the first token index as a CST hint. The validator establishes
sorted disjoint CST spans. A CST token beginning at that same byte and
ending later is the unique token that both the line lookup and overlap
lookup would find. The reported line and column come from that CST token.
Every failed condition falls back to the original binary searches. Synthetic
interpolation remains inexact on either path.

### Declaration work

The only effect of operator preparation on a program is replacement of a
binary expression by a call. The existing resolver requires a function name
starting with `__op_` for every such replacement. One scan over the merged
declarations, including imports and forward declarations, proves when no
rewrite is possible. Otherwise the original traversal and lookup run before
arity and effect checking. This removes repeated whole-program searches
on programs without operator contracts. Programs with a candidate still
pay the existing search cost.

Duplicate checks previously scanned every earlier distinct declaration.
Two per-compilation string maps now track the function state and type
membership separately. Every update occurs in source order using full
name equality. Empty history accepts any declaration. Externs accept only
externs. A forward accepts a forward or definition. A definition accepts
only forwards. An error leaves the previous state unchanged. Repeated
struct, enum and union names share one type namespace. This reproduces the
old state after each declaration, including after errors. Expected work
is linear in name bytes and declarations under ordinary hashing. Collision
chains can still degrade that cost, and never determine diagnostic order.

### Proving the byte ceiling

The foreground publisher has always emitted an incomplete record when the
serialized manifest exceeds 8,388,608 bytes. In the measured compiler input
the compact body alone occupied 8,922,664 bytes. Constructing it involved
canonical AST JSON for thousands of functions and multiple copies of
millions of bytes that the publisher then discarded.

The publisher now tries a size proof for merged sources of at least 2 MiB
with at least 2,048 declarations. These two cutoffs limit the cost of trying
the proof. Neither can authorize the incomplete record. There is one
decisive test, a strict lower bound greater than 8,388,608. Equality and
every inconclusive result still build the entire selected manifest and
test its actual size. The full/compact selection threshold is unchanged.

The proof counts disjoint, mandatory rows of the current wire format.

* Each function contributes its declaration and fact rows. A decimal value
  has at least one digit. Each identity therefore requires at least five
  bytes for three fields and two commas.
* Known origins use the same resolver path projection, safety predicates
  and declaration lookup as the writer. A valid declaration contributes
  the module edge, declaration node and code generation region. A structure
  additionally has a layout node. Each safe field, parameter or return type
  contributes its type edge and any resolved layout edge.
* The writer and counter share one call visitor in the original traversal
  order. Each nonempty callee contributes one raw call row. Only a safe,
  resolved pair adds a graph row. The classifier chooses the same declared
  or runtime prefix for counting and writing. Unknown names and separator
  bytes receive no credit for a graph row.
* The count omits all headers, public records, extra decimal digits, module
  lines, imports, resource rows and the final checksum. Each omitted length
  is nonnegative. Counts use i64 and stop past the ceiling. At each step
  only a bounded number of i32-length slices can be added before testing
  the ceiling again.

If any mandatory wire row changes, update its lower bound and rerun the
independent serialization tests. The proof never supplies a graph or a
cache key. It can only select the same existing incomplete record. That
record still carries the original source identity and checksum and still
fails eligibility for machine-code reuse. The publisher still writes the
temporary record, renames it and writes the ready marker.

When the ordinary record is needed, call rows and large transfers between
distinct byte lists use the existing Sylor runtime copy. At capacity the
writer invokes the original single-byte push. Otherwise it copies the
smaller of remaining source length and available destination space. Each
step appends the same prefix and preserves the original growth points.
Only initialized, disjoint ranges are used. The decoder and all identity
algorithms are untouched.

## Reproduction

Build both native compilers from the same seed and matching snapshots,
with the preparation patch applied only to the second. The normal gate
also works without BASE_ZNC and then omits old/new comparisons.

```sh
export BASE_ZNC=/path/to/original
export ZNC=/path/to/patched
bash tests/run_prepare.sh
PREPARE_SOURCE=/path/to/original/zag-poc bash tests/prepare/measure.sh
```

The gate uses a private copy, an empty compiler tool path and a per-process
CPU limit. It checks source origins, strict and masked lexing, Script,
malformed input, API changes, operator dispatch, duplicate order including
a pair of colliding keys, hot layout, debug and disabled optimization.
It requires a reported foreground cache hit with zero lowering calls and
a reported miss with one lowering call on an equal-length imported edit.
Rollback must recover the same bytes. When a baseline is supplied, signed
programs, emitted records, results and both diagnostic streams are compared.
The byte-list probe compares both capacity and contents with ordinary
single-byte appends across 22,270 combinations of initial capacity,
prefix length and copy length, plus a complete 512-byte copy.

The independent probe constructs an unbounded compact record on both sides
of the reader limit. In three inputs with 2,050 declarations, seven calls
per repeated function and varied identifier widths, the sizes were as
follows. The last lower bound is a prefix count because the proof stops
once it suffices.

| Case | Mandatory bytes | Serialized bytes | Publication |
| --- | ---: | ---: | --- |
| Fits | 8,023,048 | 8,143,920 | Complete |
| Inconclusive | 8,301,600 | 8,422,645 | Incomplete after serialization |
| Proved oversized | 8,389,056 | 8,701,002 | Incomplete from the proof |

## Measurements on one Apple M5

The two compiler executables were built from matching snapshots with the
same native seed. Both then compiled the **same unchanged original** compiler
source. The measurement script copies that source once, runs one warm-up
pair and five alternating pairs as fresh processes with foreground reuse
disabled, and compares the signed executable and semantic record after
every build. Both sides run default Archimedes, phase reporting, no daemon
and no optional analyzer. The compiler receives an empty tool path.
Darwin `/usr/bin/time -lp` supplies wall time, instructions retired and
maximum resident size. Phase timings come from the native compiler.
The patched compiler also reproduced its own signed binary in two
successive self-builds.

| Median across five runs | Before | After |
| --- | ---: | ---: |
| Complete build | 11.62 s | 9.25 s |
| Instructions retired | 186,463,347,052 | 149,084,572,376 |
| Maximum resident bytes | 837,222,400 | 563,560,448 |
| Parsing | 1,314 ms | 727 ms |
| Operator preparation plus arity | 452 ms | 50 ms |
| Duplicates | 114 ms | 3 ms |
| Publication | 1,015 ms | 62 ms |
| Four phases together | 3,207 ms | 845 ms |
| Parsing plus entire frontend | 7,055 ms | 4,438 ms |

Combined rows are medians of per-run sums. The frontend already includes
arity, duplicate and publication timings. Build times ranged from 10.62
to 11.81 seconds before and 8.15 to 10.94 seconds after. Timings are local
observations, sensitive to host load. The signed output was 12,037,376
bytes and the incomplete semantic record was 239 bytes, identical between
compilers. The patched compiler itself grew from 12,037,376 to 12,053,888
bytes, an increase of 16,512 bytes including alignment and signing. Its
reported text grew from 11,359,440 to 11,367,388 bytes. Reported data fell
from 635,725 to 635,536 bytes.

A proof attempt adds a second traversal when it is inconclusive. Separate
single-run checks using phase reporting on the three generated cases above
observed publication times of 490 to 327 ms, 575 to 412 ms and 493 to 52
ms respectively, in table order. The writer batches independent byte ranges
even when the whole record must be built. These samples do not establish
a speedup for every source distribution or compiler target.
