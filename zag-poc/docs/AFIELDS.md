# Integer classification loops on Apple Silicon

A Sylor 2027 executable can keep a byte scan or a small decision function in
registers. Archimedes tries this after its existing arithmetic and reduction
passes decline a loop. The pass runs in balanced and performance modes. It
does the same number of iterations and reads the same bytes in the same
order. It does not depend on mathematical fast-forwarding.

## Eligible loops

The pass recognizes a strict signed `i < end` comparison and an exact final
`i = i + 1`. The counter must be an i32 or i64 local. The limit must be a
different local of the same type or the length of the byte slice read by
the first statement. The body starts with explicitly typed local bindings.
A byte scan reads `let field: u8 = source[i]` first. The following pattern
illustrates an eligible operation on the field.

```syl
while (i < source.len) {
    let field: u8 = source[i];
    if (field >= 65 && field <= 90) {
        score = score + ((field as i64) - 64);
    } else if (field == 32) {
        spaces = spaces + 1;
    }
    i = i + 1;
}
```

The rest of the loop can test scalar comparisons and short-circuit conjunctions,
including nested if/else arms. Effects are limited to additive and subtractive
updates of private scalar totals. Expressions allow small integer literals,
scalar reads, integer casts, 64-bit negation, addition, subtraction,
multiplication and bitwise AND, OR and XOR. Each arm has one statement.
Loops exceeding the register, expression depth, statement or instruction
limits use ordinary lowering.

A total can also be updated with a direct call to a decision function. The
callee must resolve to one private definition with a local symbol, matching
integer parameter and result widths, a sequence of if-return statements and
a final return. There is at most one such call in the plan. Actuals must
already be available named scalar values. A separate formal map allows
repeated arguments and prevents a free variable from binding to the caller.
Public, imported, generic, annotated, capturing or effectful functions are
excluded. Checked, memory-sanitized, debug, hot, dynamic and object products
keep the normal path. The pass does not run on the compiler's 2026 bootstrap
edition.

## Correctness conditions

1. **Isolation.** Scan the complete body into temporary instructions first.
   Failed planning discards those instructions and restores the label counter.
   Register bindings refer only to locals resolved through the active frame
   environment. Top-level temporary declarations cannot shadow each other or
   an enclosing binding. There are no writes through pointers, side exits,
   volatile operations, unknown calls or reads of global state. Scratch
   literals immediately consumed by a bitwise instruction can move to spare
   registers only after the planner has allocated all actual variables.
2. **Entry and exit.** X0 holds the counter and X1 the invariant endpoint.
   Canonical i32 values are reloaded with LDR W followed by SXTW. At signed
   entry `i >= end` skips all data reads and writeback. Otherwise the only
   counter change is the unit step at the end of each iteration. Equal-width
   ordered endpoints ensure this step cannot overflow before reaching the
   bound. Each arithmetic result observes its original integer width. A
   successful path writes the exact final counter and the updated totals.
3. **Slice guards.** The ordinary loop remains in the executable. For the
   promoted path require `0 <= i < length <= INT32_MAX`. Check positive base
   addresses below 2^62 before adding lengths. Verify that both the data
   interval and any indirectly referenced 16-byte header are disjoint from
   the live expression stack and local frame interval [X28,X29). A local
   header is a separate frame allocation. A guard miss branches to the
   original code before any state change, preserving negative-index panics,
   aliasing effects and the prior behavior on unsupported lengths. On success
   the length and base cannot change in the body. X2 starts at base + i.
   One LDRB into X3 and one cursor increment implement each source access.
4. **Control and ABI.** The emitted branch sequence tests arms in source order.
   Each selected leaf result jumps to a common update. No condition can
   suppress or duplicate evaluation with observable effects. X0 through X7
   and X11 through X15 are caller-saved at the statement boundary. No call
   or spill occurs in the promoted body. Normal code generation still
   handles all guard misses, unsupported loops and instrumentation modes.

## Reproduction

Use absolute compiler paths. The optional BASE_ZNC should be built from the
same starting tree before this change. The runner builds with an empty tool
search path, disables the daemon and foreground cache, and runs local native
clients. AFIELDS_TIMING enables the optional paired measurements.

```sh
ZNC=/path/to/after bash tests/run_afields.sh
BASE_ZNC=/path/to/before ZNC=/path/to/after AFIELDS_TIMING=1 ZAG_TEST_KEEP_WORK=1 bash tests/run_afields.sh
```

The runner compares 30 behavior checks per mode in off, balanced, performance,
checked, sanitized, hot and debug builds. Supplying the baseline adds 30 more.
Checks include all 256 byte values, zero and reversed ranges, negative indices,
both signed i32 endpoints, repeated arguments, post-loop state, a byte view
of a changing tally, side effects, changing limits and early exits. The reject
client also matched the unmodified compiler byte for byte. The two unmodified
measurement programs currently leave temporary number strings live at exit.
The sanitized comparison checks their output, exit 1 and existing leak
diagnostic against a separately built sanitizer control. The new fixtures
exit cleanly except for the deliberate out-of-bounds test.

The [Sylor machine-code checker](../tests/fields/native.syl) locates the
counted backedge in the emitted Mach-O text and checks every instruction in
that loop. It permits integer operations, internal branches and exactly one
byte load for the slice path. It rejects calls, stack operations and all
other memory traffic. The checker runs on both enabled modes.

## Local measurements

On Apple M5 macOS arm64, the same core22 Sylor seed built both the pristine
snapshot and candidate. Each client ran once per fresh process with output,
diagnostics and exit checks. After one warm-up pair per client, nine measured
pairs alternated which compiler's executable ran first. Times include startup
and the Darwin measurement wrapper. The numbers below are medians, with ranges
in parentheses. The last column is generated text size in bytes.

| Workload | Compiler | Wall ms | Instructions retired | Text |
| --- | --- | ---: | ---: | ---: |
| record_scan | Before | 133 (112–196) | 1,779,488,097 | 7,708 |
| record_scan | Balanced | 36 (26–42) | 235,185,813 | 7,896 |
| event_dispatch | Before | 189 (177–229) | 2,557,457,312 | 3,556 |
| event_dispatch | Balanced | 40 (28–65) | 367,722,018 | 3,056 |

The scan read an 896 KiB generated file 20 times and returned 1,310,720
newlines and digit sum 17,367,040. The event loop processed 20,971,520
events and returned 8,089,763,840. The extra 188 text bytes in the scan
retain the guarded slow path. Short or highly irregular workloads can see
different results. These numbers cover only the two named local workloads.

The first patched compiler rebuilt itself twice. Stages two and three were
byte-identical. The third stage repeated the complete behavior suite and
generated the same 49 client binaries as the first stage across seven modes.
