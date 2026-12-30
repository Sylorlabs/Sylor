# Sylor 2027 developer kit for Apple Silicon

This local preview contains the Mac Archimedes executable, its bundled
standard library, selected examples, and first-party compiler sources.
It uses macOS system libraries and the compiler's embedded ad-hoc
signature.

## Unpack and run

Extract the archive into a working directory, then use the kit's launcher.
The directory may contain spaces.

```sh
mkdir -p "$HOME/Developer Tools"
tar -xzf sylor-2027-macos-arm64.tar.gz -C "$HOME/Developer Tools"
kit="$HOME/Developer Tools/Sylor-2027-macos-arm64"
"$kit/archimedes" version
(cd "$kit" && shasum -a 256 -c SHA256SUMS)
"$kit/smoke-test.sh"
```

You can add `"$kit"` to your shell's `PATH` for the current session.
`archimedes` is a launcher for `archimedes-macos-arm64`. The launcher
passes the compiler its absolute path so it can find the standard library
after relocation. Keep the launcher, compiler, and `std` directory together.

## Launch the portable examples

```sh
"$kit/archimedes" run "$kit/examples/readings.sylor" --report
"$kit/archimedes" run "$kit/examples/frost.sylor"
"$kit/archimedes" run "$kit/examples/starter.sylor"
"$kit/archimedes" run "$kit/examples/correlation.sylor" --report
"$kit/archimedes" run "$kit/examples/label.sylor" --report
"$kit/archimedes" run "$kit/examples/meter.sylor" -- 1250
```

Run it twice to see cache behavior. The app reads four embedded sensor
records. It prints a weighted total of 287 and a peak reading of 250.
Move just `readings.sylor` and run the same command with its new path.
The original project is in `examples/readings`. Frost shows exact threshold
updates alongside explicit binary arithmetic. Its source is
`examples/script27/frost.syls`. The generated project for starter is in
`examples/starter`. The kit includes expected output for seven packages,
including both gesture policies. The eighth uses its exit code.

The clearance example uses one independent progress value per control.
A native replay checks that the left control unlocks at 60% while the right
one remains locked at 21%. Success exits with code zero and prints nothing.
The same source package can export `clear_frost` and `frost_unlocked`
to a host that stores those values. The bundled `clearance.wasm` is a
reference output you can reproduce in a fresh directory.

```sh
"$kit/archimedes" run "$kit/examples/clearance.sylor" --no-cache
"$kit/archimedes" prepare "$kit/examples/clearance.sylor" --target wasm -o checked.wasm
cmp checked.wasm "$kit/examples/clearance.wasm"
```

Only the native replay runs here. See [the supported WebAssembly subset](docs/UNIVERSAL.md)
for the export and operation limits.

The destination label example reports 13 Unicode scalars in `Málaga • 東京 🌍`
and rejects truncated UTF-8. Its strict source project is
`examples/portable_utf8`. The package carries the captured `std:utf8` and
`std:range` modules, so the receiver can launch it with just the package
and the kit compiler executable.

The meter in `examples/portable_meter` estimates a charge at $0.32 per
kWh plus a $0.15 starting charge. Each tick is one watt-hour. A 1,250-tick
reading gives `0.55` USD. Ordinary runs accept up to 1,000,000 ticks.
The application's `--bulk` option accepts up to 10 trillion ticks. Large
readings use exact integer billing units and finish quickly with the
default settings. The trillion-tick example gives `320000000.15032` USD.
Use `-- --help` for usage.

```sh
"$kit/archimedes" run "$kit/examples/meter.sylor" -- --bulk 1000000000001
"$kit/archimedes" run "$kit/examples/meter.sylor" --archimedes-math=on --report -- 1000000
```

The second command demonstrates the guarded exact-decimal addition for a
runtime count. Running it with default settings also gives `320.15` USD.
With `--inferred-decimal=binary` the ordinary loop can round its result.
Large readings still use exact integer billing units.

Correlation prints `Nine-sample correlation` and `-375`. Its source
project is `examples/portable_correlation`. To run it without retaining a
local cache, pass `--no-cache`. Use these commands from a writable
directory to keep and run a checked executable.

```sh
"$kit/archimedes" prepare "$kit/examples/correlation.sylor" --safety=checked -o "Checked correlation"
./"Checked correlation"
```

Use `prepare` in a writable directory to keep a signed native executable.

```sh
"$kit/archimedes" prepare "$kit/examples/readings.sylor" -o readings
./readings
```

The record-slice source example averages the two most recent temperature
readings through a borrowed view of an `ArrayList[Reading]`. Copy the
project to a writable directory and build it with checked safety.

```sh
cp -R "$kit/examples/record_slices" "Recent readings"
"$kit/archimedes" "Recent readings/main.syl" --safety=checked -o recent
./recent
```

## Try the same swipe with two number settings

A player has cleared 59% of a frosted control. A swipe clears six percentage
points and five settle back. The control unlocks when at least 60% is clear.

```sh
"$kit/archimedes" run "$kit/examples/gesture.sylor" --report
"$kit/archimedes" run "$kit/examples/gesture.sylor" --inferred-decimal=binary --report
"$kit/archimedes" run "$kit/examples/gesture.sylor" --report
```

The default gives `0.6` and `Unlocked`. The binary override gives
`0.5999999999999999` and `Locked`. The final run returns to the default
and can reuse the first native program. Open `examples/script27/gesture.syls`
to inspect the calculation. Both runs start from the same package bytes.

Projects that need larger exact values can opt into the 16,384-digit
budget. The default exact budget is 4,096 digits. The wider budget retains
the same result for this gesture and has its own native cache identity.

```sh
"$kit/archimedes" run "$kit/examples/gesture.sylor" --inferred-decimal-digits=16384 --report
```

