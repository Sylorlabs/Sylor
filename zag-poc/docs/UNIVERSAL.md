# Sylor 2027 source packages

Archimedes can pack a project-local Sylor program into a `.sylor` file
and run that package directly on a supported native host. Preparation
invokes Sylor's own compiler and publishes an executable for the caller.

```sh
archimedes pack src/main.syl -o app.sylor
archimedes pack scripts/main.syls -o script.sylor
archimedes run script.sylor --report -- "app argument"
archimedes prepare script.sylor -o script
archimedes prepare script.sylor -o script-linux --target linux-x86_64
archimedes prepare script.sylor -o script-arm --target linux-arm64
```

Preparation defaults to the running compiler's native target. It emits signed
Mach-O for `macos-arm64` and static ELF for `linux-x86_64` and `linux-arm64`. The package carries its
source and data, with project-relative paths. You can move or delete the
original project before preparing it. Package bytes are deterministic
across equivalent project locations. Script executables can include a
private staging path in runtime diagnostics, so rebuilding a Script
package can produce different executable bytes.

The same four examples ran on Apple Silicon macOS, Linux ARM64 in a virtual
machine and Linux x86-64 under emulation. Each host used its own Archimedes
executable and an empty search path. All 16 outputs per host matched across
fresh, cached and cache-disabled runs, including the binary override for
the gesture and a return to exact arithmetic. These checks measure behavior.
The macOS gate separately exercises prepared Linux x86-64 code through
Sylor's bounded interpreter.

## Freestanding WebAssembly preparation

From [the portable frost example](../examples/portable_frost) with an
edition-2027 compiler:

```sh
archimedes pack main.syl -o frost.sylor
archimedes prepare frost.sylor --target wasm -o frost.wasm
archimedes prepare frost.sylor --target macos-arm64 -o frost-mac
archimedes prepare frost.sylor --target linux-x86_64 -o frost-linux
archimedes prepare frost.sylor --target linux-arm64 -o frost-linux-arm
```

The same source package can produce a Wasm 1 module or a native executable.
The package contains source. The Wasm output is a private, non-executable
file and can be passed to a compatible embedding host. Each public function
other than the native entry `main` becomes a named Wasm function export.
The module requires no imports or linear memory. `archimedes run` continues
to prepare and launch native executables for the current host.

The WebAssembly profile accepts one strict `.syl` module with a
`fn main() i32` and one or more public exports. Functions use explicit
`i32` parameters and results and return on every path. Bodies can use
initialized `i32` or `bool` locals, local assignment, direct calls,
`if`/`else`, `while`, `break`, `continue` and returned expressions.
Scalar operations include signed comparisons, short-circuit Boolean logic,
and wrapping addition, subtraction and multiplication when the left operand
has type `i32`. Integer literals use decimal digits up to 2,147,483,647.
Every intermediate in a literal-only expression must fit signed `i32`.
For portable wrap, use a typed left operand, for example
`let maximum: i32 = 2147483647; let wrapped: i32 = maximum + 1;`. To negate
a variable with wrapping semantics, subtract it from an `i32` zero.
Native backends can evaluate untyped intermediate values at machine-word
width, so the package profile refuses ambiguous cases.

Calls must resolve directly to a declared scalar function with exact
arity. Reserved native names and calls to the native entry point are
unsupported. The compiler also refuses division, casts, floating-point
values, length queries, aggregate storage, imports and embedded files
before publication. This target uses a fixed scalar policy and rejects
package compiler options.

In the example, the host keeps one integer clearance value per control. It
calls `clear_frost(cleared, gesture)` to obtain a new value and
`frost_unlocked(cleared)` to check the interaction threshold. A gesture
takes one control from 59% to 60% cleared and unlocks it. A second control
stays independent. The native executable runs the same replay as a self-check.
An embedding host owns input collection, rendering, and state between calls.

`tests/run_archimedes_universal_wasm.sh` checks that one package prepares all
four formats offline using the first-party compiler. It runs the native
reference on the current host and exercises the Wasm exports with the
bounded first-party fixture. The tests also cover arithmetic wrapping and
intermediate comparisons, short-circuiting, shadowing, and loop control.
The fixture recognizes only its expected modules. The compiler does not execute WebAssembly or build a browser UI.

## Linux x86-64 image layout

