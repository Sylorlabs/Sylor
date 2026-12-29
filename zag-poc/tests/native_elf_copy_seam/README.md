# Native ELF writer: no-growth text-copy seam

The real pinned Sylor parser observes the ordinary x86-64 static writer's
text-copy loop in `build_elf_exec_data`. The research emitter imports the
unchanged exact provider, clones its actual function, and changes only
that text loop: copy existing live, separate byte owners once when the
destination has enough spare bytes to avoid growth, otherwise keep the
original loop. Program headers, page padding, data loop, and allocation
formula remain untouched. This is a scoped compiler-on-compiler witness,
not a built normal toolchain or automatic recognition.

A 3,864-byte text, no pad and no data is the useful negative: the stock
reserve accounts for 192 bytes of prefix but actually emits 232. It has
3,824 spare bytes and really grows on the stock text loop (4,056 to 8,112
capacity). Adding 39 bytes of data to the layout still leaves text one
short and must refuse. With 40 bytes it fits exactly at the text seam,
then the unchanged data append grows later as before. Do not derive
actual spare room from the earlier allocation formula alone.

Verified 14 exact stock/selected file pairs against independently computed
full ELF bytes, including headers, text, pad and data; 24 emitted program
executions matched expected stdout and exit. One case includes a program
built by the unmodified pinned seed, whose entire original ELF matches
both reconstructions. There were 14 numeric guard controls. Six changed
site shapes were refused by the real parser observer. Two mutations kept
the local loop unchanged but altered its callee or reserve expression:
both were still recognized as local shapes, and both were rejected by
exact provider closure binding. Thus neither local syntax nor a name
certifies what another function does or what an allocation can hold.

Only the exact normal static x86-64 data-bearing writer seam, current live
geometry, and pinned binary are in scope. No arbitrary image formats,
unchecked owners, allocator-observer semantics, default change, timing,
self-host result, or proof that this criterion is sufficient in arbitrary
ASTs. The current compiler ZIR cannot prove indexed writes completely;
an eventual compiler consumer needs a checked AST/effect and liveness
authority independently of the site witness.

Replay from this directory on an allowed CPU, pinned Sylor b287e04:

```sh
python3 -B build.py /path/to/Sylor/zag-poc /new/work --cpu 7
python3 -B verify.py /path/to/Sylor/zag-poc /new/work --cpu 7 > replay.json
cmp evidence.json replay.json
```
