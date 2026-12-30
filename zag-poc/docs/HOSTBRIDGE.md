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
| `--reference` | Disables scan translation and executes each cached x86 instruction separately. The same loader, identity verification, memory checks, services and budgets apply. |

Hostbridge refuses to overwrite an existing `result.elf`. Exit 125 with a `hostbridge:` diagnostic denotes a bridge refusal. Guest failures preserve their own diagnostics and status. The compiler's own success message can precede a later rejection of child execution.

## Identity and memory

The only compiler image accepted is the 8,337,204-byte repository `znc` with SHA-256 `498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef`. The bridge checks the bytes it uses with the repository's existing `macho_sha256` routine. Both compiler and child must have the exact three-segment little-endian x86-64 executable profile in `selfhost/native/elf.syl`. There is no arbitrary executable input mode.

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

## Paired measurements

Run `HOSTBRIDGE_TIMING=1 HOSTBRIDGE_KEEP=1 bash tests/run_hostbridge.sh` with `ZNC` set as above. The suite compares the reference and optimized modes on fresh processes and checks exit status, stdout, stderr including instruction counts, and all generated ELF bytes. Only the scan-coverage line is removed from the stderr comparison. The optional timing phase varies the source seed and multiplier in five pairs, alternates launch order and verifies the result independently. Each measured launch includes the full compiler identity check, guest compilation, child execution and publication.

On one Apple Silicon development run using the core15 native seed, the five reference times were 3.158, 2.745, 3.066, 2.736 and 2.660 seconds. Optimized times were 1.725, 1.884, 1.603, 1.498 and 1.702 seconds. The medians were 2.745 and 1.702 seconds, a 38% reduction on this workload. Each optimized compile handled 49,582,434 of roughly 64 million guest instructions through the scan path. This local sample includes scheduling variation and makes no prediction for unrelated workloads or computers.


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

The witness permits the register forms of MOVQ between XMM and general
registers, signed 64-bit integer conversions to and from binary64,
binary32/binary64 conversions, binary64 addition and subtraction, and
ordered UCOMISD comparisons. It preserves the unmodified XMM lanes and
implements the x86 integer result for out-of-range finite truncation.
The ARM64 host uses typed Sylor conversions and scalar arithmetic. The
witness checks nearest-even rounding and gradual underflow before
enabling the scalar mode.

The profile refuses non-finite arithmetic, comparisons and conversions,
memory operands for the new scalar instructions, other arithmetic
encodings, and guest floating-point environment changes. It exposes no
floating-point status or exception state. The test also covers register
extension, preserved upper lanes, signed zero, ordered comparison flags,
and rejection of scalar activation on a historical compiler or after
guest execution has started.
