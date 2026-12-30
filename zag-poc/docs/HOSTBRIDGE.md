# Hostbridge on Apple Silicon

Hostbridge runs the repository's pinned, unchanged static Linux x86-64 `znc` on macOS arm64. This experimental tool has its own bounded guest memory and a small virtual filesystem. It adds no platform or ABI support to other Sylor programs.

## Reproduce

From `zag-poc`, set `ZNC` to a current native macOS arm64 Archimedes executable and run `bash tests/run_hostbridge.sh`. Set `HOSTBRIDGE_KEEP=1` to retain the private test workspace, compiler outputs and separate stdout and stderr logs. The test starts each compiler and bridge process with an empty executable search path.

For an individual run, use a fresh private directory. This example builds the bridge and uses it to compile and execute a control program. Use an absolute path in `ZNC`.

```sh
root="$(pwd -P)"
work="$(mktemp -d)"
cp "$root/znc" "$work/znc"
cp "$root/tests/hostbridge/arithmetic.syl" "$work/case.syl"
cd "$work"
mkdir empty
PATH="$work/empty" "$ZNC" "$root/tools/hostbridge/main.syl" \
    --target macos-arm64 --no-zagd --no-foreground-cache --no-analyze -o hostbridge
PATH="$work/empty" ./hostbridge version
PATH="$work/empty" ./hostbridge run --trace
```

| Command | Behavior |
| --- | --- |
| `version` | Boots guest `./znc version` and reports its output and exit status. |
| `compile` | Boots `./znc case.syl --no-zagd --no-foreground-cache --no-analyze -o result.elf`. Publishes one validated, non-executable ELF in the current directory on success. |
| `run` | Compiles the source, then runs the exact emitted bytes in a fresh machine before publication. Returns the child guest's exit status. |
| `--trace` | Appends bounded service diagnostics, instruction counts, decoder misses, scan coverage and exit status to stderr. |
| `--reference` | Disables both cached instruction windows and scan translation and executes each cached x86 instruction separately. The same loader, identity verification, memory checks, services and budgets apply. |

Hostbridge refuses to overwrite an existing `result.elf`. Exit 125 with a `hostbridge:` diagnostic denotes a bridge refusal. Guest failures preserve their own diagnostics and status. The compiler's own success message can precede a later rejection of child execution.

## Identity and memory

The only compiler image accepted is the 8,337,204-byte repository `znc` with SHA-256 `498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef`. The bridge checks the bytes it uses with the repository's existing `macho_sha256` routine. Both compiler and child must have the exact three-segment little-endian x86-64 executable profile in `selfhost/native/elf.syl`. There is no arbitrary executable input mode.

A prepared Sylor test program may use the original fixed layout or the
static position-independent layout. The latter has entry offset 232 and
three load addresses relative to zero. The interpreter checks the entry,
segment offsets, sizes, permissions, and alignment as a single layout and
places it at 4 MiB in its own guest array. PC-relative loads resolve there.
This does not enable a dynamic linker, shared libraries, or a different
compiler input. The compiler identity check is unchanged.

Each machine reserves 384 MiB of guest address space in a private data array. A 4 KiB page map distinguishes unmapped, readable, and read-write memory. Loads, stores, stack accesses, copies and virtual services check the entire span, including page crossings. Control transfers must stay within the actual immutable text bytes. Guest addresses never become native code pointers. A cache of 131,072 decoded operations is private to each immutable image. It checks the full guest program counter before reuse. Hostbridge uses neither executable guest mappings nor runtime code patching.

The decoder implements the integer forms needed from `selfhost/native/x86.syl`, including signed arithmetic and comparisons, byte and word transfers, direct and register calls, returns, control flow, forward string copies and unaligned MOVDQU copies. It refuses unsupported encodings, flag dependencies and division traps. The historical compiler and the child that it emits retain this integer profile, including refusal of scalar floating-point instructions. General SIMD, dynamic ELF loading, threads and signals remain outside the profile.

## Read-only scan translation

When the guest jumps backward, `scan.syl` checks already decoded instructions for an ascending strided scan. The matcher proves the register assignments, comparison operands, branch destinations and back edge. No compiler-specific address, table length, stride, data value or allocation outcome enters the matcher. Any unsupported instruction, cache conflict or insufficient budget leaves execution on the ordinary path.

