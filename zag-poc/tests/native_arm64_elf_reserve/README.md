# Reserve-only Arm64 ELF writer control (x86-64 hosted)

The pinned actual static Linux AArch64 writer emits a 232-byte prefix,
but its initial list allocation budgets 192. This fixture compiles
the unmodified provider plus an exact function copy whose only change is
reserving the final file length. The native x86-64 witness runs both.
No machine code, padding, flags, program headers or writer behavior changed
in the stock compiler. This is the reservation-only control for a future
experiment, not destination-passing or scatter output. No speed claim.

The 65,300/65,304/65,308-byte text cases straddle the 64 KiB *file layout*
boundary; data offsets are 65,536/65,536/131,072. With 65,304 text bytes,
data sizes 0/39/40 give 40-short/one-short/exact text copy admission on the
old reserve. All final stock cases still double the advertised capacity
when the missing 40 bytes are needed, even if the text fits. In nine cases
the reservation-only arm went from two observed logical allocations to
one. For the 65,536-byte file it changes list capacity from 130,992 to
65,536; capacity is not RSS or kernel memory. Nothing about failures
from allocator exhaustion or observable allocation events is inferred.
Allocation counters are read before handing the image to the output API.

Eighteen files matched a separate full-byte ELF oracle, ten invalid
shape/entry checks refused without file publication. The initialized data
segment is **read-write** on this Arm64 route and the BSS has zero file
bytes with 262,144 bytes of mapped zero-filled memory. A nonempty data
segment can make the advertised BSS offset greater than EOF, which is
correct in this layout; no page of file zeros is appended for BSS.
Includes a data span crossing a second memory page and a nonzero entry.
These images have **not run** on an Arm64 loader. Neither a 64 KiB kernel
test, real Arm64 timings, object/dynamic path parity nor macOS/Mach-O
benefit is claimed. Native job and page size still require independent
verification before target-level adoption.

```sh
python3 -B build.py /path/to/pinned/Sylor/zag-poc /new/work 7
python3 -B verify.py /new/work/zag-poc/arm-reserve > replay.json
cmp evidence.json replay.json
```
