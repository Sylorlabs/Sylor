# Generic reader: retained GCC control and new Sylor field control

## Recovered source-only GCC control

The cloud reset removed the original binaries, raw samples and complete
reports. `reader.cc`, `oracle_driver.cc` and `campaign.py` were recovered
byte-for-byte from the earlier transcript and verified against their
original SHA-256 values in `source.sha256`. No timing campaign was rerun.
The following are **retained observations from the original tool outputs**,
not reconstructed raw measurements or a new data file.

GCC 14.2.0 at `-std=c++20 -O3 -march=native`, Xeon Platinum 8573C CPU3,
16 randomized balanced pairs per size. Ordinary by-value generic
`read_len<T>` had 1/8/32/128 early definitions; shared non-template
metadata helper had one in every case. Both modes gave byte-identical
full objects and linked ELFs at each size, no emitted reader symbols or
calls, and 4/73/432/1,831 identical collector .text bytes, respectively.
All 168 independent oracle outputs agreed. The one-type optimized
collector was exactly `movsxd rax,DWORD PTR [rdi]; ret`. That is the
machine-level effect a checked direct scalar projection seeks, not an
assertion of shared Sylor/C++ layouts or API.

| Distinct types | Wall ms medians, ordinary/shared | Paired shared-minus-ordinary ms (approx. 95% interval) |
| --- | ---: | ---: |
| 1 | 26.14 / 28.61 | +1.00 [−4.22, +4.30] |
| 8 | 34.33 / 32.22 | −1.89 [−6.52, +2.23] |
| 32 | 48.22 / 45.23 | −1.72 [−7.83, +1.92] |
| 128 | 125.93 / 99.69 | −30.08 [−37.26, −21.32] |

At 128, 14/16 pairs favored shared wall/user CPU, paired user CPU
−25.69 ms [−36.69, −17.73], RSS −1,968 KiB [−2,048,−1,920]. No speed
claim at smaller sizes, no runtime or code-size change. One separate
GCC diagnostic sample at 128 had both parsing reports at 0.04s and
optimization/generation figures 0.11s → 0.07s; not phase-level timed
causal isolation. Original now-unavailable `paired.csv` SHA
`3e4ac6846d5315c6a776d75731ead0761cffa63e80daa5596568617f0eae2d99`;
original now-unavailable `evidence.json` SHA
`a2e143b0951dc5a3fccfce27c8399647c958f21c58bf11e9b386e039f94ffa7a`.

For a future explicitly requested new campaign, run:
`python3 campaign.py /new/external/scratch --cpu 3 --blocks 16`.
This would generate new evidence, not regenerate the historical timings.

## Newly verified: one native direct projection counterfactual

Using the already-built exact b287e04 checked-in seed, compiled one
source `len-direct.syl` with `--strict --no-cache --no-zagd`. The only
change from collected stock `len-three.syl` is replacing the three
explicit requests with `a.len`, `b.len`, `c.len`. Exit42 still verifies
the three headers' lengths (121). The original published machine
report records 13 calls in main (3 make + 4 push + 3 len + 3 free).
The new actual ELF has 10 calls, preserving the 3 make/4 push/3 free
sequence. All three projected fields are at offset +8 from their
resolved bases. Normal stock machine output still differs by T: first
uses EAX plus i32 sign normalization, following two use RAX. There was
no comparison of dynamically observed memory traffic or runtime
latency. A direct projection cannot be justified by assuming one
universal load width. See `projection-report.json`.

Copy `len-direct.syl` into a scratch `tests/` directory with the exact
pinned `std/` alongside that directory, using the pinned project's
manifest. Compile with that same already-built seed. Verify exit 42
and `python3 projection-inspect.py DIRECT.ELF EXISTING_FIXTURE_MACHINE.JSON`.
Do not run a new full compiler build for this control.