The same option works on direct edition-2027 source builds with exact
inference. See [real numbers](docs/REAL_NUMBERS.md) for limits and costs.

## Start a project

Run these commands from a writable directory that has no existing
`Threshold Demo` folder.

```sh
"$kit/archimedes" init --script "Threshold Demo"
(
  cd "Threshold Demo"
  "$kit/archimedes" main.syls -o threshold --no-zagd
  ./threshold
)
```

The program prints `Locked at 59%` and `Unlocked at 60%`. Change the
threshold in `main.syls` and recompile to try another boundary. For a
project with explicit types, run `"$kit/archimedes" init` in an empty
directory instead.

## Build a Mac program offline

Build the compact Script example and run the resulting native executable.

```sh
"$kit/archimedes" "$kit/examples/script27/score.syls" \
  --target macos-arm64 --no-zagd --no-foreground-cache -o score
./score
```

A new application should have its own project directory and a `sylor.mod`
with `edition = "2027"`. Use `@import("std:list")` and the other
`std:` imports from that project. The kit's own root manifest selects
edition 2026 for the compiler source.

Try the native image example with Metal and its automatic CPU fallback.

```sh
"$kit/archimedes" "$kit/examples/archimedes_device/main.syl" \
  --target macos-arm64 --dynamic --no-zagd --no-foreground-cache -o device-render
./device-render scene.ppm
```

The renderer writes a binary PPM and reports the selected execution route.
Pass `cpu` after the new output filename to select the software route.

## See how the player's preferences affect a decision

```sh
"$kit/archimedes" "$kit/examples/optimizer_demo/main.syl" \
  --target macos-arm64 --no-zagd --no-foreground-cache -o frostline
./frostline smooth
./frostline fps
./frostline memory
./frostline host-guarantee
```

Each mode replays eight inputs with the same simulated costs. Compare
the frame where the gate opens and the final input witness. The FPS
policy switches before frame 3 and rolls back before frame 6. The two
memory modes explain the difference between a requested budget and a
host guarantee. These are deterministic test inputs. The replay does
not reserve system memory or measure the display.

## Try an ordered binary32 reduction

Copy the example into a writable work directory and build both policies
with the same compiler.

```sh
cp -R "$kit/examples/ordered_f32" "Ordered float"
for mode in off performance; do
  "$kit/archimedes" "Ordered float/main.syl" --target macos-arm64 \
    --no-zagd --no-foreground-cache --archimedes="$mode" \
    --archimedes-report -o "ordered-$mode"
  "./ordered-$mode" 2
done
```

Both print `32762` quarter units. The first three products exercise
cancellation: adding 1 to 2²⁴ rounds to 2²⁴ before subtraction in binary32.
The remaining 16,381 products contribute one quarter each per pass.
The performance build reports `Archimedes reduction=ordered-fp`.
The optimized loop keeps separate multiply and add operations in source
order. See [the ordered reduction guide](docs/ADOT.md) for the proof
domain and a separate measured workload.

The `examples/slice_correlation` project contains a kernel over two
borrowed `[]f32` slices. Its nine-sample default prints `-375` in both
compiler modes. Copy the project and build `main.syl` with
`--archimedes=performance --archimedes-report` to see
`Archimedes reduction=ordered-fp`.

To measure this demo, warm up both programs with 3,072 passes each, then
repeat the following commands while alternating which runs first.

```sh
/usr/bin/time -lp ./ordered-off 3072
/usr/bin/time -lp ./ordered-performance 3072
```

Each run should print `50322432`. Compare medians of elapsed time,
retired instructions and maximum resident set size when available.
The timed process includes startup, allocation, initialization, all
passes and output. This repeatedly uses the same buffers and measures a
local workload. The smoke test checks output and the compiler report
without timing requirements.

## Run one portable package after moving the project

The packaged example combines compact Script, strict local modules, and
binary assets included with `#embed`.

```sh
cp -R "$kit/examples/portable_script" "My source project"
"$kit/archimedes" pack "My source project/main.syls" -o example.sylor
mv "My source project" "Moved source project"
"$kit/archimedes" run example.sylor --report
"$kit/archimedes" run example.sylor --report
"$kit/archimedes" run example.sylor --report --no-cache
```

Run packages from sources you trust. The first launch prepares a native
executable on this Mac. Later launches can reuse the verified image.
The report goes to standard error, and `--no-cache` skips persistent
reuse. Forward application arguments after `--`.

To keep a standalone executable for later use, prepare it explicitly.

```sh
"$kit/archimedes" prepare example.sylor -o example
./example
```

The same archive carries its validated source and data closure. Preparation
runs the compiler from this kit. See [source packages](docs/UNIVERSAL.md)
for supported inputs and limits.

## Provenance and scope

`PROVENANCE.txt` identifies the supplied compiler bytes and source
snapshot. `SHA256SUMS` covers the other shipped files and the provenance
manifest. The archive includes the repository's Apache License 2.0 text
in `LICENSE`. System frameworks are provided by macOS. This preview
contains the Mac compiler, standard library, compiler sources, example
projects, and their documentation. Linux compiler binaries, Hostbridge,
daemon and editor installers, and public notarization are outside this kit.

## Build a kit from a checkout

From the Sylor checkout's `zag-poc` directory, provide a locally built
Apple Silicon Archimedes executable and a new archive path.

```sh
bash tools/package-macos-devkit.sh /path/to/archimedes \
  /path/to/sylor-2027-macos-arm64.tar.gz
```

The builder preserves the compiler bytes and embedded signature, checks
the staged kit, and normalizes archive ordering, ownership, and timestamps.
The selected checkout files and compiler binary are the reproducibility
inputs. The provenance manifest fingerprints them independently.
