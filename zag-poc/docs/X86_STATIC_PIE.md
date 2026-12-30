# Position-independent Linux x86-64 applications

For `archimedes run` and `prepare`, the automatic Linux x86-64 output
is a static position-independent executable (PIE). A single [.sylor
package](UNIVERSAL.md) can be prepared this way without shipping any
processor-specific code. On Linux x86-64 a compatible Archimedes host is
still needed to prepare it. The resulting executable starts directly.

```sh
archimedes prepare demo.sylor --target linux-x86_64 -o demo
archimedes prepare demo.sylor --target linux-x86_64 --image-layout=fixed -o demo-fixed
archimedes demo.syls --target linux-x86_64 -o standalone
archimedes demo.syls --target linux-x86_64 --image-layout=fixed -o standalone-fixed
```

The package override `--image-layout=pie` has the same meaning and cache
identity as `auto` on this target. The fixed image has an independent cache
identity for each safety and decimal mode. Explicit `pie` and `fixed`
apply only to Linux x86-64. A later argument after `--` belongs to the
application.

For direct Linux x86-64 source builds, `--image-layout=auto` is the
default. Eligible edition-2027 standalone executables use PIE, including
checked builds. Edition-2026 builds retain the established fixed layout
by default. Use `--image-layout=pie` or the existing alias `--static-pie`
to require a PIE. Use `--image-layout=fixed` to keep the fixed executable
layout. Use one spelling per build.

## What the compiler generates

Archimedes marks addresses of read-only bytes and zero-filled runtime
storage in its own machine representation. A marked address becomes a
seven-byte instruction that adds the signed displacement to the next
instruction address. If the loader adds the same base to both addresses,
their difference stays fixed. Integer constants, including values equal
to segment addresses, retain their numeric value. Indexed registry loads
reuse the overwritten destination as the base register. They need no
scratch-register spill around a system call.

The ELF64 writer emits a zero-based `ET_DYN` image with entry offset 232.
It has exactly three load segments, no interpreter and no dynamic linker.

| Segment | Relative byte address | Access | Contents |
| --- | ---: | --- | --- |
| Code | 0 | Read and execute | Headers and instructions |
| Data | 62,914,560 | Read | Constants and byte strings |
| Zero-fill | 130,023,424 | Read and write | 262,144 bytes of runtime and global storage |

The writer checks that segments do not overlap. The launcher checks
the host and image profile before using a prepared image. A static PIE
has no unresolved external calls. Auto retains the established output
path for external links and C ABI imports, objects, debug, hot reload,
build receipts and immediate `--run`. An explicit PIE request on those
paths fails with `A2713`. Eligible direct builds use the foreground
machine-code cache with distinct identities for fixed and PIE output.
Checked builds inherit the existing foreground-cache bypass. Package
caching is separate.

## Verification on Apple Silicon

These are reliability observations on a Linux x86-64 guest under
emulation on Apple Silicon. They do not establish what caused the
intermittent fixed-layout failures or predict a rate on native hardware.

The [large decimal guard](../tests/exact_script_guards/large.syls) was
compiled inside the guest with the same flags on the historical compilers,
adding `--static-pie` only for the relative build. Every successful launch produced the exact
expected output and empty standard error.

| Compiler SHA-256 prefix | Attempts per layout | Fixed launch failures | PIE launch failures |
| --- | ---: | ---: | ---: |
| `7ac6dbfaf58a812f` | 1,000 | 3 | 0 |
| `c7b7fc17358f7a49` | 1,500 | 7 | 0 |

The second compiler used the register-reuse change above. Starting from
a Mac cross-build, it rebuilt itself twice inside the guest with an empty
tool search path. The original and both generations had SHA-256
`c7b7fc17358f7a49bf6ed60bb541dd14ad6ad99c0ed2cfbc3fadca13d9b5c60a`.
Its fixed
decimal output was identical to the first build's fixed output.
The Linux kit built with the second compiler passed eight consecutive
offline smoke tests. Two builds of each Linux archive produced identical
bytes. The macOS interpreter independently ran the floating-point and
integer package witnesses.

```sh
ZNC="$PWD/archimedes" bash tests/run_x86_static_pie.sh
ZNC="$PWD/archimedes" bash tests/run_universal_options.sh
ZNC="$PWD/archimedes" bash tests/run_x86_decimal.sh
```

The first two gates can cross-compile on macOS arm64 and Linux arm64.
The first runs both output layouts on Linux x86-64. The third uses
Linux x86-64 or the pinned, bounded [Hostbridge](HOSTBRIDGE.md)
witness on Apple Silicon.

### Compiler identity under translation

The foreground cache uses a digest of the compiler image. In the translated
Linux x86-64 guest, a direct read of `/proc/self/exe` failed while resolving
the same procfs link returned the absolute executable path. If the direct
read fails, Archimedes tries that path, checks the native executable header,
and confirms the procfs path again. Failure leaves the code cache unavailable
and compilation continues.

Two 11,990,116-byte builds with distinct contents were alternated in
one project. Each switch stored a fresh result and running either build
through its symlink hit the same entry. The resulting sample executables
were identical. The `decimal_digits` suite also verifies the recorded
image byte count and a symlink cache hit. With the cache disabled, this
lookup only needs the full image for a current advisory profile plan.
