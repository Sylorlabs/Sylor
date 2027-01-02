# Archimedes diagnostic builder V2: exact payload bytes, source only

Scope: one existing Mac import diagnostic in zag-poc/selfhost/native/znc.syl, not all diagnostics or an active optimization. The target whose import is diagnosed may differ from the host compiler executable whose allocator is at issue. Baseline Sylorlabs/Sylor 2110a4db86f40283288413acac94d72b6c060674, driver blob 790dce7459d2764ae3909925b01fca01c733396b. Actual source re-read. No build or execution was performed. This is an inactive source proposal.

## Why V1 is not an efficiency win

std/list.syl blob 59bbae0d5bff9071f51b1e8f869e1c02625231f9 make calls _zag_malloc(cap * @sizeOf[T]()). On x86 edition 2026, ncodegen_layout.syl 41d116d8b481f987e66a87bd8a480caf3c1644b9, cg_compact_width/cg_type_size/cg_elem_stride: standalone u8 size is 8, array element stride is 1. ARM acodegen.syl db54a49e5e47ffb817eb849e9faf27d185fb0a3f enables compact scalars on macOS or edition 2027; noncompact legacy ARM can have the multiplier too. V1 still outputs packed correct bytes, but may request 8*(60+n) payload bytes rather than 60+n. Baseline two concats request (50+n)+(60+n)=110+2n payload bytes; two transient 16-byte descriptors are separate. For n=8: 126 baseline payload, 544 V1 on legacy x86, 68 V2. These are source-derived requests on the admitted domain, not RSS, allocator pages, actual timings, or compiled evidence. No global list/ABI change warranted.

## Exact proposed edit

Replace exactly one occurrence of `znc_eprintln(_zag_str_concat(" macos-arm64: unsupported external symbol or ABI: ", f.name));` with `znc_diag_eprintln2(" macos-arm64: unsupported external symbol or ABI: ", f.name);`. After this unique existing anchor, insert the one helper shown. Earlier file has zero occurrences of new name. Applied in memory only, old fragment gone, one new call and one definition.

```sylor
fn znc_eprintln(suffix: []u8) void {
    _zag_eprintln(znc_label(suffix));
}
```

```sylor


// Emit a single diagnostic payload and then the existing newline write.
// Both input slices are borrowed, valid and stable through this call.
fn znc_diag_eprintln2(a: []u8, b: []u8) void {
    let command: []u8 = znc_command();
    let lc: i64 = command.len;
    let la: i64 = a.len;
    let lb: i64 = b.len;
    let limit: i64 = 2147483647;
    if (lc > 0 && lc <= limit && la >= 0 && la <= limit - lc &&
        lb >= 0 && lb <= limit - lc - la) {
        let after_a: i64 = lc + la;
        let total: i32 = (after_a + lb) as i32;
        let owned: *i8 = _zag_malloc(total);
        let bytes: *u8 = owned as *u8;
        _zag_memcpy(owned, _zag_slice_ptr(command), lc as i32);
        if (la > 0) {
            _zag_memcpy(_zag_slice_ptr(bytes[lc..after_a]),
                _zag_slice_ptr(a), la as i32);
        }
        if (lb > 0) {
            _zag_memcpy(_zag_slice_ptr(bytes[after_a..total]),
                _zag_slice_ptr(b), lb as i32);
        }
        _zag_eprintln(bytes[0..total]);
        _zag_free(owned);
        return;
    }
    // Preserve the existing large valid-slice concatenation route and
    // release only the two independently owned result payloads.
    let suffix: []u8 = _zag_str_concat(a, b);
    let whole: []u8 = _zag_str_concat(command, suffix);
    _zag_eprintln(whole);
    _zag_str_free(whole);
    _zag_str_free(suffix);
}
```

## Source proof and limits

Actual std/rt.syl blob 73e930e8fc6420d20c72b124ca15a969e9281c5a: malloc takes i32 bytes, returns *i8, free consumes *i8, memcpy(dst *i8, src *i8, n i32) returns void, slice_ptr maps []u8 to *i8, eprintln takes []u8. No new primitive, split stdout, alternate cleanup, checking exemption or global string consumer. Only the named malloc result is freed on the admitted path. u8 pointer view is never independently released. Valid immutable parser slices may alias each other but cannot alias the new nonempty allocation. The old and new code require valid borrowed slices, lengths representable for the full original concatenation, and successful allocation. Oversized otherwise valid inputs retain old concat route and explicitly release only each separate owned result. No malformed-pointer/negative-length or identical OOM promise.

Given positive lc, guarded differences establish 0<lc<=total<=INT32_MAX, 0<=la,lb<=INT32_MAX. Only then sum and cast; no capacity×layout multiplier. Fresh destination partitions [0,lc),[lc,after_a),[after_a,total). Empty a/b skip pointer lookup and copy. High-bit/NUL bytes are payload, no terminator append. Native pointer slices use explicit hi and fixed byte stride; descriptors use frame scratch (x86 cg_lower_slice and ARM ac_lower_expr slice case). No one-past dereference. Source expressions at sole caller (literal, f.name) are pure reads; original subject and argument order are preserved. Prefix is sourced from existing znc_command.

Actual x86 ncodegen.syl a176bb7e925302a13c2841138d3615a11028f22e: public memcpy at 5914–5927 calls RT_MEMCPY, body 11054 onward bounds 16-byte unaligned vector chunks then words/tail; implementation preserves destination during byte tail. ARM acodegen.syl public memcpy 5370 and ac_emit_memcpy 10085 onward copy bounded bytes. Source/destination nonoverlap is true as allocated fresh. Actual eprintln on x86 and ARM writes same single message, followed by same separate newline. Failure increment/return unchanged. The analyzer directly recognizes the fallback bound class-4 results and corresponding named _zag_str_free, and the direct class-1 owner has named _zag_free after use. Expect the single old L0012 to disappear, but no claim of zero new errors/warnings until compiled on the exact target/edition; compare normalized sites, not shifted line numbers. Previously reported 387 L0012 / 427 total remains historical. No native run or new strict build was performed.

Before promotion: independent source and alias/owner review; when separately permitted, original host/edition and exact candidate identity; check old/new bytes and write boundaries, stdout and per-error count, multiple errors, UTF-8, empty, embedded zero, post-return original input access. Algebraic first-fit/first-over-limit without allocating gigabytes; check aligned/unaligned 7/8/9,15/16/17 lengths, guard/end bytes, exactly one matching allocation and free of total requested bytes, distinguish descriptors/page overhead. Preserve unrelated diagnostics. No speed/recursive claim without actual independent behavior and timing.


## Independent source-review result

Accepted for inactive research only, scoped to the edition-2026 host compiler and valid stable slices. The reviewer independently traced exact pointer slices and byte stride on both x86 and AArch64, bounded nonoverlapping copy, exact allocation arithmetic, separate message/newline writes and owned allocation release. **Edition 2027 is not qualified**: the ownership pass is active there and `_zag_memcpy` does not have a demonstrated nonretaining/borrowing parameter contract. Do not suppress the checker, change edition, or generalize the candidate. This is not evidence of a native fix or measured speed, nor a performance-layer or efficiency-layer promotion.
