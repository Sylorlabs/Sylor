# Parser-origin prefix reuse: one invariant calculation per immutable origin

Pins actual Sylor `b287e04fe118595f577f877fae29f70bb87a8133`. This is a
separate focused source-level parser experiment, **not** the tag-only
`node_code` candidate and not a full self-host/CLI build. The global
`node_origin_stable_id` function is left unchanged. The output is the same
existing non-security stable origin ID, not a new hash or ID format.

Both native Parser constructors now explicitly initialize one i64 raw
prefix. `resolve_src` calculates it from the same canonical module-path
bytes assigned to `origin`; `fmt_scan_file` calculates it from its true
empty-path origin. The prefix is not mutable or globally shared. The
interpolation parser's value copy preserves both fields while changing the
nested cursor and tokens. There is no truthy sentinel, per-mark storage
allocation, module lookup, or mode branch. The parser mark continues with
exactly the original word-level start, end, and semantic kind steps and
final signed normalization; it calls `node_code` once as before. Neither
qualification nor origin-record clone behavior is changed. Setup is eager
and therefore charged even for the comment-only empty parse.

The trace-only candidate independently evaluates the original complete ID
function for each recorded mark, with the same already-computed semantic
kind, and exits on any mismatch. The pristine candidate contains no such
check or trace instrumentation. A stock Python oracle independently
validates the full ordered traces rather than treating candidate dual
execution as the proof. The two native formatter controls use actual
`fmt_scan_file`, compare emissions and full observer output, and verify
their output is idempotent. The additional interpolation case begins with
a mark *inside* a nested Parser copy. The two UTF-8 module names have
equal byte length and identical source coordinates but distinct exact IDs.

Seven timed input contents match the previous tag experiment's seven
cohorts. Each base/candidate comparison uses the exact same physical
runtime input and import bytes and paths. No cross-experiment equality of
path-dependent fixture hashes is assumed after workspace relocation.
These seven ordered traces contain **70,932 rows: 70,928 direct marks
and four clones**. Two extra untimed controls contribute another 27 rows
(25 direct and two clones). Modeled module prefix bytes count only old
byte transitions/one initialization per actual Parser object; they are
not measured memory traffic or instructions. In the qualified control
one resolved canonical leaf is parsed twice under different aliases, not
once per distinct path. The empty case pays one root prefix even with
zero marks.

## Reproduce

Use the independently prepared `parser-node-oracle` package and its pristine
and trace baseline frontends. Keep the pinned checkout clean and use a new
external scratch directory. To prepare baselines from source, run the oracle
package's `prepare.py` against the pin, then compile
`trace/selfhost/research_parser_frontend.syl` and
`timed/selfhost/research_parser_frontend.syl` with the registered focused
source driver to `trace/baseline.elf` and `timed/baseline.elf` respectively.
That driver is pinned by SHA and used for all four candidate/control emits.
```sh
python3 prepare.py "$PIN" "$ORACLE" "$BASE" "$NEW_SCRATCH"
python3 compile.py "$PIN" "$STOCK_FOCUSED_DRIVER" "$NEW_SCRATCH" --cpu 2
bash verify_all.sh "$PIN" "$ORACLE" "$BASE" "$NEW_SCRATCH" 6
python3 "$ORACLE/measure.py" --root "$PIN" --fixtures "$NEW_SCRATCH/candidate/fixtures" \
  --out "$NEW_SCRATCH/timing" --cpu 7 --pairs 16 --tiny-batch 12 --seed 1741 \
  --reuse-preflight "$NEW_SCRATCH/provenance-verified" \
  --base-trace "$BASE/trace/baseline.elf" --base-timed "$BASE/timed/baseline.elf" \
  --tag-trace "$NEW_SCRATCH/emitted/prefix-trace.elf" \
  --tag-timed "$NEW_SCRATCH/emitted/prefix-timed.elf"
python3 summarize.py "$PIN" "$NEW_SCRATCH"
```
The reused timing harness's `tag` label means **prefix-only** here. Timed
programs are freshly launched actual Sylor parsers plus constant-size output;
only pristine ELFs are timed. Startup, reading and parsing are measured
together; small case medians/deltas are per process, with 12 processes per
small pair arm. The emitted code/layout differs because these are separately
compiled frontend images. Charge all setup, compare identical inputs,
consider paired uncertainty, and do not attribute every timing difference
to the module byte-loop alone. Compiling these executables is not the timed
event. No change to default compiler behavior or C/C++ score is implied.

## First separate-image runtime measurement

CPU 7, Xeon Platinum 8573C, 16 balanced randomized pairs per input;
1,280 checksum-checked process timings. Base/pristine front ends are
separately emitted. Median elapsed milliseconds below are per fresh
process; the ratio/upper bound are paired wall measurements.

| Input | Base ms | Prefix ms | Paired ratio | Upper 95% | Prefix wins |
| --- | ---: | ---: | ---: | ---: | ---: |
| Parser test | 495.018 | 398.641 | 0.807 | 0.844 | 15/16 |
| ARM encoder | 161.953 | 134.674 | 0.815 | 0.855 | 16/16 |
| x86 backend | 173.556 | 129.406 | 0.795 | 0.842 | 16/16 |
| ARM optimizer | 134.823 | 102.970 | 0.787 | 0.831 | 16/16 |
| Qualified | 3.375 | 2.182 | 0.673 | 0.742 | 16/16 |
| Empty | 0.726 | 0.558 | 0.787 | 0.881 | 14/16 |
| Variant/embed | 1.420 | 1.199 | 0.858 | 0.933 | 13/16 |

The empty input has **zero parsed marks**, and the candidate does six
extra initializer byte steps, so the faster empty process categorically
cannot be explained by avoiding repeated origin-prefix work. Qualified
and empty median paired per-process wall differences were -1.010 ms and
-0.145 ms. This is startup + input + actual parsing, not startup
measured separately. The measured separate-image deltas are not causal
estimates of that work removal; layout, fixed overhead and measurement
conditions may contribute. The modeled data path does change from
6,704,175 prefix byte transitions to 2,947 setup byte transitions in
these exact runtime paths (qualified paths are counted twice per parse,
and their lengths differ from an earlier scratch path). This is not
measured instruction count. Use a single-image mode-switched control
before inferring the marginal effect, and report its setup cost scope.

Independent native disassembly: the pristine base and prefix images
retain byte-identical 1,821-byte `node_code` at `0x400103..0x400820`.
Base marks call the old full-ID helper; prefix marks call the new suffix
helper, once each. The pristine prefix image has no static callers of the
preserved full-ID helper and one static prefix initialization call from
`resolve_src`. This isolates the intended hot call topology, not all
nearby machine instructions or the full code layout.

The follow-up [same-ELF attribution control](same-elf/) changes the
interpretation of this initial timing: 0.94–0.97× median wall ratios
on the four real workloads, not 0.79–0.82× attributable solely to avoiding
module-prefix work. Even there the no-mark empty wall case still shifts,
and two protected wall bounds exceed 1.05. Correctness and removed repeated
work are established; timing attribution and a protected default remain
unproved.

The [independent parser oracle](../node_code_tag/oracle/README.md) supplies
the pinned input validation used here. See the [same executable follow-up](same-elf/README.md)
before interpreting the first timing table. Its two modes hold the parser
layout and eager setup constant, so the 3–6% paired wall point estimates
are a marginal focused result, not the unconditional patch's net effect.
One large parser case and two protected small cases fail the strict
confidence checks. The raw samples for each run are stored as
`process.csv.gz` next to its own summary.
