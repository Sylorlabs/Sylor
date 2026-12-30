# Automatic device selection for a depth-aware tint

This Sylor 2027 example applies one fixed-point color operation to a generated scene.
The Apple Silicon build selects Metal for eligible work and returns the same
packed color and depth values through the Sylor CPU implementation when device
work is unavailable or outside the policy. The portable standard module also
offers two deliberately constrained software profiles for testing selection and
batching under older GPU-like limits.

Build and run the image example from the `zag-poc` directory on Apple Silicon.

```sh
archimedes examples/archimedes_device/main.syl --target macos-arm64 --dynamic -o device-render
./device-render scene.ppm
./device-render reference.ppm cpu
cmp scene.ppm reference.ppm
```

The defaults render a 256 by 128 image. The program prints the route, reason and
dispatch count, plus Metal capability details when present. Use a new output
path. The optional arguments are the route, width, height and device budget in
bytes.

```sh
./device-render capped.ppm auto 128 64 8192
./device-render no-device.ppm no-device 128 64 8192
./device-render amd-profile.ppm sim-amd 24 17 8192
./device-render nvidia-profile.ppm sim-nvidia 24 17 8192
```

`sim-amd` and `sim-nvidia` explicitly select the software profiles and exercise
padded groups of 64 and 32 lanes respectively, capped at four and two groups.
Their buffer limits are 2,048 and 512 bytes. These are illustrative constraints.
The AMD and NVIDIA profiles execute on the CPU and carry no hardware certification.
The optional `no-device` route injects an unavailable device and exercises the
automatic CPU path without opening Metal.

## Behavior and bounds

Import `std:archimedes_device` for the portable task, policies and CPU fallback.
The macOS example's `metal_blend_auto` adapter uses the existing native
Metal.framework and libobjc bindings. Eligible work creates a pipeline from
one embedded fixed shader through Metal's first-party runtime API. Archimedes
emits the executable directly. The example uses no standalone shader compilation
step, external command, or privileged device access.

The automatic policy starts with a 4,096-pixel threshold and a 4 MiB device
buffer budget. It clamps each batch to the requested budget, the backend's
buffer cap and the available dispatch size. The portable policy caps a group
at 256 lanes and a dispatch at 4,096 groups. Work requiring more than 64
batches uses the CPU. On Metal the additional cap is the smaller reported
usable buffer length and recommended working set. One shared buffer is reused
for the batches in a task. The device budget covers that buffer. The caller
owns its separate input and output memory.

Each index holds an eight-byte little-endian record: XRGB24 in a 32-bit word
followed by an unsigned 32-bit depth. Input and output are disjoint byte
slices of the same length, with an 8 MiB maximum per slice. The operation
preserves the X byte. It applies the tint when the supplied depth is less than
or equal to the stored depth. Each affected channel is
`(tint * alpha + old * (256 - alpha)) / 256` using integer division. The depth
is replaced when the tint is applied, including at alpha zero. Invalid input
returns `invalid-task` before writing the output. For a reported adapter
failure, the CPU recomputes the entire result from the original input.

Metal dispatch is synchronous and waits for the bounded command to complete.
The driver may take arbitrarily long to respond. This example offers no
elapsed-time cancellation or speed guarantee. The low-level
`archimedes_blend` adapter callback is for trusted synchronous adapters.
It must keep its input read-only, write only its batch, and relinquish the
supplied addresses on return.

## Verification

```sh
ZNC=/path/to/archimedes bash tests/run_archimedes_device.sh
ZNC=/path/to/archimedes ZAG_DEVICE_REQUIRE_METAL=1 bash tests/run_archimedes_device.sh
```

The first gate verifies packed goldens and both simulated routes, including
partial dispatch failure, disabled and unavailable device behavior, byte and
dispatch budgets, and invalid inputs. On Apple Silicon it also compares
all color and depth bytes across Metal and CPU for three alpha values and
compares the rendered PPM files byte for byte. The second command requires
actual Metal execution on that Mac. The portable fixture can build for Linux
x86-64 or ARM64. The example's Metal adapter requires dynamic macOS ARM64
output.
