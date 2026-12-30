# Sylor 2027 Linux developer kit

Choose the archive for your host. Use `linux-x86_64` on x86-64 and
`linux-arm64` on AArch64. The kit includes the first-party Archimedes compiler,
its source library, and eight self-contained `.sylor` packages. It needs a Linux
host and ordinary shell utilities. Native builds use the bundled compiler
offline, without a system C toolchain.

Verify the archive with its adjacent checksum before extracting it.

```sh
sha256sum -c sylor-2027-linux-x86_64.tar.gz.sha256
tar -xzf sylor-2027-linux-x86_64.tar.gz
cd Sylor-2027-linux-x86_64
sha256sum -c SHA256SUMS
./smoke-test.sh
```

Run the bundled apps with this compiler.

```sh
./archimedes run examples/gesture.sylor
./archimedes run examples/gesture.sylor --inferred-decimal=binary
./archimedes run examples/frost.sylor
./archimedes run examples/readings.sylor
./archimedes run examples/starter.sylor
./archimedes run examples/correlation.sylor --report
./archimedes run examples/label.sylor --report
./archimedes run examples/meter.sylor -- 1250
```

Gesture opens the gate at 60% with exact arithmetic. The explicit binary
run stays below the threshold. Frost shows a sequence of exact updates,
readings uses embedded sensor records, and starter shows a complete Script
project. Correlation multiplies nine sample pairs through two read-only
typed slices and prints `-375`. Pass `--no-cache` to run it without retaining
a local cache. Run trusted packages. A package runs with your ordinary
permissions.

The original projects are in `examples/script27`, `examples/readings`,
`examples/starter`, `examples/portable_correlation`, `examples/portable_utf8`,
`examples/portable_meter`, and `examples/portable_frost`. The smoke test rebuilds all eight packages
from their sources and compares their bytes with
the shipped files.

The clearance example uses one independent progress value per control.
A native replay checks that the left control unlocks at 60% while the right
one remains locked at 21%. Success exits with code zero and prints nothing.
The same source package can export `clear_frost` and `frost_unlocked`
to a host that stores those values. The bundled `clearance.wasm` is a
reference output you can reproduce in a fresh directory.

```sh
./archimedes run examples/clearance.sylor --no-cache
./archimedes prepare examples/clearance.sylor --target wasm -o checked.wasm
cmp checked.wasm examples/clearance.wasm
```

Only the native replay runs here. See [the supported WebAssembly subset](docs/UNIVERSAL.md)
for the export and operation limits.

Exact inference has a 4,096-digit default budget. Pass
`--inferred-decimal-digits=16384` on a direct edition-2027 build or a package
launch to use the wider exact budget. This runs the same gesture with a
separate native cache entry.

```sh
./archimedes run examples/gesture.sylor --inferred-decimal-digits=16384 --report
```

See [real numbers](docs/REAL_NUMBERS.md) for where the budget applies.

To make an executable in an existing work directory, use the absolute
path to the kit and prepare its package there.
The separate `record_slices` source example averages the two most recent
temperatures through a borrowed view of an `ArrayList[Reading]`.
The destination label example reports 13 Unicode scalars in `Málaga • 東京 🌍`
and rejects truncated UTF-8. Its strict source project is
`examples/portable_utf8`. The package carries the captured `std:utf8` and
`std:range` modules, so the receiver can launch it with just the package
and the kit compiler executable.

The `slice_correlation` project computes an ordered checksum from two
borrowed binary32 slices.

The meter estimates a fixed charge of $0.15 plus $0.32 per kWh. One tick
is one watt-hour. A 1,250-tick reading gives `0.55` USD. Ordinary runs
accept up to 1,000,000 ticks. The application's `--bulk` option accepts
up to 10 trillion ticks. Large readings use exact integer billing
units and finish quickly with default settings. The trillion-tick
example gives `320000000.15032` USD. Use `-- --help` for usage.

```sh
./archimedes run examples/meter.sylor -- --bulk 1000000000001
./archimedes run examples/meter.sylor --archimedes-math=on --report -- 1000000
```

The second command demonstrates the guarded exact-decimal addition for a
runtime count. Running it with default settings also gives `320.15` USD.
With `--inferred-decimal=binary` the ordinary loop can round its result.
Large readings still use exact integer billing units.

```sh
kit="$(pwd -P)"
mkdir -p "$HOME/sylor-work"
cd "$HOME/sylor-work"
"$kit/archimedes" prepare "$kit/examples/readings.sylor" -o readings
./readings
"$kit/archimedes" prepare "$kit/examples/correlation.sylor" --safety=checked -o "Checked correlation"
./"Checked correlation"
cp -R "$kit/examples/record_slices" "Recent readings"
"$kit/archimedes" "Recent readings/main.syl" --safety=checked -o recent
./recent
cp -R "$kit/examples/slice_correlation" "Slice correlation"
"$kit/archimedes" "Slice correlation/main.syl" -o correlation
./correlation
"$kit/archimedes" init --script 'Threshold Demo'
```

On Linux x86-64, `run`, `prepare` and eligible standalone edition-2027
source builds use a position-independent executable by default. Pass
`--image-layout=fixed` to select the established fixed layout or
`--image-layout=pie` to require PIE. See the
[layout guide](docs/X86_STATIC_PIE.md) for eligible modes and measurements.

The smoke test builds against the bundled standard library, prepares an
executable from an embedded-data package, and checks cold, cached, and fresh
runs of every example. It verifies separate cache entries for the default
exact, binary, wider exact and meter math profiles. Its compiler invocations use a clean
environment and private temporary directory.

## Assemble a release from a Sylor checkout

Supply the Linux compiler image, its recorded SHA-256 from the build, the
matching source tree, and a native Archimedes packer. The packer may run on
Apple Silicon macOS or Linux. The Bash script also needs GNU tar or bsdtar,
gzip, and a SHA-256 utility.

```sh
bash tools/package-linux-devkit.sh linux-x86_64 \
  /path/to/linux-x86_64/archimedes "$linux_compiler_sha256" \
  /path/to/native/archimedes /path/to/compiler-source/zag-poc \
  /path/to/sylor-2027-linux-x86_64.tar.gz
```

The compiler input must come from the supplied source snapshot. The
packager verifies the input digest and ELF target and independently records
the bundled source inventory. It rebuilds all eight portable packages from
first-party sources. Repeated runs using the same inputs and host archive
tools produce identical archives. The generated archive checksum is for
distribution integrity. For a cross-assembled archive, run
`./smoke-test.sh` on the target host after extraction.
