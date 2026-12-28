# Direct destination for actual Sylor LSP completion

Research only: this does not change the installed language server or compiler
defaults. Pinned renamed-main source: `b287e04fe118595f577f877fae29f70bb87a8133`.

The existing completion code writes each accepted label into a temporary
quoted string, writes an item into a second buffer, retains the item slice,
and copies its bytes into the final completion list. This experiment removes
both item buffers and their staging list. The accepted label is an ASCII
identifier slice (`[A-Za-z0-9_]+`), so quoting it directly produces exactly
the bytes of the generic string escaper. It is copied before the source
document can change. The observed output is the ordered framed JSON;
allocation counts and out-of-memory behavior are not held equal.

Proof invariant: after any number of accepted names, the seen list is
unchanged from the old program, and the output consists of the original
prefix and exactly the previously accepted serialized items separated by
commas. Function pass still outranks struct pass even when the struct appears
first. Deduplication, raw transport text, prefix matching, scanner quirks,
the completion suffix, JSON-RPC wrapping, and transport remain unchanged.
Existing destination growth and the separate RPC envelope allocation remain.

The native executables use the actual LSP server including diagnostics,
parser and fd transport. Build both through the same limited source route
driver described in [compiler source routes](../compiler_workload_probe/SYLOR-SOURCE-ROUTES.md);
both choose verified AST bridge / ast-subset. This is not a new full
compiler bootstrap. Use an absolute path to the already built source driver
and output location outside the input checkout:

```sh
python3 prepare.py /path/to/pinned/zag-poc /path/to/new/snapshots
for mode in base direct; do
  (cd /path/to/new/snapshots/"$mode" &&
    /path/to/source-driver selfhost/lsp/zag-lsp.syl server.elf)
done
taskset -c 4 python3 wire.py /path/to/pinned/zag-poc \
  /path/to/new/snapshots/base/server.elf /path/to/new/snapshots/direct/server.elf \
  --rounds 9 --csv focused-pairs.csv
```

The Python oracle matches independently generated completion bodies and all
stdout bytes between the variants, including exact Content-Length framing.
Fixtures include empty, filtered-empty, one item, both declaration kinds and
duplicate-name precedence, long labels, growth, and unchanged real source
files `selfhost/native/isa.syl` and `selfhost/lsp/transport.syl`. The extra
didChange test checks that old names do not leak into the next request;
an unknown URI still returns an empty result. The upstream LSP smoke suite
passes 17/17 on each built executable.

The staging count is logical payload byte writes, not measured CPU stores.
For a batch of 31 completions over the real ISA file, the item-only count
drops **866,636 to 370,357**. Counted writes exclude unchanged separators,
result framing, shared RPC envelope, and reallocation copies. The model is
not a timing claim.

## Focused native results

Intel Xeon Platinum 8573C, pinned CPU 4, nine randomly ordered pairs per
fixture (144 timed LSP processes). Paired ratios below are medians of
base-time/direct-time, not ratios of the separate medians. Other compilation
and research ran on other cores during this pass. Timing includes process
startup, initialization, opening and diagnosing the document, 31 or 32
completions, and input/output on stdio. It is not editor-per-keystroke
latency or an isolated serializer timing. Every measured full stdout matched.

| Fixture | Baseline ms | Direct ms | Paired speed ratio | Direct wins |
| --- | ---: | ---: | ---: | ---: |
| Empty | 65.731 | 68.325 | 0.962× | 3/9 |
| No matching prefix | 62.869 | 64.068 | 0.965× | 3/9 |
| One item | 62.973 | 61.582 | 1.014× | 5/9 |
| Collision/prefix | 65.793 | 68.129 | 0.941× | 3/9 |
| Long label | 74.318 | 70.297 | 1.075× | 9/9 |
| Growth | 214.963 | 134.233 | 1.627× | 9/9 |
| Real ISA source | 505.827 | 364.177 | 1.363× | 9/9 |
| Real transport source | 72.968 | 72.259 | 1.071× | 6/9 |

There is no demonstrated performance floor across the protected scenarios.
Keep defaults unchanged. In particular, empty is a shared early-return and
its variation is evidence that small-process measurements have noise, not that
the changed branch caused an empty-case slowdown. The collision/prefix and
other small cases are not certified to preserve the floor.

Focused base SHA-256
`b62e6e5d474da8cfb2abbc203d7fcef8ce937f83e2686b3bf5c5d6f35ac5d143`,
direct `18c0ba3f2983ba82580ebfbf8781d6b61216d6581e14b56c8111ff188b61375e`.

## Equivalent optimized C++ plans (separate scope)

The C++ control gives both versions the same input bytes, two original scans,
prefix/dedup admission and output format. It uses optimized `std::string`
span append. GCC 14.2, CPU 3, eight balanced randomized pairs per fixture.
The process independently emits exact completion bodies after its timed loop;
the loop materializes every result. This times completion alone, excluding
RPC framing, diagnostics, startup and stdio. It is not a cross-language
end-to-end speed race.

On the growth fixture the same direct plan also helped optimized C++:
**1.202×, 8/8**, 78.7 to 65.4 µs per completion. The ISA fixture did not
improve (**0.953×, 1/8**), so the modeled copy savings alone do not predict
a win across implementations. The C++ control retains the same quadratic
deduplication, which is a distinct hypothesis, not a measured attribution.
See raw evidence in `cpp-paired.csv` and `cpp-results.txt`.

```sh
g++ -std=c++20 -O3 -march=native control.cpp -o /tmp/lsp-control
python3 control.py /path/to/pinned/zag-poc /tmp/lsp-control /tmp/lsp-control-results
```

## Standard entry point

Both overlays also build through the repo's checked-in x86-64 `znc`, with
analysis left on and foreground cache disabled, using the real LSP entry
point. No LSP default was changed. These outputs differ from the focused
ELFs, so their results are tracked separately. Not a full compiler bootstrap.

```sh
for mode in base direct; do
  (cd /path/to/new/snapshots/"$mode" &&
    /path/to/pinned/zag-poc/znc selfhost/lsp/zag-lsp.syl \
      -o ./standard.elf --no-zagd --no-foreground-cache)
done
taskset -c 4 python3 wire.py /path/to/pinned/zag-poc \
  /path/to/new/snapshots/base/standard.elf /path/to/new/snapshots/direct/standard.elf \
  --rounds 5 --csv stock-pairs.csv
```

Stock base SHA-256
`0e3964a282cd88804dea499a1bc265d3b3c6a5f7715cfb70f861645dbd24be39`,
direct `3281949b385fd9015c2d0124276c01c6a5e7cf1c7e66dd6ebf77377ce8654507`.

All 80 timed stock-entry processes matched the independent completion oracle and
their paired full stdout. The synthetic growth workload had a 1.395× paired
median (4/5, worst 0.529×); the standard build did **not** replicate the
focused real-ISA timing improvement (0.974× paired, 2/5, baseline/direct
separate medians 480.120/458.439 ms). Tiny was 0.805× (0/5); the empty shared
path was 0.866× (2/5), so do not assign all short-process variance to the
candidate. These observed timings do not meet the release performance floor;
no defaults changed and no threshold was tuned. See `stock-pairs.csv`.
