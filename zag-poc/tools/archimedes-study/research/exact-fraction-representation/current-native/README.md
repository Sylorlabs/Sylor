# Ordinary current compiler fraction-semantics witnesses

These are baseline behavior witnesses, **not** a candidate implementation or a benchmark.
The verified Linux x86-64 self-host artifact at source 768af7d24da6fb2282701101172373f09bc0f145
had SHA256 93e912c887bd84fd8fe145a1c97e689443864c79fac2968d5a078b043d9595c6.
All eight cases compiled and ran through the ordinary CLI (edition 2027),
with normal math policy and no foreground cache/daemon, then emitted the receipt.
The exact decimal additive control prints 0.3, but decimal multiplication and
division are currently binary approximate; (1/49)*49 prints 0.9999999999999999.
Unannotated integer 1/3 truncates to zero. Explicit typed integer quotient and
explicit IEEE f32 are separate controls, not bugs in exact inferred semantics.

Target experiment (not implemented by these fixtures): hold inferred fractions
exact, multiply and divide without intermediate rounding, and explicitly request
a whole-number result using ceiling by default (10/3 becomes 4, -10/3 becomes -3),
with an explicit alternate rounding choice. Preserve 2026 and explicit integer
quotient behavior; retain explicit approximate float semantics.

Reproduce using `bash run.sh /absolute/path/to/archimedes`. Uses a disposable
working directory, no writes to source fixture directories.
