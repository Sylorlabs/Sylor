# Schedule proven helper plans without per-round loads or copies

The optional `regs` variant reads the same verified helper plans and
treats input leaves as register references, rather than eagerly copying
them. It gathers distinct immutable byte splats before entering either
loop. Each expression node consumes its two operand values; a bounded
stage-specific scratch set may only overwrite values after their last
use. Old channels and round inputs cannot be selected as scratch.
Separate output registers still commit together. If the source requires
too many literals or too much live scratch, the entire fast schedule
is discarded and the same source-derived memory plan is emitted.
A sixth distinct literal tests that fallback byte for byte.

The original `run_whole_packed.sh` command builds the comparison,
including the previous source-derived path, the new schedule, the
hand-emitted control, and strict x86-64-v3 C++. No default change is
enabled by this test.

Separate integration gate:
`python3 verify_scalar_boundary.py SCALAR_FOCUSED_DRIVER` compiles the
original and changed source and checks whole outputs from the actual
focused Zag scalar program. The altered math yields (13,29,114,17)
for every pixel in a 17-pixel buffer, and (71,29,114,17) with the held
observer. Splicing the old tail is detectably wrong. Independently,
swapping the actual call operands in the ordinary source changes red
from 18 to 2. These are explicit gates for later integration: this
packed fixture still does not derive caller bindings or a source-matched
fallback from the true caller, and must not be installed as the
ordinary-source default until those gates apply to the selected path.

Pinned CPU 1, 13 shuffled timed rounds/sizes, observer off while timing.
All 429 timed buffers and 312 independent cases per executable matched.
Both sixth-literal and scratch-pressure cases matched the memory-plan
fallback's binary. Original and changed formulas both emitted **zero**
inner constant loads or leaf copies with per-round masks, versus
five and eight in the previous compiler-generated loop.

| Pixels | Previous source path | Register schedule | Strict packed C++ |
| ---: | ---: | ---: | ---: |
| 16,391 | 1.252 ms | 1.219 ms | 1.166 ms |
| 262,147 | 3.084 ms | 2.782 ms | 2.566 ms |
| 1,048,579 | 8.773 ms | 7.521 ms | 7.388 ms |

At 1M the new schedule was 1.154× faster by median paired ratio
(12/13) than the previous source lowering; packed C++ still won 9/13
and led by roughly 2.7% paired. Whole-process numbers include I/O,
allocation and startup. The schedule and hoisting were evaluated
together, not attributed separately. Deferred masks are still
experimental. No stock CLI or release claim.
