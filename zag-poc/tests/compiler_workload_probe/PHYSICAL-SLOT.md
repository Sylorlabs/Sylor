# Track the span a legacy named slot actually owns

A frame-wide bound is not an object bound. The diagnostic stores the physical
capacity and storage kind assigned by the original slot allocation. A legacy
same-displacement reuse may change the logical type; that does not resize the
physical slot or prove that its storage convention changed safely. A scoped
pop retires the metadata with the binding. Catch rebinds can change the
displacement and are conservatively recorded as unknown. On the reviewed
source the sole rebind entry is a one-word catch scratch; this general hook
does not infer its width from whichever binding previously used that name.

A positive capacity decision only states that a request of this width and
storage kind fits the recorded slot. It does not certify initializer visibility
or later indirect accesses. The adjacent delayed-publication proof fixes a
same-width lexical shadowing error, and the current diagnostic should keep
reproducing the old incorrect result byte-for-byte because it changes no
production instructions.

## Reproduction

Copy `physical_slot_shadow.zag` from this directory to
`zag-poc/selfhost/native/` and apply `physical-slot.patch` from repository
root with `git apply --unidiff-zero`. Build the focused
`selfhost/native/peephole_source_probe.zag` baseline and shadow compiler
using the pinned seed with `--no-analyze --no-foreground-cache --no-zagd`.
Run `physical_slot_trial.py BASE SHADOW --cpu 1 --csv FILE` on Linux x86-64.
The Python harness uses an independent arithmetic formula for accept/refuse
parity, checks exact ELF bytes and executes the positive fixture suite.

Also build and run `physical_slot_controls.zag` with the same seed. It
rejects an abstract interval inside the 64-byte frame but outside its own
8-byte slot, as well as out-of-frame reservations, unknown capacity,
negative offsets and large-endpoint cases. The diagnostic does not emit or
execute any invalid machine instruction sequence, and it is not a timing
candidate, a full bootstrap, or a replacement for the legacy pre-scan.

## Result

The parser/encoder and pixel compiler workloads contained zero same-name
reuse or catch rebind events at these hooks. Reuse is not where these
two inputs' pre-scan time is spent. Across the nine executable controls,
four legacy capacity decisions fit and matched the independent oracle.
Three catch rebinds were deliberately uncertified; the repeated-catch
program still returned the expected result. All eleven output ELFs were
byte-identical under diagnostic vs baseline. In the lexical struct swap
specifically, the two-word request fits its original two-word reservation
but the legacy program still returns an incorrect value. The separate
delayed-publication control fixes its semantics; neither observation
authorizes whole-frame scan removal.

Driver SHA-256:
`7369d4ac0315d2055525d167df8561ff072e80c13ff1ff5861d485c847d64da7`.
Standalone interval control SHA-256:
`e97dbbc79c09797a76df7fc62fdf7a15e5908fc8ec4cef4763b4101a2cbbf1bb`.

Next: demonstrate a real skip on a narrowly admitted typed scalar helper
in a mixed module, with explicit opt-in, legacy fallback and independent
output/stack bounds. No more benchmark passes on unchanged diagnostic code.
