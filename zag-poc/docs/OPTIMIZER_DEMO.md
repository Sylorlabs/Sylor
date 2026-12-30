# Frostline Observatory

Clear the frozen observatory window to unlock a gate at exactly 60% cleared.
The same eight brush inputs drive four policy replays. The native program
selects a renderer, commits each input in order, and prints the state seen
by the game. It runs from the terminal and needs no GUI, external tools at
runtime, or access to player settings.

## Run it

From `examples/optimizer_demo` on an Apple Silicon Mac, use a current
edition-2027 compiler.

```sh
"/absolute/path/to/archimedes" main.syl --target macos-arm64 \
    --no-zagd --no-foreground-cache -o /tmp/frostline

/tmp/frostline smooth
/tmp/frostline fps
/tmp/frostline memory
/tmp/frostline host-guarantee
```

| Replay | Decision |
| --- | --- |
| `smooth` | The median command cost improves, but the frame tail increases. Default smoothness protection keeps the reference renderer. |
| `fps` | The player explicitly allows 210 virtual microseconds of frame-tail regression. The span renderer qualifies, waits for a safe point, and passes the budget at frame 3. It draws the 59% and 60% frames. A larger restore burst at frame 5 triggers a rollback at the next safe boundary before frame 6. |
| `memory` | The modeled host offers 12 GiB on one shared pool. The player asks for a protected 16–32 GiB with an 8 GiB cap. The budget can consider up to 8 GiB, so the request is denied with no planned or guaranteed reservation. |
| `host-guarantee` | The adjusted 6–12 GiB request permits an 8 GiB plan. The replay host supplies no installed OS guarantees, so the requested cap and floor guarantees still prevent admission. |

All four replays open the gate on input 4 and finish at 80% cleared after
input 8. The memory replays issue quiet status before the first frame and
show a prompt at the round break after input 4. Input 5 arrives next.
To address an infeasible range, lower the minimum or increase both the
available memory and the cap. To address an unavailable guarantee, use a host
that supplies confirmed protection or explicitly accept a planning floor and
selection-only cap.

## What the controller does

- `std:archimedes_settings` resolves developer defaults, player overrides,
  the shared device report and the required host assurances. Both denial
  replays keep the FPS preference, so the candidate would otherwise be
  eligible. The controller checks the settings gate before using any
  history decision.
- `std:archimedes_history` receives five matched pairs from real executions of
  the two renderer functions in this program. Each pair contributes a window
  of five frames. The decision includes a fixed model charge for setup and
  dispatch, a remaining-session budget, and a shared activation footprint.
  The candidate's steady estimate is 5 GiB system plus 2 GiB graphics.
  Activation at frame 2 would need 5 plus 4 GiB and is refused. Frame 3 has a
  modeled activation peak of 5 plus 3 GiB, exactly the cap.
- The application owns the canonical cleared prefix and unlock state. Both
  renderers use that state and the same next brush interval. The reference
  visits each of the 100 pixels. The span renderer merges the interval and
  computes its ink sum directly. For a cleared prefix of length `n`, the
  sum is `10100 - n * (n + 1) / 2`. The app compares the selected result with
  the pixel scan and commits once. The frame 5 submission was in flight when
  the restore burst changed the tail estimate. The candidate stays within the
  memory budget through that submission, and the reference resumes from the
  same game state at the next boundary.

One software render command counts as ten virtual microseconds. Each window
has four warm operations and one restore operation. The median is the warm
cost and the nearest-rank 99th percentile is the maximum of the five. Input
state applies synchronously within the replay and missed frames are modeled
against a 2,000-virtual-microsecond deadline. No host timing, FPS, hardware
input latency or energy is measured. The replay runs an independent reference
scan as an oracle even on candidate frames. These statistics describe the decisions of the replay controller.

Footprints and host capabilities are replay inputs. The 8 GiB cap is a hard
rule for variant selection over those inputs. The program requests no OS
protection and makes no gigabyte-scale allocations. A production controller
must supply current footprint and platform evidence from its own host
integration. The demo keeps its history in memory. The settings and history
libraries provide separate opt-in file APIs. The
[Archimedes adaptation example](ARCHIMEDES_ADAPT.md) covers preparing a native
worker with the compiler during execution and qualifying it using live timing.

## Verification

Run the gate from the compiler checkout.

```sh
ZNC=/absolute/path/to/archimedes bash tests/run_optimizer_demo.sh
```

The gate builds and runs ordinary and checked native programs. It checks all
eight frame outputs against fixed expected states, input order, exact unlock
timing, budget denial, switch and rollback, and notice ordering. It compares
the complete transcripts between safety modes. Each test uses a temporary
project and an empty runtime environment.
