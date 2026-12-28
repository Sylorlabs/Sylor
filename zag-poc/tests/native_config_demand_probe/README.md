# One value from a fully validated flat configuration

This is a source-derived native demand experiment, not a new compiler
pass, benchmark promise, general skip-validation rule, or a published
Sylor change. The library is actual pinned `std/config_flat.syl` at
`b287e04fe118595f577f877fae29f70bb87a8133`. The original service-style
fixture is from its checked-in `tests/config_log_services.syl`.
The use case is a caller who observes parsed OK/status/count/error
line and exactly one dynamic key's found bit and borrowed value. It
never observes or shares the private output table, needs only this
one read, and keeps the input alive and unchanged until the result is
consumed. Those are admission conditions, not guarantees for arbitrary
existing calls.

Ordinary Sylor materializes the original complete bounded table with
the actual unmodified `config_flat_parse_bounded`, then calls the
actual `config_flat_find` on success. The generator extracts the pinned
parser body and replaces only table materialization and its consumer:
retain the chronological keys for duplicate checks, capture the
matching slice once, return it only on final success. No prefix
acceptance. Invalid keys still do not match; duplicate wins over
capacity on the same valid line, malformed wins before duplicate
check, and an earlier arbitrary hit cannot mask a later invalid line
or wrong capacity. No change to parsing rules, validation order, or
borrowed-value ownership in the admitted case. Scratch allocation is
a precondition; this does not preserve observing workspace allocation
or table prefix writes on failure.

The independent C++ model is ordinary C++20 with two roles from one
translation unit and GCC `-O3 -march=native -flto`; nothing prevents
inlining, constant propagation or dead-store elimination. Input and
query are dynamic. GCC post-LTO still retains full value/line metadata
stores and the later lookup in the ordinary model, so we did not
mistake something it already does for an opportunity. Both languages'
selected programs deliberately demonstrate the **same** algorithmic
change. Neither demonstrates a language speed win; no timing
campaign was run.

## Evidence and decisive limits

* 320 untimed native outputs across 80 cases matched an independent
  Python exact-byte/status oracle: 4 program paths, first/middle/last
  and missing queries, malformed and duplicate after an earlier match,
  precedence collisions, invalid queries, value/key/entry/input limits,
  empty values, raw non-UTF-8 bytes, native reserved statuses.
* Actual Sylor machine output has 40-byte record stride and stores
  the key, value, line in the stock path; actual selected path has
  16-byte key-only stride and no post-validation find call. At 128
  slots the record payload space contracts 5,120→2,048 bytes (not
  measured whole-process RAM, allocation overhead, or RSS). GCC's
  emitted stack reservations were 5,192 and 2,152 bytes respectively.
  See `machine.json` for verified binary addresses, exact executable
  digests and post-LTO witnesses.
* Independent source work model at 128 unique items: 128 value
  slice and 128 line commits in baseline; selected may update one
  caller result, rather than materializing those per-record items.
  **Both still make all 8,128 duplicate comparisons.** For a successful
  last-key demand both do 128 exact query equality probes, only moved
  into validation in selected. For an early-hit late duplicate
  candidate makes one speculative query probe where baseline makes
  zero, and exposes no value. This is output/extra-pass work removal,
  not fewer validations or a claim of large runtime gain.
* No general specialization decision yet: need exact final AST/call
  identity, private region/non-escape, complete demand set, unchanged
  diagnostic precedence, input/borrow lifetime and full fallback.
  If no durable winner after late-rejection and one/tiny/many-query
  holds, keep ordinary table protocol. Demand with several later
  consumers may be worse; do not reparse whole config once per query.
  The next step is a separate demand/profitability decision, not
  further tuning this pilot.

## Reproduce

Use a fresh external scratch area and the pinned checkout's original
`znc` seed. No full compiler build is required. From this directory:

```sh
python3 -B prepare_sylor.py "$PIN" "$NATIVE" --cpu 2
mkdir "$CPP"
cd "$CPP"
g++ -std=c++20 -O3 -march=native -flto -fdump-tree-optimized "$SOURCE/control.cc" -o control
cd "$SOURCE"
python3 -B verify.py "$NATIVE/config-demand" "$CPP/control" "$EVIDENCE" --cpu 2
python3 -B machine.py "$NATIVE/config-demand" "$CPP/control" "$CPP/"*optimized
```

`SOURCE` is this directory's absolute path, `PIN` its pinned `zag-poc`
checkout, CPU 2 is an available host CPU. Machine inspection is pinned
to the exact tested outputs; a different toolchain/layout needs a fresh
disassembly audit, not an exception to the digest check. The inspected
GCC version is GCC 14.2.0 Debian 14.2.0-19. No ELF is included.
