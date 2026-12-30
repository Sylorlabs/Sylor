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
exercise presents a stale response token on the third candidate batch if
live qualification admits the worker and the first two batches complete
within the watchdog bound. The app discards a stale or late result,
recomputes that batch on the starting path, and finishes there.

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
arguments. Only the child establishes its group. It must succeed before
executing the tool. Cancellation also addresses the child directly during
startup. The supervisor can distinguish child launch failures by exit code.
Group setup uses 121, output and error redirection 122 and 123, resource
limits 124, working directory 125 and execution itself 127.
The supervisor caps captured output, supervises the compile with
a three-second deadline and each worker with a 500 ms deadline. It sets
Darwin CPU and file-size limits and reaps a child on completion, error, or
cancel. The app samples live child resident memory at each supervision poll
and cancels above 256 MiB for the compiler or 64 MiB for a worker. Darwin
returned `EINVAL` when setting a finite address-space limit on the tested
host. RSS sampling protects at poll boundaries, with possible transient peaks
between polls. Darwin may stop reporting RSS while the child is exiting.
A missing sample starts a 64 ms monotonic observation window and preserves
the last measured peak. The supervisor continues checking the wall deadline,
draining output, and attempting to reap the child. A successful reap retains
its wait status even if the last sample was missing. If the child is still
unreaped after the observation window, the supervisor stops it with an I/O
error. Output EOF alone does not end supervision.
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

The gate runs the normal example with live timing in ordinary and checked
modes. It accepts either a verified switch or a baseline decision and checks
the same committed digest on both paths. It also covers opt-out, absent and
failing compilers, an occupied work path, child output caps, sampled memory
refusal, cancellation, and timeouts.

Separate fixture binaries replace the timing module at build time in a
private copy. They still build and seal the native worker, run all seven
paired trials, validate their real outputs, and call the same history policy.
The fixtures supply deterministic admission times for rejection and switching
and inject an over-bound worker time to exercise the completion watchdog.
The stale-token case checks rollback after exactly two committed worker
batches. If live supervision ends an attempt earlier, the gate verifies the
fallback and retries the required witness with a fresh build, up to three
attempts. It repeats the fixtures twice per safety mode by default.
Set `ARCHIMEDES_ADAPT_TEST_ROUNDS` to a value from 1 through 5.

The normal example always uses measured timing. Fixture times establish
policy behavior and provide no performance measurement.

## Keep a local profile across launches

Pass separate absolute paths for the history and player settings in an
application-private directory. Supply positive opaque decimal IDs for the
local user, app and device, and a positive deployment revision. Use at most
18 digits per value. Allocate a separate record for each user, app, device
and workload. For this example, ordinary and checked builds are distinct
workloads. Bump the revision whenever either executable implementation, the
trusted compiler, or the experiment changes. Reserve each record's
`.pending` sibling and serialize runs or settings operations on each record.
Use distinct paths for both records and their pending files. The example
rejects identical record arguments and either exact pending sibling as
the other argument.

```sh
./adapt-example auto "$compiler" "$private/run-1" "$private/history" "$private/settings" 11 22 33 41
./adapt-example auto "$compiler" "$private/run-2" "$private/history" "$private/settings" 11 22 33 41
./adapt-example settings-reference - - "$private/history" "$private/settings" 11 22 33 41
./adapt-example auto "$compiler" "$private/run-3" "$private/history" "$private/settings" 11 22 33 41
./adapt-example settings-inherit - - "$private/history" "$private/settings" 11 22 33 41
./adapt-example reset - - "$private/history" "$private/settings" 11 22 33 41
```

The settings commands preserve other player overrides. Reference retains
the native baseline. Reset clears history and its pending file. The settings
record stays in place. `off` serves the baseline without opening either
record. A run without profile arguments uses the existing in-memory example.
The profile runs without a UI or network connection.

An exact history scope match can shorten a successful admission to two
verified live comparisons in opposite execution orders. The fastest current
baseline must still bound the slowest current worker, and the current
preparation and qualification cost still has to pay back over the remaining
batches. If the abbreviated verdict is inconclusive or unfavorable, finish
the seven comparisons before deciding. Any invalid result ends qualification.
Each committed candidate batch still passes the same oracle and completion
watchdog. Savings estimates from stale records are excluded. History is saved
after the service batches complete. If the worker rolls back during service,
the app discards that run's observations and retires the saved record only
if it loaded successfully for this exact scope. Stale and pending records
stay in place. The next launch must complete seven comparisons for the affected
scope. A filesystem failure while retiring the record is reported. Setup and
collection of a fresh native worker still happen on every launch.

The example queries installed physical RAM on Apple Silicon and derives a
conservative application policy allowance of one sixteenth, bounded at
512 MiB. This is an estimate based on installed capacity. It does not measure
free memory or install a system-wide cap or floor. The preflight adds 32 MiB
of headroom to sampled host RSS and budgets the full compiler or worker RSS
cap for each phase. Check the effective player cap and protection gate before
starting preparation, before qualification and before each candidate service
batch. The supervisor samples child RSS and retains the limits documented
above. This profile cannot confirm OS caps or reservations. Requests for those
guarantees, inaccessible device measurements and restrictive settings keep
service on the already-running baseline. That baseline provides validated
results and may itself exceed a requested memory policy.

The adaptation gate also verifies profile reuse, the saved reference override,
opts out with an existing record, rejects live slowdown despite favorable
saved observations, excludes a stale deployment revision and verifies reset.
It also checks seven fresh comparisons after both cold and warm rollbacks,
preserves stale records and pending files on rollback, and rejects argument
collisions without altering existing data. Its profile fixture supplies
deterministic timing to real native workers.