For a nonnegative index `i`, positive step `d` and signed 32-bit upper bound `end > i`, exactly `1 + (end - 1 - i) / d` further iterations satisfy the loop guard. Each group is limited to 4,096 candidates and to the remaining instruction budget. The scale is positive and bounded by 4,096. The first and last candidate addresses bound the entire increasing sequence and the signed 64-bit address calculation cannot overflow. The bridge checks read permission on every covered page before the first load. An unreadable page cancels translation so the reference path reports a fault only if execution actually reaches it.

The host loop reads every visited element in order and stops immediately at a predicate change. It retires eleven x86 instructions for each complete step and nine on the first fall-through. It restores the counter, address, scale, loaded value, next PC and deferred comparison or addition flags. The guest sees exactly the original scan, including its stopping point. Direct tests replay 312 combinations of six comparisons, early exits, two register layouts and two instruction budgets. Seven additional cases check refusal.

## Linux services and bounds

The initial stack contains fixed arguments, empty environment and null auxiliary-vector terminator. The guest sees a synthetic working directory, a single read-only source and a single output. Other reads see missing files. Directory creation returns a read-only filesystem error. Guest file names and flags never reach host filesystem calls. The host opens fixed names with no-follow flags, checks regular files on the opened descriptors, and creates output exclusively with mode 0600. Compiler reads of `/proc/self/exe` see no procfs.

Guest memory services accept bounded private anonymous read-write mappings and page-aligned unmapping. Heap allocation advances monotonically through a 224 MiB range. The stack spans 8 MiB. The bridge permits bounded stdout and stderr writes and process exit. Unsupported Linux services terminate the run with a diagnostic. Use only owned control sources in a private workspace. This is a compatibility experiment with limited Linux semantics.

| Limit | Bound |
| --- | ---: |
| Source | 4 KiB |
| Generated ELF | 2 MiB |
| Guest instructions | 500 million for the compiler and 10 million for the child |
| Linux service calls | 100,000 per machine |
| Guest console output | 64 KiB per machine |
| Individual mapping or repeated copy | 16 MiB |

## Evidence

On the Apple Silicon test host the guest printed `znc 2026.07.0-dev (edition 2026)`. The answer fixture compiled in 22,974,589 guest instructions. The 4,096-byte output matched a native Sylor Linux cross-build byte for byte and returned 42 in 17 guest instructions. The larger arithmetic fixture executed 64,031,034 compiler instructions and 477,671 child instructions and printed 10726990 and 11990704. The 257-byte copy fixture printed 32677. The latter programs are checked against independent arithmetic and native execution. Historical and current compiler versions can select different instructions for these programs.

The suite also tests a changed compiler digest, malformed image fields, write protection, page crossings, instruction limits, unsupported services, exclusive creation, absent host-only imports, guest compiler diagnostics and refusal of floating-point instructions.

## Earlier paired measurements

Run `HOSTBRIDGE_TIMING=1 HOSTBRIDGE_KEEP=1 bash tests/run_hostbridge.sh` with `ZNC` set as above. The suite compares the reference and optimized modes on fresh processes and checks exit status, stdout, stderr including instruction counts, and all generated ELF bytes. Only the scan-coverage line and any test-only clock are removed for comparison with reference. The previous optimizer must also match scan coverage. The optional timing phase varies the source seed and multiplier in five pairs, alternates launch order and verifies the result independently. Each measured launch includes the full compiler identity check, guest compilation, child execution and publication.

On one Apple Silicon development run using the core15 native seed, the five reference times were 3.158, 2.745, 3.066, 2.736 and 2.660 seconds. Optimized times were 1.725, 1.884, 1.603, 1.498 and 1.702 seconds. The medians were 2.745 and 1.702 seconds, a 38% reduction on this workload. Each optimized compile handled 49,582,434 of roughly 64 million guest instructions through the scan path. This local sample includes scheduling variation and makes no prediction for unrelated workloads or computers.


## Cached instruction windows

The optimized path in `window.syl` executes hot sequences of decoded
instructions using ordinary compiled Sylor. No native code is written at
runtime. There is no new command, guest format, import, page permission or
service. The pinned compiler and full-image SHA-256 verification are
unchanged. The older backward-jump scan path remains active.

