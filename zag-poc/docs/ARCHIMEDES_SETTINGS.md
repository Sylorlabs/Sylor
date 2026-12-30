# Headless Archimedes settings

Import `std:archimedes_settings` in an edition-2027 Sylor application. A
first-party panel, a Kintsura panel, or a replacement UI can use the same
settings, resolution and notice structures. The service has no GUI dependency.
It layers application defaults and explicit player choices over the policy in
[Archimedes runtime policy](ARCHIMEDES_POLICY.md).

## Developer and player settings

Begin with `archimedes_settings_defaults()` and set the application's values.
Begin each player's settings with `archimedes_settings_player_defaults()`.
Player policy groups override the matching developer groups when their flags
are true. A group with its flag cleared inherits the current developer value.
The groups cover priority, protected performance allowances, RAM caps, and
the protected system memory range. Quality and OS guarantee requirements
have separate override flags.

| Setting | Effect |
| --- | --- |
| Reference quality | Selects an eligible reference implementation even when it is slower. |
| Indistinguishable quality | Requires equivalent behavior and appearance. This is the default. |
| Reduced quality | Allows visible differences when the developer authorizes them with `defaults.policy.allow_visible_quality_loss`. An unauthorized request resolves to indistinguishable quality and includes a user-facing explanation. |
| Performance priority | Protects all measured performance metrics by default and considers faster eligible candidates first. |
| Balanced priority | Uses the same initial protection and can accept a requested tolerance when an efficiency improvement justifies it. |
| Smoothness | Uses existing tolerances for median, 99th-percentile frame time, input latency, and missed-frame rate. All default to zero regression. |

Set quality through `quality_set` and `quality`. The nested generic policy
quality override is reserved. Use `performance` or `balanced` as the priority.
Reference quality temporarily takes precedence while preserving the player's
chosen priority for other tiers. All tiers preserve equivalent behavior.

## RAM and protection

Build a `SettingsHost` with the budget available to the app. On a shared
device set `shared = true` and report zero separate graphics availability.
On a discrete device report the separate system and graphics budgets.
Initialize this report with `archimedes_settings_observed_host`. The output
from `archimedes_settings_resolve` contains the requested settings and the
effective budget.

The runtime uses three distinct forms of memory information:

- **Policy budget.** The effective selection rule is the smaller of available
  resources, configured caps and actual installed OS limits. Candidates
  must fit this budget. Shared system and graphics charges are combined.
- **Observed use.** An application can report a current footprint and receive
  `observed_over_budget`. The report may be refreshed as conditions change.
- **OS guarantees.** Report platform support separately from confirmed,
  installed OS cap amounts or reserved floor bytes. A capable platform
  without a confirmed matching limit returns `unconfirmed`. An observation
  that contradicts an asserted installed cap also returns `unconfirmed`.
  An ordinary memory availability report leaves OS support unset.

A zero cap inherits availability. Set the protected minimum and preferred
upper amount as a range in bytes. With 12 GiB available and a request for
16–32 GiB, the resolver reports a 12 GiB possible amount and no planned
reservation. An 8 GiB cap narrows the possible amount to 8 GiB and the denial
identifies both constraints.

The requesting application chooses whether to require OS confirmation for
caps or the protected floor. The default uses the policy budget and allows
a feasible planning floor. A required unsupported or unconfirmed guarantee
closes the selection gate. An infeasible protected range also closes the
gate and includes the reason and suggested action from the runtime policy.
A game can continue its existing play loop and handle a different eligible
implementation or an adjusted request at an application safe point.
`archimedes_settings_evaluate` returns the underlying policy decision and a
`candidate_allowed` flag that also accounts for the settings gate.

## Notice lifecycle

Store a `SettingsNoticeState` per live settings session. Pass the resolved
status and the host's natural-break flag to `archimedes_settings_notice`, then
retain the returned notice state. A new denial produces immediate
`warn_quietly` status. The explanation, supported amounts, and suggested
action are available immediately. A pending notification sets `prompt_now`
once at a caller-supplied natural break. The app decides how to show it
without pausing play. A resolved episode clears its notice state.

Use the status helpers for explanation strings from the same headless API.
`archimedes_settings_protection_reason` and
`archimedes_settings_protection_action` explain a budget denial.
`archimedes_settings_guarantee_help` distinguishes capability from an
installed guarantee. `archimedes_settings_quality_help` explains a rejected
quality tier.

## Persistence

Select an absolute path in an application-private directory and a
`SettingsScope` of positive opaque app, user and device IDs. Use a distinct
path for each scope. Only explicit calls to `archimedes_settings_load`,
`archimedes_settings_save` or `archimedes_settings_reset` access that path.
Developer defaults, live platform evidence and notice state are supplied by
the host and stay out of the player record. A missing record leaves the
caller free to start from inherited settings. A failed load preserves the
caller's current value. Reset stores inherited groups for the current scope.

The native file adapter loads bounded, versioned records, checks scope and
accidental damage, and rejects nonregular files and leaf symlinks. Publication
stages a private mode-0600 record, flushes it, and renames it into place. Save
refuses to overwrite a malformed record or one belonging to a different
scope. Reserve the sibling `RECORD.pending`, and serialize operations for
each record. A conflicting pending file preserves the prior record. After
writers stop, the host can clear an orphaned staging file in its private
directory. Directory-entry durability after power loss is outside the file
contract.

## Game simulation

From [the example directory](../examples/archimedes_settings), build with a
current native macOS arm64 compiler:

```sh
"/absolute/path/to/archimedes" main.syl --target macos-arm64 \
    --no-zagd --no-foreground-cache --no-analyze -o settings-game

./settings-game request "/private/settings-directory/player"
./settings-game play "/private/settings-directory/player"
./settings-game adjust "/private/settings-directory/player"
./settings-game play "/private/settings-directory/player"
```

The game models a shared 12 GiB device. The saved request asks for
16–32 GiB under an 8 GiB cap. The first run presents quiet status on turn 1 and
a nonblocking prompt at the turn 5 round break. The adjusted settings allow
the compact path with an explicit 20 microsecond frame-tail tolerance. Both
runs finish all ten turns, unlock the gate on turn 5, and finish with energy
180. The example uses modeled timing and memory evidence so it can exercise
the settings independently of the host's GPU and memory size.

Run `ZNC=/absolute/path/to/archimedes bash tests/run_archimedes_settings.sh`
from the checkout. The native file adapter and example are tested in ordinary
and checked safety modes on macOS arm64.
