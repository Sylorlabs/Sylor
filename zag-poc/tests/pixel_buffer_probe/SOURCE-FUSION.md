# Fusing verified helper bodies from source

The previous whole-loop emitter used built-in expressions for the
three channel updates. This experiment reads the original Zag source,
resolves the three unique root helper declarations, and uses their
verified scalar AST plans as the packed loop bodies. It does not
pattern-match known formulas: a held-out source mutation changes two
formulas without any emitter changes.

The caller roles are deliberately explicit for the experiment: tone
gets (old red, round); contrast gets (old green, old red); custom gets
(old blue, old green, alpha). Three result registers remain disjoint
from all old values, and all updates commit together. A bounded set of
temporary registers is reserved; plans that exceed it do not emit any
binary. Constants load from an immutable bank. Per-round masking and
deferred masking are compared separately. Deferred masking is safe
only for the verified ring prefix: neither decision branches nor
division observing a canonical byte are admitted into that prefix.

The role mapping and memory loop are still supplied by the fixture,
not inferred from the caller's AST. The C++ harness also keeps the
held-out observer and tail on the original scalar path. The alternate
source test uses complete 16-pixel blocks with the observer off,
because the unmodified scalar fixture does not implement the changed
formulas. Ordinary Zag does not select this route automatically.

Reproduce with `taskset -c CPU ./run_whole_packed.sh SEED SCALAR_ZAG NEW_DIR`.
Five negative helper forms refuse emission. The alternate-source test
checks whole byte outputs across 12 cases and distinguishes simultaneous
from sequential updates (initial red 2, green 3: green must become 29,
not 62 using prematurely committed red).

## Measured comparison

| Pixels | Forced scalar, same harness | Source-fused Zag | Hand-emitted Zag | Strict packed C++ |
| ---: | ---: | ---: | ---: | ---: |
| 16,391 | 1.56 ms | 1.15 ms | 1.10 ms | 1.00 ms |
| 262,147 | 6.39 ms | 2.93 ms | 2.67 ms | 2.42 ms |
| 1,048,579 | 21.69 ms | 8.13 ms | 7.61 ms | 7.27 ms |

Pinned CPU 1, 13 shuffled pairs per size, 12 rounds, held effect off
for timing. All 351 timed outputs were exact, and all nine paths
passed the same 312 independent buffer oracles. Times include process
startup, allocation, file I/O, and output. At 1M the source-fused
route was 2.65× faster than forced scalar by median paired ratio
(13/13), but C++ was 1.15× faster (11/13). The faster hand-emitted
control is a separate research binary; don't infer ordinary Zag
performance or a default crossover from it.

Disassembly explains one concrete difference within Zag: the
source-derived inner iteration emits five constant-bank loads and
eight register copies. The hand-emitted loop has neither; both have
11 word add/subtract/multiply instructions, including the round
counter. The most direct test is to emit use-def relationships for
operands and lift loop-invariant constants, rather than tune individual
formulas. The deferred version hasn't shown a steady gain in these
measurements. The source-derived path is not a default compiler mode.