The same package prepares a static position-independent executable (PIE)
on Linux x86-64 by default. The loader can choose the base address. The
package needs no interpreter, system linker, or shared runtime. On other
targets `--image-layout=auto` uses their usual native image.

```sh
archimedes prepare script.sylor --target linux-x86_64 --image-layout=pie -o app
archimedes prepare script.sylor --target linux-x86_64 --image-layout=fixed -o fixed
archimedes main.syl --target linux-x86_64 --static-pie -o standalone
```

With `run`, the fixed override and the default have separate cached
images. On Linux x86-64 an explicit `pie` selects the same image as `auto`.
Neither choice changes the package. Fixed addresses showed intermittent
startup failures under x86-64 emulation on Apple Silicon. See the
[layout checks](X86_STATIC_PIE.md) for the measured scope and limits.

## First launch and reuse

Run a trusted package with native Archimedes on Apple Silicon macOS,
Linux x86-64 or Linux ARM64. The first run prepares a host executable from a private
snapshot of the package. An eligible later run reuses the prepared bytes.
The app inherits the caller's working directory, environment and streams.
Arguments after `--` go directly to the app, with the staged executable
path supplied as `argv[0]`. Archimedes returns the app's exit code and sends
preparation diagnostics to stderr.

```sh
archimedes run app.sylor
archimedes run app.sylor --no-cache --report -- --user-option "two words"
```

`--no-cache` prepares a fresh executable without accessing the launch cache.
`--report` prints the host target and reports a cache hit, miss, explicit
disable, or unavailable cache. A missing or unsuitable home directory
permits preparation without persistent reuse.

The cache holds up to 32 reusable records under a user-owned, mode-0700
`~/.sylor-apps`. Its mode-0600 files contain exact package bytes, the host
target, the effective compiler options, and the compiler's native file
identity. Archimedes checks the complete record length, checksum and native
image before use. Each launch checks a primary slot and, if needed, one
alternate. A valid image in either slot avoids recompilation. If both
contain other applications, preparation replaces the primary slot.
An updated compiler or an invalid record cannot produce a cache hit. Different option profiles can
reuse separate images of the same package. An explicitly chosen default
uses the same record as the omitted option. Only images at most 8 MiB
are retained. Every launch materializes the checked image in a fresh private
directory. Archimedes removes that directory on normal completion.

On Linux the launcher identifies its compiler through `/proc/self/exe`.
If the procfs descriptor cannot identify the native compiler, Archimedes
checks the kernel's absolute link target as a regular native executable
with final-component symlink following disabled.

`run` executes the package with the caller's permissions. Use it for source
you trust. Package and cache checksums detect integrity errors.

```sh
ZNC=/path/to/archimedes bash tests/run_universal_launch.sh
ZNC=/path/to/archimedes bash tests/run_universal_profiles.sh
```

## Developer compiler options

Both `prepare` and `run` accept these options before any application argument
separator. They apply to the generated image for that invocation. Package
contents stay the same.

| Option | Default | Native targets |
| --- | --- | --- |
| `--image-layout=auto\|pie\|fixed` | `auto` | `auto` on every native target, explicit layouts on Linux x86-64 |
| `--archimedes=off\|performance\|balanced` | `balanced` | macOS arm64 |
| `--archimedes-math=off\|on` | `off` | macOS arm64, Linux x86-64 and Linux ARM64 |
| `--inferred-decimal=exact\|binary` | `exact` | macOS arm64, Linux x86-64 and Linux ARM64 |
| `--inferred-decimal-digits=4096\|16384` | `4096` | All three native targets with exact arithmetic |
| `--safety=checked` | Standard native access mode | macOS arm64, Linux x86-64 and Linux ARM64 |

The math opt-in enables proven exact decimal series and eligible guarded
`i64` range sums on all three native targets. On Apple Silicon it also
permits machine-level rewrites in performance or balanced mode.
Each native target caches math-on separately from the
default or explicit math-off profile. Archimedes rejects invalid values,
repeated options, unsupported target combinations and math optimization
with `--archimedes=off`. See the [numeric guide](REAL_NUMBERS.md)
for exact and binary arithmetic and the [target support contract](SUPPORT.md)
for checked access.

