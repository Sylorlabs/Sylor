# Archimedes self-application: admission before recursion

Scope: **source-model research only**. The native variable-tempo evidence in commit 3882271d04a9773c4981a22d7ee1bb703892e301 demonstrates exact admitted leaves in a real application, not compiler self-improvement.

The existing compiler option `--archimedes=off|performance|balanced` selects modes, and `--archimedes-math=on` is a separate opt-in change-of-algorithm axis (see `selfhost/native/archimedes_options.syl`). The study runner verifies explicit baseline and candidate compiler image SHA-256 and independently scores preparation and execution using predeclared evidence (see `tools/archimedes-study/main.syl`, `score.syl`, `contest_score.syl`). These are useful ingredients. They are not yet a freely ordered, recursively admitted optimization policy.

## Proposed self-target order

1. Pin the compiler source, target, policy, baseline compiler image and correctness suite. Compile and bootstrap the same compiler source with each distinct candidate. Require independently verified stage 2 and stage 3 byte-fixpoint plus actual acceptance oracles and ABI/legacy controls; fixpoint alone is not proof of correctness.
2. Measure compiler preparation (building the compiler) separately from execution (that compiler building ordinary programs, including representative compiler workloads). Require paired A/A stability and predeclared workload/metric confidence limits. No unplanned rerun or fleet-wide average can hide a regression.
3. Default **Performance → Efficiency**: performance may admit a proven candidate only after every protected metric meets its bound and at least one meets the chosen gain; freeze that compiler image as the performance reference. Efficiency may improve its resource profile only against the locked performance reference, without weakening any performance floor. No hidden rebase or source/policy/target substitution.
4. Repeat on the verified executable only after admission. Changes to compiler source or a new explicit layer order are separate declared campaigns, not silently a continuation of an earlier proof. Then apply the same method to external application/library workloads. Compiler self-application is the first demanding test, not permission to optimize away semantics or resource budgets.

The small executable `admission_model.py` uses exact `Fraction` upper-ratio bounds and rejects missing or duplicate workload metrics, invalid provenance, unstable controls, changed correctness/source/target/policy, bootstrap mismatch, resource overruns, average-concealed losses, no proven gain, and an efficiency-stage attempt to rebase. It accepts only the default two-stage order; configurable layer ordering and rerun semantics still need actual design/integration. Its input receipts are **synthetic**; a separate authenticated measurement and correctness verifier would have to produce them. It does not run or improve the compiler or establish a timing result.

Verification: Python source model executed once successfully, **20/20 controls**. No compiler rebuild, native timings, or production/default changes in this checkpoint.
