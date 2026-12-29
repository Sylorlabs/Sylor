# Destination-passing encode into one contiguous static ELF image

An independent alternative to the scatter-writer experiment. This still
returns a contiguous ordinary ELF image for a downstream publication gate.
The pinned encoder's original first pass measures bytes and labels as usual.
Its second pass calls the same `encode_one_mode`, but writes directly into
the final allocation, after the ordinary 232-byte headers. It does not
create a final text-only payload and then copy it to the image. The sizing
scratch buffer and original two encoder passes **remain**; data and pad are
emitted as before. Not a combination with the encode-once experiment.
Allocation is sized exactly, and the witness checks that owner pointer
and advertised capacity stay unchanged.

Label offsets and branch PCs stay text-relative, not file-relative. The
focused runnable test covers nine relative-operand kinds, both directions,
an entry one byte into the text, mapped read-only data, 3,863/3,864/3,865
and 7,960 text-byte boundaries. Wrong-coordinate **test-only** images use
file-relative PCs. They keep the same header and file length but shift
each decoded target back exactly 232 bytes; they are not run. Independent
objdump+byte decoding checked all true targets remained in mapped text;
the good files ran with exact status from the data segment. Selected good
outputs match every original byte and label offset, including a separate
stock-copy arm that allocates exact capacity. An unsupported op placed
after a valid instruction exposed a successful-but-zero-byte path in the
historical encoder. The guarded path now requires positive progress on
every non-label and exactly zero progress on labels, in both passes.
Seven negative controls
cover missing, duplicate, negative, end-of-text and huge labels, foreign
relocation and a non-encodable operation. Check exact source pin before
splicing, and the bounded typed fixtures separately.

This is historical native strict fixture evidence, not rebuilt normal
compiler adoption. Dynamic/relocatable, hot reload, security/sanitizer
modes and concurrent mutation/escape are outside the closure. General
selection must bind to the exact immutable instruction and data owners
through seal, reject unknown modes and incomplete proofs, and reuse the
existing verified staging/commit maker. No runtime-speed, compile-time,
kernel copy, full bootstrap or general allocation equivalence claim. For
a future time comparison, include a separately capacity-corrected
materialized arm; otherwise the old static writer's 40-byte reservation
shortfall confounds copy elimination with realloc elimination.

Replay on Linux, pinned ordinary seed and providers at b287e04:
```sh
python3 -B prepare.py /path/to/Sylor/zag-poc /new/work 7
python3 -B verify.py /new/work/zag-poc/dex-probe > replay.json
cmp evidence.json replay.json
# Optional actual compiler frontend and extracted backend fixtures:
python3 -B actual.py /path/to/Sylor/zag-poc /path/to/this/research/zag-poc/tests /new/work
```

The optional real compiler-source replay also passed: production parser,
effect and IR authority plus the 53 exact extracted native owners emitted
the same raw, rank-selected and clamp-selected ELFs, including all 495,
491 and 485 relative references respectively. The results matched the
previous committed artifact digests and executed successfully. The
raw case no longer moves 15,658 finalized text bytes from a second
producer buffer to the image. The unchanged strict CLI checked the input
before this separate native driver was used; this is not a claim that
an ordinary unmodified current compiler already uses the new function.
