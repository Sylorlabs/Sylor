# Separate reservation, copying, and checked direct ELF encoding

Both versions run two encode passes and return the same contiguous image
bytes. Roles in one native Linux x86-64 seed-built ELF:

- **stock:** unchanged encoder and writer including the old reserve.
- **exact:** old encoder/copy, with exact final capacity.
- **checked-copy:** same scoped preflight and label/owner guards as direct,
  but emits pass 2 to a separate exact text owner before copying that text.
- **direct:** writes pass 2 right into the final image with correct
  text-relative PC; no separate finalized text allocation or copy.
- **aa0/aa1:** two labels entering the stock role, for noise context.

The source is strictly checked beforehand. Each process preloads the real
pinned parser/effect/ZIR frontend and 53 extracted actual native owners,
runs the same optimization pipeline, then holds the fixed instruction
and data owners equally for every mode. Time warm encode, label checking
where applicable, ELF final assembly and release, with a cheap
length/first/last sentinel per repetition plus logical allocator counts,
not parse/optimization, file I/O, ELF execution or a byte digest. The exact
byte check and native exit42 run are done separately on every workload.
Live allocator byte delta after each timed batch is zero. Counts are
logical allocations, not RSS or mapped memory. Raw and selection variants
are related workloads, not independent products. The 65,536-ret padding
stress is a deliberately artificial scale contrast, not an ordinary
compiler-input benchmark. The tiny and independently guarded division
callers are unpadded checks.

CPU: AMD EPYC 9V74, pinned logical CPU2, GCC is not part of this experiment.
Six roles rotate through positions across eighteen blocks per case, with
matched repetitions per workload. See `paired.csv.gz` and `evidence.json.gz` for raw paired observations, separate
thread CPU/wall, and A/A. A/A median deviates by up to ~15% and individual
pairs more, so do not interpret a few-percent difference as strict
non-regression. One-sided 13th order statistics are descriptive per
fixture, not simultaneous protected-performance certification.

On the three production-derived images, direct used 15–26% less paired
thread CPU than checked-copy (15,658 / 15,542 / 15,460 final text bytes no
longer moved; also one fewer logical allocation). The current checked
direct implementation did **not** beat the cheaper exact-capacity control:
CPU medians of paired direct/exact were 1.103, 1.025 and 1.060; the padded
stress was 1.328. All six medians exceed 1. Compared with checked-copy, the
padded and tiny cases do not prove non-regression. Reserve-only always
removed one logical allocation over stock, but its timing varies.
Differences between the checked group and exact also include distinct
validation passes and allocation lifetimes; don't attribute all time to
one operation. No setting or production path changed. A future design
should reuse an already trusted label/owner authority, not just drop
validations or promote because bytes moved fell.

```sh
python3 -B prepare.py /path/to/pinned/Sylor/zag-poc /path/to/research/zag-poc/tests /new/work
python3 -B verify.py /new/work/zag-poc /new/paired.csv --cpu 2
```
