# Sylor 2027 Linux developer kit

Choose the archive for your host. Use `linux-x86_64` on x86-64 and
`linux-arm64` on AArch64. The kit includes the first-party Archimedes compiler,
its source library, and four self-contained `.sylor` packages. It needs a Linux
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
```

Gesture opens the gate at 60% with exact arithmetic. The explicit binary
run stays below the threshold. Frost shows a sequence of exact updates,
readings uses embedded sensor records, and starter shows a complete Script
project. Run trusted packages. A package runs with your ordinary permissions.

The original projects are in `examples/script27`, `examples/readings`
and `examples/starter`. The smoke test builds all four packages from those
sources and compares their bytes with the shipped files.

To make an executable in an existing work directory, use the absolute
path to the kit and prepare its package there.

```sh
kit="$(pwd -P)"
mkdir -p "$HOME/sylor-work"
cd "$HOME/sylor-work"
"$kit/archimedes" prepare "$kit/examples/readings.sylor" -o readings
./readings
"$kit/archimedes" init --script 'Threshold Demo'
```

On Linux x86-64, `run` and `prepare` use a position-independent
executable by default. Pass `--static-pie` when building a standalone
file directly, for example `./archimedes main.syls --static-pie -o app`.
This avoids relying on a fixed load address under emulation. See the
[layout guide](docs/X86_STATIC_PIE.md) for the measured scope and flags.

The smoke test builds against the bundled standard library, prepares an
executable from an embedded-data package, and checks cold, cached, and fresh
runs of every example. It verifies that the exact and binary cache entries
remain distinct. Its compiler invocations use a clean environment and private
temporary directory.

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
the bundled source inventory. It rebuilds all four portable packages from
first-party sources. Repeated runs using the same inputs and host archive
tools produce identical archives. The generated archive checksum is for
distribution integrity. For a cross-assembled archive, run
`./smoke-test.sh` on the target host after extraction.
