# Linux x86-64 numeric storage in Sylor 2027

On Linux x86-64, edition 2027 uses the natural width of primitive scalar
storage. For the affected primitives that width is both their size and their
alignment.

| Primitive | Size and alignment |
| --- | ---: |
| `bool`, `i8`, `u8` | 1 byte |
| `i16`, `u16` | 2 bytes |
| `i32`, `u32`, `f32` | 4 bytes |
| `i64`, `u64`, `isize`, `usize`, `f64`, pointers | 8 bytes |

Pointer indexing, typed slices, list allocation and growth, and
`@sizeOf` / `@alignOf` agree on the representation. Signed narrow loads
extend the sign and unsigned loads extend with zeroes. Checked raw pointer
access uses the scalar's byte width and alignment. Typed `zalloc` and
`zfree` use matching byte counts for allocation and release.

Ordinary records retain a word boundary between scalar fields. A
three-field record of `i32`, `u32` and `i16` still occupies 24 bytes.
Slice descriptors retain their two-word layout. Frame slots and internal
argument transport use words. The low four bytes of addressable `f32`
store a binary32 bit pattern. A load widens it for expression transport,
and an explicit conversion to `f32` rounds to binary32. This change covers
memory and conversion boundaries. The existing x86 expression arithmetic
continues to transport and evaluate floating-point expressions as doubles.

Edition 2026 retains its word layout and existing packed-byte buffers.
Treat the 2026 and 2027 in-memory numeric layouts as separate ABIs.

## Division and remainder

An executable still reports the division-by-zero diagnostic and exits
134 for a zero divisor, for both division and remainder. The text-only
x86-64 object mode takes the processor's divide exception for a zero
divisor, so a standalone export with arithmetic needs no diagnostic data
section or runtime import. Both modes handle a divisor of `-1` inline.
The signed minimum divided by `-1` wraps and its remainder is zero.

## Verification

```sh
ZNC=/path/to/archimedes bash tests/run_x86_2027_layout.sh
```

A native Linux x86-64 run checks the ordinary and checked executables,
including array and list values, signs, sizes, alignment, binary32 bits,
invalid alignment and the zero-divisor diagnostic. Cross hosts check the
generated ELF targets, the standalone remainder object, and the selected
binary32 load, store and SSE conversions. Set `ZAG_X86_2026_BASELINE` to a
pre-change compiler to compare the complete legacy control executable.

Development validation executed the ordinary and checked integer and
binary32 ELF fixtures in the repository's bounded Hostbridge interpreter on
Apple Silicon. To reproduce the scalar execution, run
`ZNC=/path/to/archimedes bash tests/run_hostbridge_scalar.sh`.
The binary32 fixture also ran as a native ARM64 control. A Linux self-host
bootstrap and execution on Linux x86-64 hardware remain separate checks.
