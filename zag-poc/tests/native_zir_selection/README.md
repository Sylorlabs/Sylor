# Pure-selection ZIR proof gate

The candidate matcher accepts two exact, terminal register-only shapes:
a signed score comparison returning the corresponding independent payload,
and the signed total clamp `max(lo,min(x,hi))`. It requires exact typed
values, origins, alias/ownership metadata, effect-free and complete
functions, exact branch/return shape, and unique condition definitions.
The emitter retains the stock full 64-bit register comparison convention;
it does not assume i32 spelling proves the upper bits are canonical.

Run:

```sh
bash replay.sh /path/to/Sylor /path/to/pinned/Sylor/zag-poc/znc
```

The exact pinned ZIR struct definitions, stripped only of their parser
dependency, drive a compiled schema fixture. This is **not** proof that the
current CLI feeds those structs to the new lowering. The real patched
Sylor optimizer and checked encoder emit an ELF that checks 108 cases
over signed i32 endpoints and middle values, plus four site/whole-word
cases. Six malformed or unsupported model shapes are refused: non-strict
tie behavior, wrong returned axis, parameter and sibling SSA collisions,
incomplete coverage, and nonzero effects.

A separate ordinary-source control strictly checks and runs through the
pinned, unmodified CLI: the exact checked-in `examples/utils.syl` clamp
returns 1 for (3,2,1), whereas the synthesized total clamp returns 2.
The fixture also validates a tied score selecting the right payload and
that an inactive divide-by-zero arm is not executed.

`select_probe.syl` is the heavier attempt to connect the actual typed
frontend and raw ZIR producer directly to the matcher. Compiling that
fixture with the historical seed hit a 125-second cap without an
executable or diagnostics. None of this changes automatic selection
or claims a speed improvement.

The split source replay, `bash replay.sh <checkout> <seed> --source`, does
exercise the real compiler-produced ZIR. It strictly checks the exact
fixture with the stock CLI first, then separately uses the real parser,
effect analysis, origin collection, production verifier and matcher
before the patched encoder. It selected two of eight functions. The
other six included the differently ordered clamp, an inactive trap arm,
and a non-strict score comparison. Its emitted test ELF is byte-identical
to the schema fixture and passed all 112 cases. This is an experimental
driver handoff with fixed input, not an integrated compiler release or
permission to consume externally fabricated ZIR.
