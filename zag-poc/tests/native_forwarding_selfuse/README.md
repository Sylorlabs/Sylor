# Time the real encoder on captured Sylor instructions

Run `bash replay.sh <pinned zag-poc> <new output directory> <CPU>`. This
builds two focused drivers from the pinned source using the checked-in seed;
it is not a full CLI rebuild or bootstrap. Capture uses untouched
`lower_program` on the pinned import-free example sources, keeping the
exact 48-byte native instruction records and static data. Both test
executables use the pinned `encode_with_labels` and ELF writer. They differ
only in the experimental structural forwarding choice at code generation;
they are separate host images, not a same-image toggle.

The constructor replay reconstructs label and direct branch/call records
(kinds 0 and 9–16) through the actual ISA constructors. Other records are
copied unchanged. Each host checks every byte of the reconstructed stream
against the capture outside timing. The output ELF must exactly match the
one emitted by the capture driver, with identical ordered label offsets,
zero relocations/errors in executable mode, and exact runtime output.
These are frozen research inputs. No general raw instruction file
validation is implied.

Three warm thread-CPU scopes run on one pinned core:

- **Construct:** rebuild the list, consume a result, release the list.
- **Encode:** reuse one prebuilt immutable list; run the two-pass encoder,
  consume the result, and free the owned result lists. No selected
  constructor executes inside this scope. This is a protected control
  for attribution, not a benchmark of forwarding itself.
- **Combined:** rebuild and encode in the same loop, then release the results.
  Do not subtract the other scopes to infer a win.

Each scope has 18 rotating paired blocks and a byte-for-byte copy of the
off host as an A/A control. Per-iteration result canaries match throughout.
File I/O, start-up, oracle comparisons and warmup are outside timed intervals.
Host hashes, raw observations, all summary rows and the ordered label
fingerprints are retained. Static selected machine call sites are distinct
from reconstructed calls per iteration. No C++ comparison or production
default claim is made by this experiment.

Read the 15th ordered ratio out of 18 as a conservative paired decision
statistic, not a confidence interval over deployments. This pilot will not
promote a candidate if any protected scope is above 1.05 on that statistic,
or if the intended combined gain is indistinguishable from the A/A copy.

## Recorded pilot
AMD EPYC 9V74, CPU 2. `strings.syl`: 710 records, 107 reconstructed
calls per measured construct/combined iteration, exact 3,134 text bytes
and 67 label slots. `patterns.syl`: 1,342 records, 304 reconstructed calls,
exact 6,106 text bytes and 142 slots. Both emitted complete native ELF
images byte-for-byte equal to capture and the executed outputs matched.

Over 324 timing rows, `patterns` combined showed a 0.7965 paired ratio,
but the unchanged copy was itself at 0.8770, and the no-admission encode
control drifted as well. `strings` combined was 1.0618 and missed the
protected floor (15th of 18 ratio 1.1735). The pilot does not establish
a reproducible speedup. Keep forwarding off by default.
