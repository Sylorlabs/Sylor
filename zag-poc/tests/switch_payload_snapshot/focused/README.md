# Selected-payload statement switches: allocation-init repair

Pinned live Sylor source: `b287e04fe118595f577f877fae29f70bb87a8133`.
This is a focused x86-64 raw-ZIR-verified AST-bridge research driver,
not the release CLI, full typed checker, self-build, or a default change.
Its emitted code copies the owned union's tag, dispatches, and copies only
the selected capture's exact known width into the **same existing reserved
frame block**, before original capture binding. No capture is aliased to
the original union. All transfer, dispatch, bindings and arm code outside
the candidate stay on the stock path.

The predecessor experiment's base path could free garbage: `PsPlan{}`
does not zero omitted fields in this source route. The repaired fixture
explicitly initializes `widths.data=null`, `widths.len=0`, and
`widths.cap=0`, and the common end frees only if cap is positive. The
planner's pre-allocation refusals cannot own storage; a refusal after one
arm was recorded and a full admission both own the buffer and use that
same release point. No early return from the statement emitter bypasses
it. The standalone lifecycle fixture poisons every field before explicitly
overwriting it and alternates 350 native no/partial/full allocation calls.
The real `mixed-lifecycle.syl` combines admit, early subject refusal,
post-allocation capture refusal, and admit in one lexical scope.
`strict-admitted.log` is a stock `znc check --strict` result, separate
from candidate driver assurance.

## Reproduction

From this directory, pass the clean pin checkout's `zag-poc`, the research
branch `zag-poc/tests/compiler_workload_probe/sylor_source_route.syl`, the
already-built **stock focused driver** (hash verified), and a new external
work directory. The focused driver can be recreated by placing its pinned
source at `selfhost/native/research_source_route.syl` in a private overlay
and invoking the pinned `znc` with `--no-zagd --no-analyze
--no-foreground-cache`; the named source input's path does not affect the
ELF's code here. Use a private copy of the pin, not the clean checkout, for
the overlay. The script records source/driver hashes and raw verification.
```sh
python3 reproduce.py PINNED_ZAG_POC FOCUSED_ROUTE_SOURCE STOCK_FOCUSED_DRIVER NEW_SCRATCH \
  --build-cpu 2 --check-cpu 3
```
Optional counts are `PS_TOTAL|admitted|legacy|mode_guard|subject|owner|layout|grouped|capture`.
`copy_runs.py` reports only static adjacent x86 `rsi -> rax -> rbp`
load/store pairs and simple frame prologues; it does not count runtime
loads, recognize every register promotion, or claim frame shrinkage.

## Verified results

The repaired driver built once in 318.739 seconds (not a compiler speed
measurement); its SHA-256 was
`355c29868e7087ad1d7450f1cbcfb6f46b7852df5b6662dd9f9a5d501c6e4c3b`.
`parity.csv` contains 60 native compiles and executions over 12 valid inputs:
stock, base, base-count, snapshot, snapshot-count. All native exit codes
are 42. Every base ELF is byte-identical to stock and every refusal routes
to the exact stock ELF; all four admitted fixtures emit changed code with
unchanged native results. Counts do not change the bytes emitted. The
direct-ZIR control remains zero-count, byte-for-byte identical. The
mixed-lifecycle snapshot counts are `2|2|0|1|0|0|0|1`, including the
late capture refusal. Refusal controls include raw capture escape,
grouped capture, unsafe owner, pointer-bearing layout, and unowned
pointer subjects.

The static copy runs in `static-copy-runs.log` show 9 contiguous copied
words becoming 1 for an uncaptured arm; the small capture path has
1-tag and 3-payload runs; the wide arm still copies all 28 payload words.
The observed frame prologues remain 168, 512 and 984 bytes respectively.
These are executable code observations, not timed runtime behavior.

## Scope and unresolved safety review

Only statement switches over exact by-value live locals or fresh literals
are even considered. Checked/dynamic/sanitized/object/v2 modes, unknown
or pointer payload layout, grouped captures, unsafe and opaque owner
effects, raw or escaped capture usage, and other unproved cases stay on
the legacy route. The focused driver is not a typed extent verifier.
In particular, a direct field validated by the capture filter can be
used in a larger aggregate consumer; inspect the native aggregate
field-assignment path, which takes its copy width from the **target**.
A promotion gate must require proven type and in-extent width for each
capture-derived consumer (including projection chains and aggregate
construction/assignment), or refuse the case, with strict type authority
and separate failure/cleanup controls. No malformed memory test was run.
Not a full compiler Node optimization: pointer-subject Node storage would
need independently justified held lifetime, immutable/frozen ownership,
exact post-expansion width and no observing the unselected storage.