```sh
archimedes prepare app.sylor -o app --target linux-arm64 --archimedes-math=on
archimedes run app.sylor --archimedes-math=on --report
archimedes run app.sylor --inferred-decimal-digits=16384 --report
archimedes run app.sylor --inferred-decimal=binary --safety=checked -- --archimedes=off
```

The last `--archimedes=off` is an application argument.

The [fixed-rate meter](../examples/portable_meter) reads a whole watt-hour
count and uses exact decimal addition for its ordinary readings. A
1,250-tick reading gives `0.55` USD. Larger readings use integer billing
units so even the 1,000,000,000,001-tick example returns
`320000000.15032` USD quickly with the default settings. The ordinary
loop can round under `--inferred-decimal=binary`. The larger readings
remain exact under that setting.

```sh
compiler="$(pwd -P)/archimedes"
cd examples/portable_meter
"$compiler" pack main.syls -o meter.sylor
"$compiler" run meter.sylor -- 1250
"$compiler" run meter.sylor -- --bulk 1000000000001
"$compiler" run meter.sylor --archimedes-math=on --report -- 1000000
```

The final command demonstrates guarded exact addition with a runtime
count. It gives `320.15` USD with or without math opt-in.

Selecting a larger budget lets inferred exact values grow when needed.
The default and explicit `4096` share a cached image. The `16384` and
`binary` settings each use separate images. A digit budget with binary
arithmetic is an error. Exceeding an exact limit produces a diagnostic
instead of silently rounding the result.

```sh
ZNC=/path/to/archimedes bash tests/run_universal_options.sh
```

## Closed project inputs

The entry must belong to an edition-2027 project. The manifest may
contain package name, version, and edition. The closure includes the
entry and all reachable explicit local `.syl` imports, including
qualified imports and parent-relative imports within the project.
Only the entry can be a `.syls` file. A compact entry can use functions,
bindings, conditions, ranges, and strict local modules. It uses the
compiler-owned console and Script execution support. Compact additive
helpers can use compiler-inferred exact signatures. Package source still
uses ordinary `def` syntax for those helpers. Automatic
standard-library loads, filesystem and environment helpers, subprocess
helpers, maps, and interpolated expressions are outside this Script
profile. Some automatic loads are triggered by source text in the
ordinary Script parser, even inside comments or string literals, so the
packer rejects those spellings wherever they appear in a Script entry.

An ordinary `.syl` module can embed a project resource with a
source-relative literal on one line.

```syl
pub fn logo() []u8 {
    return #embed("../assets/logo.bin");
}
```

The `#embed` expression declares the resource. Packaging captures its
exact bytes, including NULs and empty files, and stores shared references
once. Preparation rejects missing and unreferenced resource records.
Use a strict module for embeds consumed by a compact Script. Resource
paths cannot be source files or project-control paths. Package aliases,
linked libraries, foreign declarations, machine-control directives, and
non-package project configuration are outside the package contract.
Standard-library imports are limited to the capture rule below.

Sources, resources, and directories use lowercase ASCII names within
the project. The packer rejects symlinked files and project-local
directories on capture, verifies that opened inputs are bounded regular
files, and checks their size again after reading. Keep the project tree
stable while packing.

## Capture portable standard modules

An ordinary strict `.syl` module can import `std:range` for bounded
integer ranges and `std:utf8` for Unicode scalar decoding and UTF-8
validation. The packer captures the exact module sources embedded in the
compiler and rewrites each import to an archive-local path. Each module
appears once, including when different project files import it. Both
modules have no further dependencies. The compiler rejects a project
path named `sylor-stdlib` during capture, including a symbolic link at
that path. Projects that use neither module keep their ordinary local
import behavior.

Preparation uses the captured source and validates it like any other
package module. It uses neither the receiver's installed standard library
nor files in the receiver's working directory. The package format is
unchanged, and existing range-only archives still work. Preparing a
UTF-8 package requires a compiler that recognizes the exact captured
`std:utf8` source. Its reserved archive path and source bytes must both
match for the module's legacy borrow annotations to be accepted.

The [sampling schedule](../examples/portable_range) uses the public
range API to sum sample times at 0, 5, 10, and 15 minutes. It also checks
that a reverse preview stops at its two-sample budget.

```sh
compiler="$(pwd -P)/archimedes"
cd examples/portable_range
"$compiler" pack main.syl -o schedule.sylor
"$compiler" run schedule.sylor --report
```

