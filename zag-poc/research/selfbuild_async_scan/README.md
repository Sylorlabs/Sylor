# x86 async prologue classification: compiler self-build research

Source anchor: a183d2be39f19777620a8d65179d10cef04d7c50.
This is a standalone, unregistered model. No production compiler code is changed, and the model has not been compiled or run.

The ordinary x86 frame scan in `zag-poc/selfhost/native/ncodegen_scan.syl` visits the body before `cg_body_has_async_spawn` in `ncodegen.syl` performs a second recursive statement-only walk to derive one prologue bit. Carrying that precise bit during the existing scan could eliminate the duplicate walk. Root eligibility is true; statement children inherit eligibility; expression-origin switch bodies and their descendants are always ineligible. The original initialized direct-call predicate and first-hit order must be preserved. The frame traversal still completes.

On eight named existing helper functions with no authored direct initialized async call, a source-derived prediction is 51 redundant statement visits and 26 walker entries (8 roots + 18 nested entries), with four existing initialized-let predicate calls folded into the original scan. These counts are not observed native performance. The compiler's actual parsed, owned AST may differ; the proof must refuse a mismatch.

The model includes ten structural scenarios and a fresh-state reset. It tests first-hit order, nested statement branches, inactive else, direct call spelling, initialization, expression-body exclusion and continuing the frame traversal. Before activating a shadow or changing emitted code, compare the original selector, exact first marker, owner validity, frame words, aligned size, labels, emitted output bytes, error behavior, and normal strict compiler/runtime controls. Keep the original selector authoritative until proof. ARM and i686 remain unchanged.

Do not interpret model success as runtime proof, speed, self-host fixpoint, or recursive self-improvement. Performance-first and efficiency-afterward protected non-regression requirements remain separate.
