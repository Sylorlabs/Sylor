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

## Launch the packaged example

```sh
"$kit/archimedes" run "$kit/examples/readings.sylor" --report
```

Run it twice to see cache behavior. The app reads four embedded sensor
records. It prints a weighted total of 287 and a peak reading of 250.
Move just `readings.sylor` and run the same command with its new path.
The original project in `examples/readings` is included for inspection.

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
