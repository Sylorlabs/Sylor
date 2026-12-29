# One native emission, then fixed-width label fixups

The pinned x86 encoder emits every instruction to a scratch buffer for
layout, then emits the entire instruction stream again for final bytes.
The candidate emits once using the real encoder and records only the
nine kinds whose final four bytes depend on a label. When all labels
are defined, it patches the signed little-endian displacements in place.
No decoding or rewriting of an existing ELF is involved.

```sh
bash replay.sh /path/to/Sylor /path/to/pinned/Sylor/zag-poc/znc
# Add --actual to use real source-derived, already verified IR routes.
```

The focused executable-only route compares the complete output bytes
and label table against the stock two-encode path. It tests a broad
stock encoder fixture and a runnable fixture with both displacement
signs, all six conditional branches, call, jump, label zero and high
register RIP-relative loads. It refuses duplicate/unbound labels,
negative or huge label IDs, external relocations and non-emitting
instructions other than label directives, with no returned text.
The historical focused stock encoder returned no bytes and zero errors
for a synthetic unknown opcode, so the candidate also checks progress,
not just the encoder's error count.

The source-derived route uses the exact original native subset and
selected leaves from the separate required-selection experiment, then
compares bytes and label offsets using the identical Instr stream.
No change is applied to the default encoder, object/driver relocations
or global build. Per-fixup storage can cost more than the removed second
buffer on branch-dense inputs. These are work counts, not timing or a
memory-use claim.

The actual mixed raw route encoded 2,791 instructions/labels instead of
5,582 encoder calls, then patched 495 displacements. Both opt-in leaf
routes also matched exact bytes and labels. All three emitted ELFs
passed their existing 112-observation runtime checks and matched the old
ELF file hashes. Counts (including zero-byte label directives) are
archived in `observed.txt`.
