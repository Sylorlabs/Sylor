# Preparing Linux x86-64 output

The driver still builds and verifies ZIR before choosing its x86 lowering
route. ZIR construction indexes provenance by AST node identity for large
origin lists. Parsing can append several rows for the same node. The index
selects the last row, even when that row has no stable ID. Synthetic nodes
without provenance stay incomplete. Pointers serve only as lookup keys in
the current compilation and never enter the resulting metadata.

The ZIR builder and the x86 lowering pass share the declaration index.
The index returns candidates in source order. A query still checks the
exact name, declaration kind, field or parameter position. The x86 frame
scan borrows the completed symbol list. Its index preserves the first and
last rows of each name and the number of matching rows. Emission follows the
original declaration and symbol order. Small inputs use direct scans.

## Reproduce

Run the tests on a supported native host from the compiler checkout.

```sh
ZNC="$PWD/archimedes-macos-arm64" BASE_ZNC=/path/to/previous bash tests/run_x86_index.sh
ZNC="$PWD/archimedes-macos-arm64" bash tests/run_x86_capture_copy.sh
```

On Linux x86-64 these tests also execute the produced applications. On
Apple Silicon they compare the Linux executable bytes and run the Sylor
index and ZIR checks natively.

For the engineering measurement, build a native macOS compiler from each
variant and run both with an empty PATH against one frozen source directory.
Keep the target, options, input files, and project edition fixed. Use an
absolute output path outside the frozen project.

```sh
env -i PATH=/path/to/empty /usr/bin/time -lp /path/to/archimedes \
    selfhost/native/znc.syl --target linux-x86_64 \
    --no-zagd --no-analyze --no-foreground-cache -o /path/to/output
```

On one Apple Silicon run of the frozen core70 self-host source with the
ownership migration patch applied, the origin and x86 declaration indexes
plus the aggregate capture fix produced an ELF in 42.17s wall, 39.51s user,
and 566.4 billion retired instructions. Adding the completed x86 symbol
index produced identical ELF bytes in 18.91s wall, 16.57s user, and 211.0
billion retired instructions. Peak resident memory was 1.83 GB and 2.08 GB
respectively. These are single measurements during development.

The original full build hit its 240-CPU-second cap. A private phase trace
placed the initial delay in ZIR preparation, which took 1.2s with both
ZIR indexes enabled. Once the compiler reached machine lowering, it
reported aggregate capture assignment failures before producing an ELF.
The isolated capture fix and the optimization patches can be verified
independently with the focused tests.
