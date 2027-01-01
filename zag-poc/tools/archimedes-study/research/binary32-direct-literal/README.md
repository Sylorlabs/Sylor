# Direct binary32 literal rounding (isolated research)
Base: 768af7d24da6fb2282701101172373f09bc0f145. This directory stores a **candidate patch**, not changes to the selected compiler. Scope: explicit literal as f32 (including directly signed literal), x86/ARM AST path in edition 2027. It does not establish contextual arithmetic, Wasm, native ARM execution or compiler fixed point.

The existing compiler first parses decimal as binary64 with restricted magnitude, then narrows. The candidate rounds directly from a 128-significant-decimal-digit prefix and sticky tail; every binary32 midpoint has at most 113 significant digits, so the tail can only resolve equality. Both normal and subnormal payloads are then widened exactly to the internal binary64 carrier.

## Reproduce
- python3 oracle.py executes 5,663 exact-rational/model comparisons, not the compiler.
- python3 build_candidate.py /path/to/clean-768af7d-checkout /path/to/scratch regenerates the patch. The generator's path arguments changed for repository portability; the generated patch should retain SHA256 61cd29a04710de8a57bba60aae4151337c70e1dbb8a6a9051ff0639f1e4331a9.
- Use an **isolated** checkout at that commit; verify git apply --check /path/to/candidate.patch, apply there, and from its zag-poc directory build using the exact recovered baseline compiler: timeout 240s /path/to/baseline selfhost/native/znc.syl -o /path/to/candidate-stage1 --no-analyze --no-foreground-cache --no-zagd.
- Generate the 68-case fixture to scratch with python3 make_fixture.py /path/to/empty-fixture-dir; the committed fixture is the actual tested source.
- bash run_controls.sh /path/to/baseline /path/to/candidate-stage1 builds and executes the small fixtures in an independent temporary directory (Linux x86-64). ARM is cross-emission only. The script reports exit codes, hashes and logs; inspect them rather than assuming all refusals should match.

## Actual evidence
See VERIFIED-EVIDENCE.txt and test.receipt. Baseline SHA256 93e912c887bd84fd8fe145a1c97e689443864c79fac2968d5a078b043d9595c6; source-built candidate stage1 SHA256 6d713d5feed424de5d3ab9597ccea1d61101dd6849bf731a0f7fda7ce8ae5425. On Linux x86-64, candidate passed all 68 fixture checks (exit 0); baseline refused because of magnitude restrictions. ARM ELF emitted, not executed. Legacy 2026 and explicit f64/nested f64-to-f32 executable bytes were identical. Malformed exponent-with-dot was incorrectly accepted by baseline and cleanly rejected by candidate. No speed measurement, production promotion or full compiler self-hosting claim. Binary artifacts are deliberately omitted from Git.

### Native contextual holdout
The same exact decimal token immediately above the binary32 midpoint adjacent to 1 should yield bits 1065353217. All 12 native baseline/candidate compilations succeeded. Baseline failed this raw-bit test in all six contexts. The candidate passed explicit as f32 and failed argument, field, return, typed assignment, and typed let contexts. See contextual-holdout/receipt.txt. These are known remaining gaps; the experiment must not be reported as a contextual or default fix. For reproduction compile each holdout main.syl from its own manifest directory with each compiler using --no-foreground-cache --no-zagd and execute; use fresh output paths.