The [destination label](../examples/portable_utf8) uses both modules. It
counts 13 Unicode scalars in `Málaga • 東京 🌍`, decodes the first three
non-ASCII scalars and rejects a truncated final character. Run the
following from the source checkout with a compiler at `./archimedes`.

```sh
compiler="$(pwd -P)/archimedes"
cd examples/portable_utf8
"$compiler" pack main.syl -o label.sylor
"$compiler" run label.sylor --report
```

Copy `label.sylor` and a compatible compiler to a recipient directory
to prepare it with `archimedes prepare label.sylor --safety=checked -o label`.

## Borrow numeric slices in a strict module

A strict `.syl` module in a package can declare ordinary function
parameters such as `samples: @borrows []f32`. The portable borrow profile
covers `[]i32`, `[]i64`, `[]f32` and `[]f64`. The compiler checks the
shared borrow when it prepares the native image, so the function cannot
mutate through the view. The caller owns the allocation and releases it
after the function returns. Mutable borrow and raw pointer annotations,
foreign declarations and direct runtime names beginning with `_zag_` or
`__zag_` remain outside the package contract.

The [portable correlation project](../examples/portable_correlation)
uses a strict module to compute an ordered dot product with two borrowed
binary32 slices. Its Script entry prints `Nine-sample correlation` and
`-375`.

```sh
compiler="$(pwd -P)/archimedes"
cd examples/portable_correlation
"$compiler" pack main.syls -o correlation.sylor
"$compiler" run correlation.sylor --report
"$compiler" prepare correlation.sylor --safety=checked -o correlation
./correlation
```

On macOS arm64, `run` also accepts `--archimedes=off` and
`--archimedes=balanced` for this package. Use a compiler with numeric
slice borrow support to pack and launch this example. The package format
is unchanged, and earlier readers can refuse the annotation.

## Format and limits

A strict source-only package still uses `SYLOR-SOURCE-1` followed by a
newline. A package with a Script entry or embedded resources uses
`SYLOR-SOURCE-2`. Both store the length-prefixed entry path and a counted,
lexically ordered sequence of module path and source fields. Version 2
adds a counted, lexically ordered sequence of resource path and content
fields after the module sequence. Lengths and counts are little-endian
unsigned 32-bit integers. The final 64 ASCII characters encode the SHA-256
checksum of all preceding bytes. The checksum detects changes. Publisher
authentication is outside both formats.

The reader accepts at most 4 MiB total, 128 module and resource records
combined, 256 KiB per record, 240 bytes per path, 32 levels of module
nesting, and 256 import and embed references combined. The validator
caps counted expanded source and counted embedded bytes at 8 MiB each.
Repeated resource references share one record and count separately
toward the expanded byte limit. The validator checks paths, lengths,
ordering, collisions, reachability, cycles, and syntax before creating a
mode-0700 staging directory. Preparation stages only that validated
closure. The executable can be at most 64 MiB. Normal completion removes
the staging files. An interrupted process can leave a private stage
under `/tmp`. Both commands require an explicit, new output path and
refuse an existing path or symlink.

The test gate exercises version-1 compatibility, deterministic version-2
packages, detached preparation, local binary resources, forged layouts,
and the portable Script restrictions.

```sh
ZNC=/path/to/archimedes bash tests/run_archimedes_universal.sh
```

## Cross-target execution

The execution gate packs one strict edition-2027 entry with a chain of local
imports and an embedded binary readings table. It removes the source
project, prepares all three targets from the same unchanged package and
checks their executable headers. The host executable prints a count, a
weighted total and a peak reading. The gate compares exact stdout and
checks the exit status.

On Apple Silicon, the Mach-O runs natively. The gate embeds the x86-64 ELF
in the bounded first-party Hostbridge witness and verifies both execution
modes. On Linux, the executable for the matching CPU runs natively.
The gate also runs the readings package, the frost example and the generated
frost starter through the host's launcher twice. The ARM64 Linux check
builds and runs an ordinary edition-2027 program with no explicit target
and verifies that it emits AArch64 code and prints binary floating-point
values correctly.

```sh
ZNC=/path/to/archimedes bash tests/run_archimedes_universal_exec.sh
```

Review packages before preparing them and apply the same trust decisions
to the executable as to one built from any other supplied source.
The package format has no stable executable ABI across compiler versions.
