# Two-stage PNG as a preallocated, non-CSV copy holdout

This tests a Sylor backend capability on an independent downstream input.
It does not change Kintsura, Sylor defaults, GPU code, CRC, Adler, or stored
block sizes. The probe requires Kintsura render/png.syl at
82c548e3c433f53bc1cd372cdec4654faa1dd41c and the ordinary native Linux
tracked Sylor seed at b287e04. The generator verifies exact bytes and keeps
the production in-memory CPU function and required helpers, omitting the
file-facing allocator wrapper. Candidate uses the existing native copy
intrinsic for the row and stored-payload loops only.

The old seed recognized edition 2027 with its historical zag.mod
filename. With the original borrowed pointer annotation intact, stock
compiled. Candidate initially failed E0204 because the imported
`_zag_memcpy` declaration lacked parameter borrow annotations.
A local redeclaration of the existing helper with mutable destination and
read-only source borrow contracts admitted it; this is a trusted
declaration in a closed fixture, not a compiler-inferred safety proof.
Borrow does not prove disjointness, liveness at arbitrary addresses, or
that the implementation respects its annotations. This uses the pinned
compiler-owned helper with existing guard-page evidence for the copy
primitive. The subroutine changes are not proposed as a new public API.

The driver restricts positive dimensions to 4096×4096, checks sizes before
the source's signed narrowing, checks the exact external RGB extent, and
allocates an independent output owner. Scratch starts at the full encoded
file size, and all stored payload destinations end below it. This is
disjoint even though both live in the same allocation. Do not recognize
overlapping or recurrence-producing copies using this proof. Sentinels
after and before the output arena diagnose writes, not read overrun.

Stock and candidate matched the **entire PNG** on eight source images, with
independent zlib decode, per-chunk CRC, Adler, exact RGB bytes, stored block
LEN/NLEN, BFINAL and block count checks. Cases include raw scanline extents
of 65,534/65,535/65,536 bytes and a 1920×1080 image (6,222,418-byte file).
Ten bad-dimension/input-extent executions refused without writing a file.
No file I/O benchmark, timing result, GPU result or full Kintsura build
claimed. The rest of the architecture and workspace remain unchanged.

```sh
python3 -B prepare.py /path/to/pinned/Kintsura/render/png.syl /path/to/pinned/Sylor/zag-poc /new/work
python3 -B verify.py /new/work > replay.json
cmp evidence.json replay.json
```
