# Archimedes runtime policy

The `std:archimedes` module evaluates measured candidates, budgets, and memory
protection requests. It is pure Sylor with no UI, persistence, or operating
system dependencies. The host supplies evidence and applies the returned
decision. A planned memory amount expresses feasibility within the supplied
budget. Actual allocation and availability remain the host's responsibility.

## Preferences

Start with `archimedes_default_preferences()` for first-party defaults. A
developer can set fields on that value. Apply a player's choices with
`archimedes_resolve_preferences(developer, player)`. A player override applies
only when its group flag is set. The groups cover profile, visual quality,
performance allowances, memory caps, and protection range. Start an override
with `archimedes_no_overrides()`. Invalid effective values fail validation.

The default profile is `performance`. It requires equivalent observable
behavior and appearance. It allows zero regression in each protected measure.
All four measures use a smaller-is-better convention.

| Measure | Unit |
| --- | --- |
| Median presented frame time | Microseconds |
| 99th-percentile presented frame time | Microseconds |
| Input latency | Microseconds at the same chosen quantile for both samples |
| Missed-frame rate | Parts per million |

Provide `ArchimedesEvidence` for the current implementation and candidate from
the same workload, measurement window definition, and presentation conditions.
Set `comparable` after qualifying the evidence. The module consumes reported
values directly. Measurement confidence and sampling belong to the host.
Frame times must be positive, the tail must be at least the median, and missed
frames must lie between zero and one million parts per million. Energy evidence
is optional. When supplied for both candidates, it must use the same work
interval and is compared in microjoules.

## Selection

Call `archimedes_evaluate(preferences, host, current, candidate)`. Its result
contains a choice, a reason, and whether each memory footprint fits. A candidate
must fit the effective budget. A behavior change defeats performance, balanced,
and reference selection. Visible changes require an explicit preference.

- `performance` takes an eligible measured performance improvement. With the
  default allowances, every protected measure must hold or improve. An
  efficiency-only choice also requires all protected measures to hold.
- `balanced` keeps the same performance protection by default. An explicit
  allowance lets an efficiency gain justify a loss up to that allowance in the
  affected measure. A loss above any allowance still rejects the candidate.
- `reference` selects an eligible reference even when it runs more slowly. It
  keeps the current eligible reference when one is active and asks for a
  reference when none is eligible.

An efficiency improvement reduces at least one compared resource without
increasing another. On shared memory the comparison uses the combined
footprint. On discrete hardware it compares system and graphics memory
separately. Energy participates when both samples measured it. An eligible
candidate can also restore policy compliance when the current implementation
falls outside the constraints. The host can use `need_alternative` when neither
implementation satisfies the policy.

## Memory budget

Report bytes as nonnegative 64-bit values. Host availability is the budget
available to the app after any host reserve, including its existing footprint.
A zero preference cap inherits host availability. A positive cap narrows it.
Memory footprints include disjoint system and graphics charges, counted once.

- For shared memory, set `shared` to true and `available_graphics_bytes` to
  zero. Graphics consumes the same pool as other app memory. An optional
  graphics cap further limits the graphics share of that pool.
- For discrete memory, provide separate system and graphics availability.
  Each footprint component must fit its own effective budget.

Under a shared 8 GiB cap, 6 GiB of system use plus 2 GiB of graphics use fits.
6 GiB plus 3 GiB exceeds the cap. On a discrete host, both values can fit when
system and graphics each have enough capacity.

## Protection and notices

The protection request has a minimum system budget and a preferred upper
amount. Set both to zero to leave protection unset. Otherwise the minimum
must be positive and the preferred amount at least the minimum.
`archimedes_protection(host, preferences)` reports what is possible and what
the plan can use. A request for 16–32 GiB is feasible at 24 GiB. With only
12 GiB available, it reports 12 GiB possible and a planned amount of zero.
An 8 GiB cap can further reduce the possible amount. The reason distinguishes
a host shortfall from a configured cap and identifies when both apply.

Use `archimedes_protection_reason` and `archimedes_protection_action` for the
diagnostic and suggested action. Start notice tracking with
`archimedes_notice_start()`. Keep the state returned by
`archimedes_protection_notice` with the request. Its `warn_quietly` signal
fires immediately on a new denial. Its `prompt_pending` signal defers the
prompt until the host reports a natural break. At that break `prompt_now`
fires once, so the host can present a nonblocking prompt. A feasible or
withdrawn request clears notice state. A changed request or denial cause
starts a new notice.

Run `bash tests/run_archimedes_policy.sh` with `ZNC` set to the native compiler
to execute the edition-2027 policy tests in ordinary and checked safety modes.
