# Measuring the cost of choosing the wrong representation

The same finite-state relay contract has three implementation candidates:
raw replay, the ordered two-row tree, and the ordered event bitset. Each
timed executable maintains **one** representation, not all three. Trees
skip edits that preserve the full leaf transfer; bitsets skip same-class
edits. Raw samples are not visible under this contract, so only replay
stores raw history. The benchmark does not add a tree/bitset memory charge
for an unobservable copy.

Run from the repo root on Linux x86-64:

    python3 tests/hysteresis_summary_probe/check.py
    python3 tests/hysteresis_summary_probe/bench.py --cpu 1 --with-zag-native --csv /tmp/phase-default.csv
    python3 tests/hysteresis_summary_probe/bench.py --cpu 1 --cpp-arch x86-64 --csv /tmp/phase-generic.csv

The primary comparison uses the ordinary checked-in Zag CLI with CPU
selection left at default, and GCC 14.2.0 at `-O3 -march=native`.
An explicit Zag `--cpu=native` is a diagnostic paired in the same shuffled
rounds, not substituted for default Zag. The second run is generic Zag vs
`-O3 -march=x86-64`. The installed seed accepts `--cpu=native` and does
**not** accept `--cpu=x86-64-v3`, although the current source recognizes
that profile. This is not a rebuilt CLI measurement. Seed SHA-256:
`498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef`.

Xeon Platinum 8573C, pinned logical CPU 1, 12,288 pre-generated operations
per trace, two warmup rounds then 13 shuffled timed rounds. Compare the
same round across modes. Uses Linux raw monotonic clocks in both languages;
reports setup (allocation + initialization) and all edits/queries in the CSV,
and sums the two below. Process startup, trace loading and exact output
transfer are excluded. Every timed and warmup executable output matched
the independent Python chronological oracle. The separate correctness
suite covers two source mutants and bad inputs. These are synthetic traces
from one seed, one machine and one capacity; not hard performance floors,
nor a claim about apps as a whole. The timed samples are not training data
for an automatic policy.

| Trace | Queries | Default Zag replay / tree / events (ms) | Native-tuned GCC replay / tree / events (ms) | C++ lead on fastest strategy, paired median |
| --- | ---: | ---: | ---: | ---: |
| Read-heavy | 11,520 | 60.966 / 0.254 / 0.539 | 14.213 / 0.040 / 0.044 | 6.53× (tree) |
| Mixed | 6,144 | 31.701 / 1.391 / 0.929 | 8.275 / 0.173 / 0.152 | 6.06× (events) |
| Edit burst | 12 | 0.246 / 2.643 / 1.542 | 0.089 / 0.265 / 0.277 | 2.61× (replay) |
| Same class | 192 | 1.043 / 0.252 / 0.150 | 0.214 / 0.032 / 0.021 | 7.03× (events) |

The faster strategy within Zag was 236×, 32.7× and 6.24× faster than
Zag replay on read-heavy, mixed and same-class traces (paired medians).
It would be misleading to compare those values with C++ replay alone.
The representation order is the same between languages on these cases;
there is no unconditional winner. On the burst, the compact candidate
itself is about 6× slower than replay in default Zag. Don't promote it
under a policy that protects that case. Generic C++ still led on all four
regimes (5.80×, 5.79×, 2.58× and 5.94× paired medians), so enabled ISA
alone doesn't account for the compiler gap.

In emitted Linux seed code, default `leading_zeros` uses BSR, but
default `trailing_zeros` uses a one-bit-at-a-time shift loop. The same
code compiled with `--cpu=native` emits TZCNT. In paired rounds, native
Zag events improved 1.18× on read-heavy, 1.41× on mixed, 1.67× in edit
bursts, and were flat on same-class edits. The host profile may change
other lowering, so those differences aren't a one-instruction attribution.
Native events still did not beat the best C++ path. A concrete next
compiler diagnostic is an isolated baseline BSR/BSF zero/nonzero test
rather than assuming the rest of the gap is bit scanning. A concrete
next language test is an independently checked plan selector that
can retain plain replay for edit bursts and decline the bitset if the
transition is neither identity nor constant. Confirm on unseen workloads
before allowing any selection by default.
