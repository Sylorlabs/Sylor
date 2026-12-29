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
