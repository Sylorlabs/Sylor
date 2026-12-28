# Competing representation: borrow, don't copy

This independent candidate returns the existing field type without making
a dummy StructDecl or copying the selected declaration. It scans the
same finalized declaration order to the first exact raw struct spelling,
then scans that one schema to the first exact field spelling. Missing
fields do not retry later same-name structs. The accepted member goes
through the unchanged normalization function. Do not mix it with a memo
or change the number of base queries in the first experiment.

The extracted differential compiles the **actual** old first resolver and
the replacement on the pinned seed and feeds both the same deliberately
synthetic raw AST tables. Surface validation is not part of this probe.
The auxiliary process verifies exact predetermined type strings for width,
normalization, raw-name match, duplicate declarations/fields, missing
fields, and A→B→A declaration replacement. This is not a measurement of
compiler time or proof that the production entry point uses it. To rerun,
copy the pinned checkout's `selfhost` and `std` into an external scratch
snapshot, generate the driver into `selfhost/native` in that snapshot,
and use the pinned checked-in `znc` there:

```sh
python3 prepare_view.py /path/to/pinned/zag-poc \
  /path/to/snapshot/selfhost/native/research_view.syl
cd /path/to/snapshot
/path/to/pinned/zag-poc/znc selfhost/native/research_view.syl \
  -o view.elf --no-zagd --no-analyze --no-foreground-cache
./view.elf # expected exit 42 (not 0)
```

Observed seeded x86-64 executable exited **42**, passing all twelve
directed answer checks (plus construction checks). Generated source
SHA-256 `a63a5f5f93ce7603ea476fd46268c0faf772f961a58b4a4e8b10f75088eddb26`;
ELF SHA-256 `24818e4912f9784e2cae3d2d7ac982a1920b31cd49552fb3ef51953ed2565761`.
