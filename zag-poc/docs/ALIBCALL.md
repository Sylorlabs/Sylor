# Register loops through replaceable library calls

On macOS arm64 the 2027 backend can carry private scalar state across calls to
a separately linked function. For example, a client can apply a library's
scoring rule repeatedly, with the number of iterations and inputs supplied at
runtime.

```syl
extern fn step(value:i32,factor:i32)i32 @cabi;
fn run(v:i32,factor:i32,i:i32,n:i32)i32 {
    unsafe {
        while(i<n){v=step(v,factor);i=i+1;}
    }
    return v;
}
```

The original symbol, dyld stub and dependency remain in the client. Every
iteration makes a real call. The client has no copy of the scoring rule or
assumption about its purity, identity or stability. The loader can resolve a
compatible replacement at the next launch. This also works inside an exported
library function. Runtime patching of an already loaded image is outside the
scope of this optimization.

## Select a policy

The default `--archimedes-library-loops=auto` enables this transformation
when the checks below pass in balanced or performance mode. To keep the
ordinary call sequence and avoid the extra saved registers in very short
loops, use `--archimedes-library-loops=plain`. The selection is independent
of the recurrence and mathematical shortcut controls. Changing the effective
selection invalidates the foreground cache and requires a restart before a
hot patch. Repeated or malformed settings produce A2710.

## Selection and safety argument

* The normal lowering runs first, including diagnostics. The pass only
  replaces its output after both source and instruction checks succeed. Look
  for `Archimedes calls=dyld-loop` with `--archimedes-report`. The ordinary
  balanced and performance policies enable it. The existing call policy
  excludes off, checked, allocator internals, debugging, sanitizing and hot
  builds. Existing option and linker errors still apply.
* Accept only an uncapped outer loop with a strict signed upper bound, one
  assignment to a distinct local, and a unit increment. The right side is a
  direct imported call or the same local plus that call. The bound is a
  fitting nonnegative literal or a separate signed local no wider than the
  index. Inputs are exact signed i32 or i64 local values or integer literals.
  The return and destination types agree. The unique external declaration
  passes the ordinary scalar C ABI checks, including one to eight register
  arguments. Reject nested expressions, globals, by-reference locals, pending
  cleanups, excess register pressure and unexpected loop forms.
* As in the other private-loop passes, taking a local address uses a move
  from X29 before applying its displacement. Reject any such move in the
  preceding function instructions, including ones unrelated to these slots.
  Reject an enclosing loop and a prefix above 1,024 instructions. Thus no
  pointer to this frame has been published to the callee, including through
  an integer cast. The instruction check also requires the original non-tail
  import ordinal exactly once, the expected argument loads or immediates and
  extensions, and the return projection. Only two expected slot stores and
  the small allowed set of private stack, arithmetic and control operations
  are accepted within 128 instructions. No library body is inspected.
* As with ordinary code generation, the program must respect object
  lifetimes, private storage, and the declared Darwin ABI. A provider can
  update globals, call other functions, perform I/O or return different
  values on successive calls. It must preserve the ABI's callee-saved
  registers and cannot access unexposed slots by forging caller-frame
  addresses. An incompatible replacement has no compatibility guarantee.
* A signed pretest preserves zero trips with no writes or calls. For start
  `s < n`, the actual index at call number `j` starting at zero is `s+j`.
  Incrementing it never overflows because the bound fits. If any argument
  uses the index, X19 carries that index. Otherwise it holds the 64-bit
  difference `n-s`, whose unsigned value is exactly in `[1, 2^64-1]` even
  when the signed difference would overflow. Subtracting one and testing
  for zero therefore executes exactly the same calls. X20 holds the bound.
* Save X19 through the last needed register, up to X25, in fresh frame
  slots on entry. The normal prologue accounts for these slots and preserves
  stack alignment. Each invariant input has a saved register, shared only
  for identical slot, literal and width. The prior result stays in X0 or
  the additive accumulator stays in X21. Arguments X1 through X7 are
  populated before X0 can be overwritten, so even repeated or permuted
  references to the prior result see its old value. Each BL then sees the
  same arguments and observable state as ordinary lowering. A returning
  callee leaves all the saved state intact. Signed i32 loads and returns
  are sign-extended, and additions wrap at their original width. By
  induction the next iteration also has the same state. A nonreturning
  call prevents all later calls. Normal exit stores the final result and
  bound as full normalized slot words and restores the saved registers.
* Each accepted loop reserves two to seven extra eight-byte frame words
  before final alignment. Short loops can lose time on the save and restore.
  The five-instruction caller loop in this example is `MOV X1,X21`, `BL`
  to the same stub, `SXTW X0,W0`, `SUBS X19,X19,#1`, `B.NE` to the move.
  Time in the provider and the stub still counts.

## Replay

From the project root with native Apple Silicon compiler paths, run

```sh
ZNC=./archimedes bash tests/run_alibcall.sh
ZNC=./archimedes bash tests/run_acall.sh
ZNC=./archimedes bash tests/run_archimedes_outputs.sh
ZNC=./archimedes BASE_ZNC=./previous ALIB_TIMING=1 ZAG_TEST_KEEP_WORK=1 bash tests/run_alibcall.sh
```

Use the compiler built from the same snapshot before this change for
`BASE_ZNC`. The harness builds signed images with no external build tools,
reads actual Mach-O instructions in Sylor, and checks the BL targets, register
saves, restores and backedge. It exercises both direct binding and transitive
binding via a relay or a second promoted loop. It replaces a +17 provider by
+18, then by an implementation recording call count and ordered argument
history, then rolls back. With the stateful provider fixed it independently
changes the relay from one call to three and back. It also removes the
provider and requires a dyld load failure even on a zero-trip input. Clients
and restored dependents are compared byte for byte.

Ordinary width fixtures compare 1,440 results per policy with independent
scalar computations, including overflow, repeated and reshuffled inputs,
eight arguments, negative starts, post-loop indices and narrow bounds. Eight
refusal cases include a callee changing the bound via its escaped address.
When supplied, the prior compiler must emit byte-identical code for that
refusal fixture. The checked policy tests the three main client forms with
promotion disabled. Raw access fixtures run under ordinary policies.

## Measured example

Apple M5, frozen core59 sources and core59b seed. Each row uses the same
provider and relay files for the previous and new balanced clients. Each
launch performs 25 million calls with runtime inputs. The harness discards
one warm pair, alternates order over seven measured pairs, verifies each
answer independently and reports medians. Wall time includes process launch
and the measurement wrapper. Retired instructions and peak RSS come from
Darwin time. These are inexpensive provider functions, so the caller accounts
for a substantial fraction of runtime.

| Provider | Binding | Previous ms | New ms | Previous retired, millions | New retired, millions | Peak RSS bytes, both |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| +17 | Direct | 98 | 51 | 1,137.5 | 437.2 | 1,490,944 |
| +17 | Relay | 98 | 51 | 1,262.7 | 562.7 | 1,540,096 |
| +18 | Direct | 96 | 51 | 1,137.0 | 436.9 | 1,490,944 |
| +18 | Relay | 98 | 52 | 1,263.1 | 563.2 | 1,540,096 |

The direct and relay clients each dropped from 5,052 to 5,020 bytes of
text. Signed sizes stayed at 100,016 and 100,032 bytes respectively.
The compiler itself grew from 12,053,888 to 12,086,912 signed bytes. Single
seed builds retired 105.72 and 105.81 billion instructions respectively,
with peak RSS 564,477,952 and 565,919,744 bytes. The patched build and its
next two self-hosted rebuilds were byte-identical.
