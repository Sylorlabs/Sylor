# Typed whole-loop recurrence and mathematical extent experiment

Pinned source b287e04fe118595f577f877fae29f70bb87a8133; actual compiler producer `ztp_parse_i32` extracted unchanged. Two independent Astra reviews identified the live-in/live-out contract, signed range/overflow, exact failure and nonvolatile slice semantics. This experiment reuses the proof-bound raw source authority and physical frame region witness rather than applying a generic instruction-pattern substitution. Driver is focused source-built native AST backend, not full CLI, self-host or Freedom admission. Each of four original raw streams is byte-identical to independently built pristine capture; fresh full lowering bytes checked again by driver before consuming the exact transformed record array. All other functions and callee-save selection unchanged in final selected IR for the two native variants. No production defaults changed.

## Two separate ideas and four Sylor variants

- **Off:** stock native path, original parser.
- **Loop:** replace only the exact 173-record initialization/loop region by 41 records, retaining prefix and postlude. Live-ins at/len/data, initialized bad aggregate and saved sret, sign outside region. One read-only slice; index starts 0/1, nonnegative, monotone; loop compare dominates the one byte load. First accepted digit nonzero except positive singleton `0`, so an accepted prefix reaches at most ten digits; next tentative magnitude <=21,474,836,489 and an eleventh nonzero-prefix digit returns invalid before index increments. No i32 wrap or i64 overflow. Preserve original digit-read order and each per-digit magnitude check; cold exits copy the same bad value and valid flag in original order, then jump to exact shared cleanup. Normal exit materializes only live magnitude; sign and existing postlude enforce asymmetric signed endpoints. No loop calls, temporary stack, repeated bounds proof, index normalization, bool round trip, or load/spill of loop-carried state. Existing bounds checks outside region unchanged. Explicit valid ordinary borrowed slice/sret ABI, no volatile/writable/concurrent input, no forged pointers or invalid extents; no general removal of safety checks. Exact authority SHA, all internal incoming/outgoing branches, original full provenance checker, byte identity and stack/liveness assumptions bind this narrow example. Unknown source or effectful loop refuses.
- **Bounded:** mathematical algorithm-only source change, stock backend. After existing sign/leading-zero checks, more than ten remaining digits cannot be valid; <=10 implies tentative magnitude <=9,999,999,999 in i64. Check 2^31 once at end, with original positive endpoint afterwards; negative zero and padding rules remain exact. Reads can be skipped for impossible length under readonly nonvolatile contract. This is a source-level semantic theorem, not a general compiler pass or novel prior-art claim.
- **Extent:** same mathematical plan implemented in the exact new native loop (45 raw replacement records), one final magnitude bound, no repeated check. Compare against optimized C/C++ on the *same* extent plan and separately old plan. No 32-bit tentative multiply: `4294967296` falsifies wrap shortcut.

Independent model 78,944 benign inputs, original/loop exact result and read-index sequence, extent same results; 18,498 fewer reads, zero more in that sample. Seven abstract record/metadata refusal controls only (no malformed native execution). Native full outputs across five 524,288-item corpora plus 11,535 all-byte/control cases: 2,632,975 records, exact value and valid flag for **each of four roles**, 21,063,800 scalar comparisons. Both native candidates use actual generated ELF. Source-only extent also verified. No aggregate checksum substituted for this correctness check.

## Exact machine-code work and timing

Successful continued digit path traced in actual emitted x86 machine code, branch-selected from disassembly (not dynamic retired counters):

| Variant | machine instructions | push/pop | direct frame refs |
|---|---:|---:|---:|
| Sylor off | 82 | 14 | 7 |
| Sylor loop | 15 | 0 | 0 |
| Sylor extent | 13 | 0 | 0 |
| GCC C++ old | 11 | 0 | 0 |
| GCC C++ extent | 9 | 0 | 0 |

Full provider selected record count 434→349 (loop) or 353 (extent); other function instructions byte-identical. Sample exact address disassembly and path files retained; machine audit is tied to these images/GCC version.

AMD EPYC 9V74 CPU0, GCC/G++14.2 -O3 -march=native C17/C++20, matched source algorithms, five 16MiB runtime-loaded corpora (524,288 records parsed once per process). Separate C++ noinline explicit two-qword slice and result-out ABI diagnosis, not exact custom Sylor R10 convention. Inlined idiomatic C++ primary. All roles accumulate sum of value and separately valid count, verified before accepting clock. Clock monotonic integer ms after read and before print; process wall also recorded including startup/read and different runtimes. 19 randomized paired blocks, 1045 measured +55 warm checks, all exact. Millisecond clock quantization and host noise limit precision for short GCC cases; do not infer exact ties.

| Corpus | off median ms | loop | bounded source | extent native | C++ old | C++ extent |
|---|---:|---:|---:|---:|---:|---:|
| short | 17 | 15 | 17 | 13 | 4 | 4 |
| mixed | 35 | 18 | 33 | 19 | 9 | 9 |
| boundary | 28 | 14 | 29 | 13 | 4 | 5 |
| long invalid | 30 | 12 | 15 | 11 | 4 | 2 |
| fixed9 | 30 | 14 | 31 | 14 | 5 | 5 |

Paired median loop/off .857/.531/.500/.406/.444, 17/19 short, 19/19 other; order-statistic intervals .765–.938/.486–.559/.481–.556/.379–.464/.378–.500, versus identical-image A/A .941–1.067/.882–1.030/.929–1.148/.800–1.000/.917–1.167. Wall loop/off .942/.741/.788/.698/.711. This is 1.9–2.46x kernel gain on four larger-work cases, not general language victory. C++ still substantially ahead on whole parser/caller including unchanged costly prefix and aggregate boundary. Algorithm-only extent long-invalid half-time in both stock Sylor and C++, not Sylor-specific; other cases overlap noise. Extent/loop incremental gain not proven across protected scenarios, so don't default extent. Native loop is an exact source-bound candidate, more general admission/holdouts and proper production integration remain missing.

## Separate transfer/refusal holdout

Actual upstream CPU depth VM (nine-parameter effectful function, not parser). Pinned ordinary seed compiled host and three real compiler-owned AMDGPU bundles, all 23 upstream+new checks pass. New two-lane signed equality/negative result, exact ordered stores, guard words, VM counts and fence. Seed native view confirms verified AST bridge, artifact_ir_consumed=0. Focused current-source pristine/traced raw match; exact depth body refuses parser authority. No native GPU execution, new depth optimization, timing or host-pointer disjointness claim. Virtual addresses alone are not pointer provenance.

Next research should derive loop-level typed state and effects before lowering, transfer to another real read-only loop such as independent checker and only then effectful depth under its own proof. Remaining gain lies in prefix/aggregate boundary and whole caller, not register-choice microtuning. Research branch only. Replay `bash replay.sh /path/to/pinned/zag-poc /new/scratch/path` (constituent commands executed, assembled replay not rerun).
