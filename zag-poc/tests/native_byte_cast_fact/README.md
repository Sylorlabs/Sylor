# Per-evaluation zero-extension fact at a native byte cast

Focused proof of concept against exact pinned x86 AST-emitter source.
A direct cast may ask its one child evaluation to return a short-lived
physical result fact. Only the ordinary exactly-typed `[]u8` branch
that actually emits zero-extending LOAD8 publishes the inclusive upper
bound 255. The cast skips its own normalization when the result remains
exactly representable. The value stays on the original stack path; there
is no second read, no promise about the human-written type alone, and no
persistent fact attached to a name or scratch slot.

The producer follows the same child evaluation and emits the same
check, trap, load and push. The fact is discharged in one cast; it does
not change how the result is stored in a local, normalize an alias, or
travel across rebinding. Signed i8 casts remain unchanged: 128 and 255
must become -128 and -1. Signed word-pointer narrowing also retains its
normalization. The witness discharges the hard-coded i32 cast shape in
the actual pinned lexer `ch` and parser `index_of` function bodies,
exercising all byte values, EOF sentinel and parser miss. Direct out-of-
range input must still trap with the same message. This tests extracted
upstream helpers, not the whole lexer/parser or a release compiler.

Run `bash replay.sh /path/to/pinned/zag-poc /path/to/evidence.json` on
Linux x86-64. Replay patches only a temporary archive, source-builds one
private toggleable focused compiler driver, and compares both emitted
instruction arrays and exact execution (including unmodified seed CLI
behavior). Raw AST records here are before optimizer/register allocation;
removing seven records does not imply seven retired instructions, or a
timing improvement. No production default or compiler build timing is
claimed.

Recorded result: four positive shapes removed exactly the seven raw
cast records (POP, five normalization records, PUSH) after the unchanged
byte load and push. Signed-byte and word-pointer negatives emitted
byte-identical ELF files with the flag on/off. All six executable outcomes
matched the unmodified seed CLI as well: the out-of-range case still
trapped, and the effectful base/index marker was exactly `base index `
once and in that order. The internal wrapper in this focused compiler is
a prototype interface, not a production compile-time performance design.

### Transfer to the unchanged complete lexer

`replay_lexer.sh <pinned zag-poc> <byte-probe-driver> <captured-driver>
<new evidence.json> <allowed cpu>` reuses the two already built focused
research executables; it does not rebuild a CLI. The first is the retained
temporary `driver` built in this folder's `replay.sh` workflow (the
script normally deletes it, so use the same build commands in a persistent
scratch directory). The second is the `captured-driver` built from
`../native_encode_publication/replay.sh` default route, stored likewise.
Here the second driver uses the exact pipeline from that experiment
(vector stage, register allocation, optimize, peephole) with the encoder
experiment **off**. It receives the raw AST records plus the unchanged
read-only data bytes from the first driver. This is a focused staged
pipeline, not the full CLI authority or optimization dispatch.

The unchanged lexer source is imported and processes five pinned files
plus boundaries and negative lexical examples. The wire serializes
kind, exact value bytes, line, column and both span ends for every token
including EOF. The anchored fixture additionally checks exact spellings
and a decimalized character token against an explicit expected wire.
A separate explicit oracle covers all 256 character-byte values, including
NUL and escaped backslash. The wrapper bounds serializer inputs to 1 MiB.
For ten successful inputs the raw and optimized on/off images exactly
matched the seed CLI lexer wrapper, covering 53,563 ordered tokens.
Both malformed inputs gave identical rc1 and diagnostics with no wire
published. Read-only data is equal on/off. Optimized records fall
6,578→6,573 and code size 34,177→34,148 bytes.

CPU2, AMD EPYC 9V74, two warmups plus 15 randomized on/off/off-repeat
blocks. Only lexing (including allocation) is between clock syscalls;
source I/O, token serialization and byte verification are outside.
All 180 observed timed runs matched the expected full wire. No clear
elapsed win on any real file and no strict tiny non-regression. The
empty case is far shorter than full cases and same-route repeat itself
shifts substantial fractions of the timing. Report this as removal of
redundant instructions, not a performance/default claim.
