# Post-optimization executable publication witness
Run `bash replay.sh <pinned zag-poc> <new evidence.json>`. The recorded
replay captures the pinned AST-bridge instruction stream for each fixture
and runs the vector stage copied verbatim from znc, register allocation,
optimization, peephole and the ordinary static ELF file writer. At the
post-optimization seam it chooses either stock encode or the private signed
encoder, checks exact text against stock on the same optimized buffer, then
writes a real executable. All fixtures use baseline x86 features and no
caches, daemon, objects or external libraries.

The separate `--authority` replay would also rebuild the production ZIR
authority builder and native route selector into the focused driver. Its
first source build reached the 500-second cap without emitting a driver;
it was not a successful test and is not the default replay.

The harness compares complete emitted files and executable observations
with both its own off switch and the unmodified seed's actual CLI. A
stock-CLI byte match is stronger than result parity, but does not show the
patched CLI itself was built or ran. The current scope does not assess
end-to-end build time, cache behavior, executable arch variants, objects,
dynamic linking, driver relocations or full self-host.

`prepare.py` also stages a separate **unbuilt** CLI integration proposal:
only the uncached, executable branch after peephole can request the
experimental encoder, behind an explicit research flag and a conservative
strict/static/no-cache guard (including no externs). The object/driver split,
cache, hot reload and ELF writer are not patched. Capacity metadata does
not leave the bytes-only selector; fallback occurs in memory before
publication. A failed attempt can never publish its partial bytes.

For a separate bounded full-CLI attempt, run
`bash stage1.sh <pinned zag-poc> <new work directory>`. This optional job
builds one CLI with the experiment disabled during its own compilation,
then uses the flag for fixture builds and checks both ordinary output and
unaffected C ABI object files. One successful seed build would establish
CLI dispatch on those fixtures, not bootstrap fixpoint or release quality.
It can take much longer than the focused replay.

The lower-cost default replay applies the same vector/register/
optimization and publication path to actual raw AST-bridge captures. It does
not claim the CLI's earlier ZIR or target selection. In the recorded captured
run, all four optimized instruction buffers selected the candidate and
emitted byte-identical on/off ELFs. Their execution matched the seed CLI
(exit status, stdout and stderr); the seed CLI's files were not byte-identical
to the reduced pipeline. No timing was taken.