In a profile of the arithmetic fixture the compiler executed 64,031,034
guest instructions. The scan already handled 49,582,434 of them. Among the
remainder, register moves, 64-bit loads, stores, pushes and pops were
frequent. Reducing repeated dispatch there leaves the guest's actual work
and observable effects intact.

### Cache validity and progress

A window is private to one optimized call to `hb_execute`. It uses one
64-byte plan per existing decode slot and 128 eight-byte epoch counters.
The extra storage is 8 MiB plus 1 KiB, released on return. Reference mode
allocates neither table. Every entry starts invalid. Each admission
checks the full PC and immutable text bounds. A cold instruction reaches
the ordinary decoder. A single-operation entry remains valid until the
corresponding cache slot is evicted.

A group links only already observed exact PC hits at consecutive
instruction starts, all in the same aligned 1 KiB stripe. The last
instruction can end outside that stripe. Each stripe maps to one of the
128 counters by its decode-cache index. Before overwriting an occupied
decode slot the dispatcher invalidates its own plan and increments the
stripe's epoch. Any group covering that slot must then fail its epoch
check. Filling an empty slot cannot remove an existing group member.
The epoch stored above the low eight kind bits cannot wrap under the
500 million instruction limit. A stale entry is discarded before retrying.
All other steps either spend fuel or return to ordinary dispatch. These
rules preserve decoder misses and allow the existing scan matcher to
observe the same instruction cache.

### Equivalence

The running state consists of the same register file, guest pages, PC,
remaining budget and deferred flag tuple `(how,x,y)`. A single operation
uses the interpreter's operand rule and costs one instruction. Eligible
comparisons and conditional branches use only supported conditions and
known flags. Calls push the original return PC, including indirect calls
whose target depends on the old stack pointer. A return pops that word.
The next loop checks the resulting PC before dispatch. Backward JMP,
system services, unknown R11 after SYSCALL, unsupported flags, division,
narrow loads and stores, repeated copies, SIMD and scalar SSE use ordinary
dispatch. A rejected operation cannot consume any fuel or change guest
state before fallback.

| Group | Cost | State preserved |
| --- | ---: | --- |
| MOV, ADD immediate, LOAD | 3 | Form the address from the move result and two displacements. Preserve ADD operands for flags. Write the load last, including when it aliases the address register. |
| CMP, SETcc, MOVZX, CMP zero, JE/JNE | 5 | Compute the first condition directly. MOVZX removes prior upper bits. The final flags compare that same zero-or-one value with zero. |
| MOV, AND, MOV, XOR, SUB | 5 | With distinct data and constant registers, evaluate `x = (data & mask) ^ value`, store `x - value`, leave the constant register at `value` and preserve both subtraction operands. |
| Frame entry | 7 | Save the old frame pointer, set its new value, subtract the matched frame size and push four non-SP registers in order. The last arithmetic flags come from SUB. |
| Restore and return | 7 | Four adjacent reads use an unchanged frame base. Restore registers in program order, including duplicates, then restore FP, SP and the return PC. |
| PUSH, MOV, POP | 3 | Preserve the write below SP. A move reading SP sees its decremented value. A pop to the move destination wins. Neither destination can change SP. |
| One through eight LOAD, MOV, STORE triples | 3 per word | Two scratch registers are distinct from each other and both bases. Each word is read then stored in ascending order, including overlapping ranges. Both scratch registers end at their final values. |

Before a group begins, the entire instruction charge must fit. A data
word requires a guest address in range, offset at most 4088 in its page
and current permission for all eight bytes. Multiword groups check that
each accessed interval lies entirely inside one permitted page, using
both endpoints or the last legal starting offset. No memory operation
uses cached permissions. Any failed check hands the unmodified group
head to the interpreter. It can handle a valid page crossing, retire a
shorter prefix or report a fault at the original instruction. The window
writes PC, deferred flags and exact remaining fuel back before normal
dispatch, which checks text bounds before the instruction limit.

### Replay

