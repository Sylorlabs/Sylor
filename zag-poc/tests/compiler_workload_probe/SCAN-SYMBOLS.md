# Borrow finalized function signatures when Zag compiles itself

Question: can native frame sizing stop rebuilding the same function-name and
return-type columns for every ordinary function body? This is compiler
self-application, not a benchmark of the programs Zag generates.

Apply `borrow-scan-syms.patch` from the repository root using `git apply --unidiff-zero`.
The scan borrows the frozen, ordered `FnSym` table already built by pass 1.
It reads the existing fields using the list length as its bound. This removes
two allocations and their append/growth/free loops from each frame scan.
Only the owning scope manages the backing table. The local name/type arrays
stay private to the frame scan. The same loops still use first match, last
match, existence, or count-all where they did before; this removes repeated
projection, not the symbol searches. Duplicate-order equivalence follows
from the identical iteration order and unchanged loop bodies after replacing
the lookup, not a specific duplicate-symbol executable test.

## Reproduction

Use the pinned repository seed to compile
`selfhost/native/peephole_source_probe.zag` on the unmodified base and after
applying the patch, each with `--no-analyze --no-foreground-cache --no-zagd`.
Then run `python3 tests/compiler_workload_probe/scan_symbols_trial.py BASE
CANDIDATE --cpu 1 --pairs 6 --csv paired.csv` from the Zag project directory.
This uses the existing focused Linux x86-64 `owned` path, not a full CLI
bootstrap or a Freedom layer selection. Production code is unchanged by
this research checkpoint. Pair order is deterministically shuffled, with an
untimed warmup pair per workload. Timing includes compile and ELF write, but
not execution of the output ELF. RSS is process peak.

The six executing fixtures check shadowing, closure/fat functions, defer,
nested aggregate returns, and 192 forward-calling functions with inferred
aggregate returns. Expected exit status and stdout, as well as full ELF
bytes, agree. Both compiler workloads emit the baseline ELF hash on each
run. The parser/encoder also emits the same packed smoke program from that
generated executable.

Baseline driver SHA-256:
`90016f3fb8c636f064d3ab40ca4d97b55c095bd6df9093b4f37165026ef1d0b0`.
Candidate:
`ea1c987a5f968c3cfff26b28aaf97c27a7182e64cd3c79f16f5af4b9df5ba713`.

## Result: do not promote

Xeon Platinum 8573C, pinned CPU 1, six measured pairs per workload.

| Compiler input | Baseline median | Borrowed median | Paired slowdown | Candidate wins | Baseline → borrowed peak RSS |
| --- | ---: | ---: | ---: | ---: | ---: |
| Parser/encoder | 10.507 s | 10.981 s | 4.02% | 0/6 | 114842 → 114900 KiB |
| Pixel backend | 11.285 s | 11.778 s | 4.04% | 1/6 | 117362 → 117426 KiB |

Paired change in CPU time (user + system) was +420 ms and +452 ms,
respectively. Fewer allocations and appends did not make this version
faster. Changing the row stride and generated lookup code at the same time
prevents attributing the loss to any specific cause from this A/B.
The candidate removes a projection, but the repeated declaration scans
and layout queries are untouched. A useful next diagnostic is splitting
frame scan from emission and measuring repeated type layout resolution before
adding a layout reuse mechanism. This is not full self-host timing.
