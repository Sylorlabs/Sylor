# Local Archimedes history

An edition-2027 native Sylor application can import `std:archimedes_history`
to learn when a particular implementation pays for itself on a device. The
library combines paired observations with the existing runtime evaluator in
[`ARCHIMEDES_POLICY.md`](ARCHIMEDES_POLICY.md). The application supplies the
implementations, experiments, compatible state transfer, and the safe points
where a change can happen.

## Application integration

1. Make a `HistoryScope` with six positive opaque integers for the user, app,
   device, workload, and the two implementation revisions. Include the
   effective `ArchimedesPreferences` after player overrides, and the
   `ArchimedesMemoryHost` for the intended run. Construct state with
   `archimedes_history_new(&scope)`.
2. Supply paired `HistoryTrial` durations in microseconds to
   `archimedes_history_observe`. Measure both variants for the same unit of
   useful work and check their results. Include incremental initialization in
   `startup_us` and migration, discarded work, and handoff in `switch_us`.
   Supply policy evidence representative of the same operating conditions,
   including frame tails and missed frames when the application presents frames.
3. Call `archimedes_history_decide` with current evidence for both paths and a
   `HistoryHorizon`. Forecast useful remaining work units and the wall time
   available for the session. Supply the current startup, switch, and rollback
   cost estimates, and the peak system and graphics footprint through activation,
   including overlap if both variants hold resources simultaneously.
4. At a safe point, act on `switch_now` or `rollback_now`. For the corresponding
   deferred actions, reevaluate with fresh evidence at the next safe point
   during normal execution. `seek_alternative` calls for an application policy
   decision because the supplied choices or inputs cannot support a history
   decision. The library returns actions synchronously and performs no pauses.

The runtime evaluator guards behavior, visible quality, protected latency and
smoothness metrics, and memory caps. A fresh guard failure while the candidate
is active calls for rollback when a valid baseline is available. Activation
must also fit the caller's peak estimate under the same memory budget.

## Learning and controls

The window holds the seven newest valid trials. Automatic entry requires five
trials and a positive latest trial. It multiplies the lower quartile of saved
microseconds per unit by the useful remaining units, then subtracts the larger
of the forecast activation cost and the maximum activation cost in the window.
The conservative net saving must exceed the default 1 ms margin, and activation
must fit in the remaining wall time. Estimates should cover a stable unit of
work and include the full incremental costs. Trials accept 1 to 1,000,000
work units and durations from 0 to 1,000,000,000,000 microseconds. A horizon
can have zero remaining work units or time.

For economic rollback, the upper quartile must indicate sustained slowdown.
Remaining savings from leaving the candidate must cover rollback and the
configured margin, and rollback must fit the remaining wall time. Entry costs
are already paid at that point. This asymmetry lets a single noisy trial
prevent a new entry without repeatedly undoing an active implementation.
`HistoryDecision` reports the evidence count, a reason, the underlying policy
reason, and the transition's estimated net microseconds when evaluated.

- `learn = false` prevents observations, history-based decisions, and file I/O
  through load and save. `archimedes_history_new` discards memory state and
  `archimedes_history_reset` also erases the explicit record. Reset remains
  available after opting out.
- `persist = true` enables explicit load and save. Memory-only learning is the
  default. `auto_switch = false` allows observations while keeping automatic
  selection on the baseline.
- `selection` can prefer either variant independently of learning and automatic
  selection. Manual selection takes precedence over economic estimates and still
  uses fresh hard guards and safe points. The reference profile continues to
  apply the runtime evaluator's reference rules.

Application settings should preserve these controls per user. Decisions compare
the supplied scope to the in-memory scope before using old samples. Load checks
every scope field exactly. Identity, implementation revisions, profile, quality
permission, performance tolerances, memory caps, protection request, and host
budget changes invalidate measurements from the prior scope. Economic controls
are applied to the current evidence whenever they change.

## Explicit local records

Pass a separate application-private file path per learning scope. Enable
`persist` explicitly before calling `archimedes_history_load` or
`archimedes_history_save`. Files contain the opaque scope, current bounded
samples and an accidental-corruption checksum, with a strict version and size.
A missing, stale, malformed or inaccessible file starts the supplied valid
scope with an empty window. Load with disabled persistence leaves memory alone.

Writes stage a mode-0600 record next to the supplied path, flush it, and rename
it into place after the full write. A conflicting pending file returns
`io_error` and leaves the existing record in place. Serialize operations for a
record and reserve its sibling `RECORD.pending` in an application-private
directory. After all writers stop, reset removes both files. Use opaque local
identifiers instead of personally identifying numbers. Records do not contain
input data or raw timestamps.

This is a small heuristic with caller-estimated inputs. Refresh measurements
when conditions change and use application-safe state transfer. The application
schedules trials, supplies measurements, manages OS resources, and serializes
access. The record format checks accidental damage and assumes a trusted local
directory. Publishing is atomic with respect to readers. Directory-entry
durability after power loss is outside the file contract.

## Native example and test

On macOS arm64, from the compiler checkout:

```sh
ZNC=/path/to/archimedes bash tests/run_archimedes_history.sh
```

The gate compiles real 2027 Sylor in ordinary and checked modes. It runs the
example and deterministic tests using only temporary files. The example times
two CPU implementations of the same integer sum, verifies matched outputs,
trains with actual paired timings, and replays its recommendation from disk in
a fresh process, then executes the selected variant and verifies its result.
To run it outside the gate, compile `main.syl` from
[`examples/archimedes_history`](../examples/archimedes_history) using a current
native compiler, then call the result with `train PATH`, `replay PATH`, or
`reset PATH` in a private directory. The CPU example uses neutral frame metrics
and illustrative resource estimates. Use the example to verify the data flow on the current device.
