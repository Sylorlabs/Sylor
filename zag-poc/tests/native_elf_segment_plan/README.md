# Remove ELF payload reassembly with a borrowed segment plan

A focused ordinary static Linux x86-64 compiler experiment. Exact header
emission is extracted from pinned `build_elf_exec_data` in b287e04, with
the original code/data page alignment, entry offset and three program
headers. Instead of building a second contiguous image, the alternative
keeps the original live immutable text and data owners and emits
[header, text, zero pad, data] using Linux `writev`. Zero-length spans are
omitted. Header buffer and at most one page for padding plus vector
metadata are new; the original source payload is not recopied into a
second userspace image before the write. This does not avoid the
kernel/file copy or keep a pending borrowed plan after releasing owners.

The native drain advances its index and skip offset by the **observed**
bytes written, not the request size. Zero/error/invalid progress fails,
and EINTR has a bounded retry. Forced request limits exercise both
inside-span and across-span progress. A real nonblocking pipe wrote only
the first 4,096 bytes and then returned a would-block error: the result was
the exact prefix, the job failed, and no success was reported. This case
demonstrates why direct streaming into the final file is not a safe
publication replacement. No promise of rollback for stdout/pipe on failure,
SIGPIPE behavior change, or coverage of arbitrary distributed I/O.
Publication to eventual destinations still needs the existing staging,
verification, permission and commit gates. The result is for a private fd.

Nine stock images and 73 plan outputs match an independent whole-ELF
oracle, with 16 native program executions, six refusal cases and the
separate actual short-prefix case. Includes 3,863/3,864/3,865-byte
page-edge code, empty windows, nonzero entry, and a case reusing 1,165,554
text and data bytes without flattening them. Timings, allocator-observer
equivalence, atomic publication, dynamic or relocatable outputs, full CLI
integration and a rebuilt compiler are not claimed. The contiguous API
remains appropriate for consumers that actually need an owned image buffer.

Replay on the pinned historical Linux seed:

```sh
python3 -B prepare.py /path/to/Sylor/zag-poc /new/work 7
PYTHONPATH=../native_elf_copy_seam python3 -B verify_plan.py /new/work/zag-poc/ec-image > replay.json
cmp evidence.json replay.json
```
