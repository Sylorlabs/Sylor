# Sylor 2027

Sylor combines low-level control with compiler-checked effects and resource
lifetimes. Archimedes compiles it to native code. Apple Silicon is the first
place to try the 2027 developer experience. The native compiler and checked-in
standard library are first-party Sylor code.

## Create a project

After installing Archimedes or unpacking the Mac developer kit, start a compact
Script project in a new directory.

```sh
archimedes init --script frost-demo
cd frost-demo
archimedes main.syls -o frost --no-zagd
./frost
```

The starter prints `Locked at 59%` and `Unlocked at 60%`. A Script can use
inferred bindings, functions, loops and local imports. Annotations let you
request a specific representation. For example, `distance: float = 0.1`
selects binary floating point. The compiler can keep supported inferred
decimal expressions and bounded local updates exact on Apple Silicon,
Linux ARM64 and Linux x86-64.

Use `archimedes init` in an empty directory for a strict `.syl` project with
an explicit entry point. A compact `.syls` entry can import strict modules
for reusable logic or explicit resource handling. Set `edition = "2027"`
in an application's `sylor.mod`. The current compiler source and
measurement scorer build as edition 2026. The compiler version banner
and the edition selected by an individual source manifest describe different
parts of the toolchain.

- [Compact SylorScript](SCRIPT_2027.md)
- [Exact decimals and floating-point output](REAL_NUMBERS.md)
- [Ownership and lifetimes](V2_MEMORY_MODEL.md)
- [Effects and capability annotations](V2_EFFECT_MODEL.md)
- [Project dependencies and vendor locks](DEPENDENCIES.md)

## Run and distribute

Pack a closed edition-2027 project into a `.sylor` file. A package can
carry local modules and explicitly embedded resources. Move that file
to a supported host and run it with its native Archimedes compiler.

```sh
archimedes pack main.syls -o frost.sylor
archimedes run frost.sylor --report
```

A first run prepares a native executable. Eligible later runs reuse a
checked image from a private cache. Use `--no-cache` for a fresh build,
`--` to pass application arguments, and `prepare` if you need to keep the
host executable. Run packages from sources you trust.

All eight example packages have run on Apple Silicon macOS, Linux ARM64
in a virtual machine and Linux x86-64 under emulation. Each host used
Archimedes to generate machine code from the same application package.
The clearance example also reproduces a [freestanding WebAssembly module](UNIVERSAL.md#freestanding-webassembly-preparation)
with two exported functions. It checks two independent controls, including
the moment one passes from 59% to 60% clearance.

The compiler also offers measured optimization routes and opt-in exact
integer transformations within their documented scope. Applications can
supply runtime evidence to the policy library to select a device or
implementation that respects their constraints.

- [Source packages and native launch](UNIVERSAL.md)
- [Archimedes optimization settings](ARCHIMEDES_SETTINGS.md)
- [Runtime selection policy](ARCHIMEDES_POLICY.md)
- [Apple Silicon build and runtime results](APPLE_SILICON_RESULTS.md)
- [Apple Silicon developer kit](MACOS_DEVELOPER_KIT.md)
- [Linux developer kits](LINUX_DEVELOPER_KIT.md)
- [Native diagnostics and bounds analysis](ANALYZER.md)
- [C and C++ comparison criteria](ARCHIMEDES_STUDY.md#public-c-and-c-comparison)

## Current support

The Apple Silicon preview exercises native signed executables, selected ABI
and device features, and the compact and strict application workflows.
Linux x86-64 remains the primary established native target. Linux AArch64
supports a separately gated set of outputs. WebAssembly support covers the
documented artifact and bounded witness paths. GPU support depends on the
target, kernel shape and verified device.

The compiler's migration to edition 2027 is open. Resource and safety
rules, foreign interoperability and concurrency each have a scoped
support contract. Check the target and gate for the specific feature
you need.

- [Current support contract](SUPPORT.md)
- [Edition 2027 migration](V2_MIGRATION.md)
- [Target support matrix](V2_TARGET_SUPPORT.md)
- [Release verification](V2_FINAL_VERIFICATION.md)
