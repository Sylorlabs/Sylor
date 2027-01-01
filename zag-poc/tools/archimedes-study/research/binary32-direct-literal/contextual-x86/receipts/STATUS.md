# Contextual binary32 V1.1 native stage1 experimental evidence
Pinned original source commit 768af7d24da6fb2282701101172373f09bc0f145.
Original compiler SHA256 93e912c887bd84fd8fe145a1c97e689443864c79fac2968d5a078b043d9595c6.
Prior explicit-only compiler SHA256 6d713d5feed424de5d3ab9597ccea1d61101dd6849bf731a0f7fda7ce8ae5425.
V1.1 compiler SHA256 801f112f97af23e81b61724cf0fbed4b2e048bea006118b1b825b71c9e32d802.
Complete original→V1.1 patch SHA256 9817fd5e8c9df6bc53ec5ed53c2f49e46f75240353e0ab5f522ae8e7c6f045e5.
Source-only archive SHA256 2645452df63da5d285a2d58956e42cedd8bd4420f0653b498240313600d54595.
One CPU2 stage1 build, exit0, 11,923,697 bytes main. No stage2/3, timing, default change, push, or contextual ARM claim.
Build cwd source/zag-poc: taskset -c 2 timeout --kill-after=10s 240s <original> selfhost/native/znc.syl -o <candidate-stage1> --no-analyze --no-foreground-cache --no-zagd.
Per fixture cwd containing sylor.mod: taskset -c 2 timeout --kill-after=2s 20s <compiler> main.syl -o <artifact> --no-foreground-cache --no-zagd --archimedes-math=<on|off>; taskset -c 2 timeout --kill-after=2s 8s <artifact>. Tests preserve raw compile/run logs and artifact hashes in results.json. For malformed controls source filename replaces main.syl.
Source manifest includes 256 selfhost .syl files; exact source checkout cloned from the pinned explicit-only candidate, both complete and contextual-only patches apply checked against their respective original trees. No full independent compiler fingerprint claim.
101 compile/run records: 78 compile successes, 51 zero exits across all three roles and both modes. The expected original failures are intentionally included.
All six native midpoint-above-tie contexts: original exit1, explicit-only cast exit0 but the other five exit1, V1.1 all exit0 in math on/off.
Mixed exact-decimal-plus-f32, negative midpoint, field assignment, mixed f32/f64 generic fields and returns, actual @repr(packed) field all native exit0 V1.1 in both modes. Original fails these named new midpoint cases (mixed case exit2).
Standalone inferred exact arithmetic, f64 nested and explicit f64 boundary, integer cast, upstream f64 and known edition2026 fixture: byte-identical artifacts and output, zero exits, on and off. Upstream valid output identical, binaries differ (not claimed byte-identical).
Prior 68 native raw-bit direct-cast cases re-run: explicit-only and V1.1 both exit0 and byte-identical ELF SHA256 a96d7f85b9833e5943433bd19d684e8c879c34555633653fc1c49c27fba71ee8; original corpus compile fails (not a comparison of 68 original outcomes).
Malformed exp-dot behavior: original accepts, direct-only and V1.1 reject, previously identified malformed-literal correction. Other malformed controls reject both; no artifact. Unary plus syntax and prospective raw 2026 fixture reject both; they are compatibility negatives only, not positive numeric evidence.
Six root holdouts unchanged; packed fixture annotation corrected to actual @repr(packed) in this evidence. Source-only original @packed speculative fixture not run. No unresolved indirect, CABI, contextual ARM, global-shadow, dynamic or general optional/error union coverage claim.