The normal suite runs 280 direct group comparisons and 40 mixed-operation
traces. Each uses the existing interpreter as an oracle for all 49 register
slots, a 4 KiB data region, signed less-than, unsigned below, equality,
next PC and instruction accounting. Each group is also attempted with
one instruction too little. Further tests change a middle cache slot,
cross a cache stripe and reject miswired lookalikes. Eight failure cases
compare complete diagnostics and exact counts for protected pages,
crossings, a partial copy, stack writes, an invalid control transfer,
a budget boundary, unknown flags and syscall-clobbered R11.

For a three-way replay, retain the previous `tools/hostbridge` directory
in its original repository layout and set `HOSTBRIDGE_PREVIOUS` to its
absolute path. The optional timing phase adds two clock lines to private
copies of the same entry point. The inner interval measures the guest
compiler's `hb_execute` call, including its window setup and release.
The outer interval also covers authentication, guest initialization,
child execution and output publication. Normal builds have no new timing
output.

```sh
ZNC=/absolute/archimedes \
HOSTBRIDGE_PREVIOUS=/absolute/old/zag-poc/tools/hostbridge \
HOSTBRIDGE_KEEP=1 HOSTBRIDGE_TIMING=1 bash tests/run_hostbridge.sh
```

### Window measurements

Two runs on this Apple Silicon host used the same core40 native Sylor
compiler to build every bridge. Each run used the same five distinct
arithmetic sources, alternated launch order and started a new process per
mode and source. The table reports medians in milliseconds. The previous
column uses the actual scan-only source snapshot.

| Measurement | Reference | Previous | Windows |
| --- | ---: | ---: | ---: |
| First run, compiler execution | 1,360 | 340 | 261 |
| First run, full process | 2,285 | 1,278 | 1,175 |
| Second run, compiler execution | 1,353 | 353 | 242 |
| Second run, full process | 2,247 | 1,211 | 1,137 |

Compiler execution fell by 23% and 31% versus scan-only. Full launches
fell by 8% and 6%. All modes retired exactly 64,039,653 guest compiler
instructions for the first input and 64,042,514 for each remaining
input. Both optimized implementations accounted for 49,582,434 of
those instructions in the earlier scan path. Generated ELF bytes,
status, output and comparable diagnostics matched for every trial.
Version, answer, byte-copy, isolation, invalid source and unsupported
child checks also matched. The scalar fixture passed ordinary and
checked runs separately. These small samples include scheduling noise.
In particular the startup-heavy version command was slower in one
of two comparisons.

## Scalar SSE checks for the 2027 layout fixture

```sh
ZNC=/path/to/archimedes bash tests/run_hostbridge_scalar.sh
```

The shell test builds the repository's edition-2027 binary32 layout
fixture twice, with ordinary and checked Linux x86-64 output. It embeds
the exact two static ELF files in a separately compiled macOS test
witness. The witness selects only between those embedded bytes and uses
the same loader, bounded guest memory, instruction limit and Linux
services as the bridge. The historical bridge command and its pinned
compiler and child policies are unchanged. Set `HOSTBRIDGE_LAYOUT_ZNC`
when the layout-capable compiler is separate from the native host compiler.

Pass `--precision` to test the repository's finite arithmetic fixture in
default and checked static PIE builds. The macOS witness embeds the two
resulting images and checks their output in both execution modes.

The witness permits the register forms of MOVQ between XMM and general
registers, signed 64-bit integer conversions to binary32 and binary64,
truncation from binary64 to signed 64-bit integers, binary32/binary64
conversions, and addition, subtraction, multiplication and division in
both formats. Ordered UCOMISD comparisons clear the parity flag. The
witness preserves the unmodified XMM lanes and
implements the x86 integer result for out-of-range finite truncation.
The ARM64 host uses native-width scalar arithmetic and converts signed
integers directly to binary32 with a single rounding. The
witness checks nearest-even rounding and gradual underflow before
enabling the scalar mode.

The profile refuses non-finite arithmetic, comparisons and conversions,
memory operands for the new scalar instructions, other arithmetic
encodings, and guest floating-point environment changes. It exposes no
floating-point status or exception state. The test also covers register
extension, preserved upper lanes, signed zero, subnormal results,
integer rounding around a binary32 midpoint, ordered comparison flags,
and rejection of scalar activation on a historical compiler or after
guest execution has started.
