# Valid range identity — focused native experiment, no default change

Pinned source b287e04fe118595f577f877fae29f70bb87a8133. Source-built
focused AST bridge / actual register allocator, optimizer and ELF writer.
Not ordinary CLI, bootstrap, or Freedom selection. Prior
native_typed_recurrence hash plan fixed in both map arms. Actual exact
27-record helper (full-qword length check, both data pointers loaded,
RCX zeroed) gets only CMP RDI, RSI + JE to existing true return.
All other selected records identical in each of three fixtures.
Valid live ordinary stable initialized slices only. The theorem does not
license volatile, MMIO, concurrent mutation, invalid extents or skipping
observable reads. Preserve same-length test and fallback. No generalized
admission from raw shape alone. No new semantic promise for unchecked
or malformed slices.

Independent source-driven map count model and three Astra 6.2 reviews:
identifier lookup has 63,172 equality calls, 2,748 owner/range-identical
successful calls (first retained borrowed key, duplicates update value),
21,681 / 167,343 byte-pair comparisons avoided; long-key lookup has 2,048
such successes, all 4,655,138 paired byte comparisons avoided. Both
copied-buffer layouts and both insert/grow phases have zero identity
hits. Counts are modeled, not hardware counters. Exact separate buffers
from independent file reads verified distinct nonempty start addresses
and same lengths. Both file reads before clock; only within-layout ratios
are attributable (allocation/cache effects differ BETWEEN layouts).

139,264 exact map lookup outcomes (+8 count checks); 1,050 exact direct
valid slice checks across two binaries, including same base/unequal
length, distinct buffers, overlap, empty, all byte values and mutation
between calls. No malformed pointer or concurrency tests; those are
outside scope. Distinct equal input fallback remains original. Exact
selected stream checked after codegen for three fixtures.

CPU pinned 0, 19 randomized blocks of four case/layouts × 7 arms, 532
measured processes + 28 warmups. GCC 14.2 C17 / C++20 -O3 -march=native
same borrowed-key table/probes, optimized memcmp primary, secondary same
pointer guard. Sylor hash-fixed off/off-repeat/on, integer monotonic
kernel milliseconds after file read; process wall tracked separately.
All five numeric outputs (three result + two time fields) validated
for format/range and exact totals/hits/count on each run.
Long original-buffer lookup median 11→7ms, paired ratio .700
[.545,.833], 17/19; A/A 1.000 [.846,1.111]. Optimized C++ lookup 6ms.
Full map medians 29→26ms vs ordinary optimized C++ 20ms /
identity C++ 19ms; paired full-kernel interval includes 1.
Long copy lookup 11→11ms, ratio 1.000 [.750,1.100]; wall ratio
1.072 [.907,1.219] does not establish protected nonregression.
Identifier lookup and insert around 2ms; no conclusive gain.
No global default under performance-floor policy. Purpose: discriminate
owner proof opportunities from adding generic compare overhead, not
claim novelty of pointer equality.

Astra review falsified expected declaration-hover identity: LSP word_at
borrows original source but parser interpolation masking copies source
every time and only restores string token values, not identifier token
views. Do not count hover as a same-address win without measuring actual
ownership. Bigger next step: immutable original-owner spans and checked
NameId/PathId for compiler alias copies and aggregate-path arena. True-only
same-node within one valid arena can avoid repeated ancestor traversal;
unequal IDs do not imply different field spelling unless canonicality
proved; arena/generation/scope constraints and exact fallback required.
This is a research direction, not implemented.
