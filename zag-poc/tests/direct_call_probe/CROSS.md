# Was the remaining call gap in the caller or the helper?

A four-cell x86-64 experiment using the exact focused Zag binary from the
direct-argument test at 18d9083 and GCC 14.2. The common harness calls the
same entry with the same inputs. Each C++ translation unit is compiled at
`-O3 -march=native -fno-lto`; the caller never sees the helper definition.

The audited Zag helper is self-contained, with no external calls or
RIP-relative data. The extracted Zag caller keeps all its local branch
targets and its only cross-boundary call is given a linker relocation to
the selected helper. The script is deliberately pinned to the audited
ELF hash and refuses anything else; this is not a general binary
converter or a claim of a supported mixed-object Zag ABI. Both callers
approach the scalar helper with the expected SysV register and stack
layout. Both saved-register behavior and the equivalent return contract
matter; the GCC helper doesn't use the stack in this fixture.

Reproduce using the original focused source driver and the same
`mix-direct` artifact accepted by the hash guard:
`taskset -c 1 python3 crossed.py MIX_DIRECT_ELF NEW_DIR`.

| Caller | Helper | Median for 10 M calls |
| --- | --- | ---: |
| Zag | Zag | 50.85 ms |
| Zag | GCC | 23.95 ms |
| GCC | Zag | 51.43 ms |
| GCC | GCC | 21.29 ms |

All four cells passed 729 boundary tuples over six argument positions
(three choices for each of the six arguments), 5,719 small loop cases
(19 seeds at zero and 300 positive trip counts), and matching checksums
on all 68 timed runs with varied inputs. See `crossed-timings.csv`.
Substituting the GCC helper in the Zag caller saved 26.75 ms median
paired; substituting only the caller saved 2.31 ms median paired.
The Zag helper disassembles to 71 static instructions (including cold
epilogue code); GCC uses 17 and no frame accesses. The largest remaining
cost on **this** workload is the general arithmetic helper body, not
calling-convention mechanics. This favors a proof-checked register-first
arithmetic region over yet another caller-spill tweak. The common harness,
link layout and addresses differ from the previous whole-program
benchmark, so compare these four cells only within this experiment.
