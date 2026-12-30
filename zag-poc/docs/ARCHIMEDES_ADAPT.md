# Adapting a running native Sylor application

[`examples/archimedes_adapt`](../examples/archimedes_adapt) is an edition-2027
macOS arm64 example. The app starts with a native implementation, serves
verified batches while an Archimedes child prepares a faster machine-code
variant, and chooses between the implementations at batch boundaries.

## Run the example

Use a trusted, current macOS arm64 Archimedes build. Build the host app with
Archimedes off so the embedded worker and the starting app contain the same
source recurrence under different machine-code policies. Run these commands
from the example directory:

```sh
"/absolute/path/to/archimedes" main.syl --target macos-arm64 \
    --archimedes=off --no-zagd --no-foreground-cache --no-analyze -o adapt-example

./adapt-example auto "/absolute/path/to/archimedes" "/private/run-parent/new-run"
./adapt-example rollback "/absolute/path/to/archimedes" "/private/run-parent/new-run"
./adapt-example off "/absolute/path/to/archimedes" "/private/run-parent/new-run"
```

Use an existing application-private parent directory and a new final directory
name. The app creates the final directory with mode 0700. It retires its known
files when the run finishes, including the compiler's transient semantic
record. For a checked app, build the host with `--safety=checked` and use
`checked-auto` or `checked-rollback` to request the same mode for the worker.

An absent compiler, an occupied work path, opt-out, failed validation, or
insufficient projected benefit leaves work on the baseline. The rollback
exercise deliberately presents a stale response token on the third candidate
batch. The app discards that result, recomputes the batch on the starting path,
and finishes there.

## Preparation and admission

1. The host verifies a batch before creating files or starting a compiler.
   Its build embeds the exact `worker.syl` source and project manifest. The app
   stages them exclusively, marks them read-only, and launches the explicitly
   selected compiler with a fixed argument list and empty environment. It
   continues completing batches until the compile is collected.
2. The compiler child uses `--archimedes=performance`. The host requires
   successful exit and a single report of one promoted loop in that mode.
   The recurrence is the worker's only eligible promotion. Before using the
   artifact, the host opens it without following a leaf symlink, checks that
   it is an executable arm64 Mach-O regular file within the size limit, and
   makes it read-only and executable by its owner.
3. The app runs seven paired trials, alternating order. Each worker trial
   includes process launch and collection. The history evaluator charges the
   full time spent on preparation and qualification to switching, even when
   preparation overlapped baseline work. It also subjects the slowest worker
   batch to the fastest trial baseline's completion bound. The memory
   numbers in the policy call are application estimates for this example.
4. Each worker is a fresh native process for one batch. Its response is
   exactly 40 bytes with the protocol ID, seed, iteration count, token, and
   result. The host checks the exit status, exact size, identity fields,
   elapsed time and value before committing the response. A mismatch or
   latency failure retires the worker path and recomputes the batch natively.

The build and worker are children of the app. Fork and exec use explicit
arguments. The supervisor caps captured output, supervises the compile with
a three-second deadline and each worker with a 500 ms deadline. It sets
Darwin CPU and file-size limits and reaps a child on completion, error, or
cancel. The app samples live child resident memory at each supervision poll
and cancels above 256 MiB for the compiler or 64 MiB for a worker. Darwin
returned `EINVAL` when setting a finite address-space limit on the tested
host. RSS sampling protects at poll boundaries, with possible transient peaks
between polls.
Use `adapt_cancel` for early cancellation while a child is running. This is
a supervisor for trusted local source and tools. Keep the work directory
private, the compiler path trusted, and the application single-owner for
the duration of the run.

## Equivalence check

For `M = 2^24`, the worker computes `f(x) = (33x + 17) mod M` once per
iteration. Its input starts in `[0, M)`, which the mask preserves. The
largest multiply-add is `33(M - 1) + 17 = 553648112`, within signed 32-bit
range. The app independently computes `f^n(x)` by composing affine maps
modulo M. Composition maps `(a, b), (c, d)` to
`(ac mod M, (ad + b) mod M)`. Repeated squaring and applying the set bits of
`n` produces the correct iterate by induction on those bits. All arithmetic
in this oracle fits signed 64-bit range because each coefficient is below M.

The two implementations use this proof for the mathematical result in the
admitted domain. Candidate provenance comes from the trusted compiler
invocation, staged source, report, and artifact validation. Each actual
machine-code batch must match the independent oracle. The example covers
this recurrence and its batch protocol. Compiler-wide verification, IPC for
arbitrary application state, and hardware memory enforcement are separate
integration work.

## Verification

From the compiler checkout on macOS arm64:

```sh
ZNC=/absolute/path/to/archimedes bash tests/run_archimedes_adapt.sh
```

The gate uses temporary projects and real processes in ordinary and checked
modes. It exercises automatic switching, rollback, opt-out, an absent or
failing compiler, an occupied work path, child output caps, sampled memory refusal, cancellation and timeouts. All paths produce the same expected committed batch digest.
