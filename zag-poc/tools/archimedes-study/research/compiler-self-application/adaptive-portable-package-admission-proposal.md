# Adaptive package admission: portable names, supported host registry and authenticated snapshot

**Inert research proposal**, pinned to origin `codex/sylor-2027` commit `b51a5b0937464cfef69968a4e975d4d88dd38df5`. This document records proposed source changes; it is not an active patch or import, does not change defaults and does not claim that signed packages, Windows launch, macOS Intel launch, ternary execution or universal OS-native executables work. No new build, native execution, timing or benchmark was performed for this proposal.

## Review and evidence boundary

- An earlier separate real Linux x86_64 checker-core experiment established 38 expected results with an actual native oracle, two byte-identical 3,301-byte packages, no-cache execution, cold-cache miss and warm-cache hit, while the original package stayed immutable. This is one actual host, not proof of portability to a second host or a complete proof-checker implementation.
- The stricter lexical portable filename predicate below has 40 authored expectation cases, all matched by the hosted model. Independent review ran another 729 hosted combinatorial cases, with zero mismatches. Neither run is a Sylor-native fixture.
- Independent source review accepted the opt-in lexical helper as a narrow ordinary-filename subset and the corrected V2 known-host guard for a bounded actual strict host-independent fixture. It is not proof of filesystem alias handling, Windows path support, MAX_PATH behavior, a real unknown-host invocation or broad syscall safety. Diagnostic reporting can produce output, and two low-level helpers allocate their existing empty result before refusal; this is a no-package-path-I/O design in reviewed entry paths, not a literal no-I/O or no-allocation guarantee. Other unreviewed helper callers are not claimed protected.
- Existing package format and known-host default policy remain unchanged by the lexical proposal. The source recipe below is deliberately inert and must be applied only to an isolated, provenance-verified checkout for future strict fixture execution. Do not bypass strict diagnostics if the actual compiler refuses.

## Current actual source and scope

Pinned code:
- `zag-poc/selfhost/native/universal_format.syl` blob 93df26a8ca76afdd10846e9819e45be6050afb9e: .sylor SOURCE-1/2 canonical source, graph/resource fields, 4 MiB package cap. SHA-256 footer is recomputed from preceding bytes at encode/decode (lines 178-180 and 256-260); checksum integrity only, not publisher signature. Existing decoder rejects trailing bytes.
- `zag-poc/selfhost/native/universal.syl` blob 28709a4de2fb08ddaa4ebbb5d4a6a3a465b3466c: pack/prepare/run host-specific file ABI and explicit prepare targets macos-arm64, linux-x86_64, linux-arm64, restricted Wasm, not Windows or x86 macOS. `universal_default_target` lines 123-128 falls through to Linux x86_64 for any other host ID. `universal_read` native stat/FD before decode, `universal_prepare` lines 568-649 native output target format separate from host.
- `zag-poc/selfhost/native/universal_launch.syl` blob 716595ca492a8a4408b1c63f3ab87ba1b19e53b1: host image validation ELF/Mach-O (81-113), warm/cold trusted compiler and package policy, self executable via Linux procfs or Mac native path (428-468). No PE launch support. Existing cache local trusted source exact/compiler file identity, not publisher signing.
- `zag-poc/selfhost/native/native_platform.syl` blob dddd1a7fe6db1118316e7ee67eafe8ac8e8c7223: current IDs Linux x86=1, Darwin arm64=2, Linux arm64=3, _zag_native_platform() returns low two bits. Reserved 0 not supported. Future platform numbering cannot simply assign 4,5,6 then use this mask; IDs alias existing values. Do not reinterpret feature bits as platform ID.
- `zag-poc/selfhost/native/launch_process.syl` blob 2c9a7237aea6f9cff656d78e5b5b1d076d66c37a and `foreground_cache.syl` actual host-specific stat field branches. Explicit future host-specific ABI required.

The prior checker-core fixture in `tools/archimedes-study/research/compiler-self-application/adaptive-checker-core` is genuine original checker parser + wrapping routines, not complete source-aware verifier. Existing actual Linux x86_64 direct native oracle and pack twice/identical .sylor bytes/no-cache/cold miss/warm hit each succeeded 38 cases, as recorded separately; no second-host proof or timing. README at current origin still labels its first source-only snapshot, not replacement for actual separate receipt. It is not yet portable Wasm (slice/record/i64 restrictions). Keep exact prior fixture bytes immutable; no fresh native run for this proposal.

## Concrete portability admission gap (actual source)

Current `universal_path_component` rejects empty/leading-dot, exact sylor.mod and sylor.lock. `universal_path` permits lower ASCII letters/digits/_/dash/dot/slash bounded 240; thus some otherwise canonical source/resource path components are not acceptable portable Windows ordinary filenames, particularly special device basenames (with extension) and trailing dots. Current package host does not support Windows, so this is a *forward compatibility gap*, not an observed Windows exploit. A byte-identical package prepared on Linux should be explicitly classified portable before claiming a compatible future Windows host; do not normalize/rename inputs after signing. Source resource paths and nested directory components are covered, not only entry suffix. Path vocabulary excludes non-ASCII superscript digits/space/colon/backslash already; host-specific length/volume/reparse points/permissions remain separate.

Primary source: Microsoft naming rules [Naming Files, Paths, and Namespaces](https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file) documents reserved names (including extensions) and trailing period/space, plus file-system limits and aliases.

### Minimal proposed research-only source addition, exact insertion point

Place after `universal_path` and immediately before `fn universal_source_path(path: []u8) i32` in pinned blob 93df26a8ca76afdd10846e9819e45be6050afb9e. **Do not change the existing decode/pack/run admission or footer.** These pure helpers are deliberately not called by existing workflows until opt-in signed profile is proven. Retain existing package bytes and legacy Linux/Mac behavior.

```sylor
// Proposed stricter portable ordinary-file naming profile; no current CLI
// admission change. The existing canonical source/resource grammar remains authoritative.
fn universal_portable_component(component: []u8) bool {
    if (!universal_path_component(component)) { return false; }
    if (component[component.len - 1] == '.') { return false; }
    let dot: i32 = 0;
    while (dot < component.len && component[dot] != '.') { dot = dot + 1; }
    let stem: []u8 = component[0..dot];
    if (@strEq(stem, "con") || @strEq(stem, "prn") ||
        @strEq(stem, "aux") || @strEq(stem, "nul")) { return false; }
    if (stem.len == 4 &&
        (@strEq(stem[0..3], "com") || @strEq(stem[0..3], "lpt")) &&
        stem[3] >= '1' && stem[3] <= '9') { return false; }
    return true;
}

fn universal_portable_path(path: []u8) bool {
    if (!universal_path(path)) { return false; }
    let start: i32 = 0;
    let i: i32 = 0;
    while (i < path.len) {
        if (path[i] == '/') {
            if (!universal_portable_component(path[start..i])) { return false; }
            start = i + 1;
        }
        i = i + 1;
    }
    return universal_portable_component(path[start..path.len]);
}

// Call only on a successfully decoded/validated package from the future opted-in
// signed portable profile; do not treat this predicate as graph/signature validation.
fn universal_portable_paths(package: UniversalPackage) bool {
    if (package.error.len > 0 || !universal_portable_path(package.entry)) { return false; }
    let i: i32 = 0;
    while (i < package.files.len) {
        if (!universal_portable_path(package.files.data[i].path)) { return false; }
        i = i + 1;
    }
    i = 0;
    while (i < package.resources.len) {
        if (!universal_portable_path(package.resources.data[i].path)) { return false; }
        i = i + 1;
    }
    return true;
}
```

The hosted JS transcription of old path predicate and proposed pure helper checked 40 explicit cases, all expected results agreed: old accepted 29; stricter accepts 12, 17 new refusals; 11 already invalid. This is source-expectation/model only, not Sylor compiler, OS disk, or signed package validation.

Test corpus (old admissible,new profile):
- "main.syl": true,true
- "lib/checker.syl": true,true
- "resources/calibration.bin": true,true
- "a.b/c.d": true,true
- "console.syl": true,true
- "auxiliary.syl": true,true
- "lpt0.syl": true,true
- "com0.syl": true,true
- "com10.syl": true,true
- "lpt10.syl": true,true
- "comx.syl": true,true
- "a-b_c.syl": true,true
- "con.syl": true,false
- "prn.syl": true,false
- "aux.syl": true,false
- "nul.syl": true,false
- "com1.syl": true,false
- "com9.syl": true,false
- "lpt1.syl": true,false
- "lpt9.syl": true,false
- "one/con/two.syl": true,false
- "lib/prn.dat": true,false
- "aux.foo.bar": true,false
- "x/nul.tar.gz": true,false
- "lib./main.syl": true,false
- "folder/a.": true,false
- "folder/a../data.bin": true,false
- "con": true,false
- "com1": true,false
- "a//b.syl": false,false
- "/main.syl": false,false
- "a/../b.syl": false,false
- "a/.hidden": false,false
- "a/sylor.mod": false,false
- "a/sylor.lock": false,false
- "nul space.syl": false,false
- "A.syl": false,false
- "a\\b.syl": false,false
- "": false,false
- "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa": false,false
Test both entry/non-entry source/resource and nested components using pure in-memory strings and canonical package fixture; do not materialize special device names on real Windows. Use actual strict compiler when authorized. Compare package output and checksum byte-for-byte for existing checker-core; separate opt-in profile gate must not change current pack/run. Negative aliases with trailing period refuse rather than rename; odd invalid basename variants don't become valid through normalization. Future supported Windows stage root/path constraints, binary app ABI and real Windows execution need separate tests.


## Actual source finding corrected

`universal_prepare(cli)` has explicit target path bypassing default mapping, then `universal_read(cli.input,...)` at line587. `universal_pack(cli)` calls cwd/path and filesystem operations from line394. `universal_launch_run` reads input line430 before host platform line447. `universal_launch_from` opens actual compiler line411 before image parser. Actual `znc.syl` calls `universal_launch_native` from direct self-host logic line1174 and `universal_write_new` from distinct staging helper line4657, plus public CLI command wrappers lines7392-7394. Current capability word platform low2 bits only 1/2/3 known, 0 reserved; no future IDs fit and aliases must not be silently assigned. Guard actual entry bodies and direct I/O boundaries, not only CLI target defaults. Header validation pure and rejects unsupported platform even if otherwise matching ELF. Direct launch target must equal current canonical host target; cross-prepare target remains valid on supported host. No real unknown-platform I/O attempt or OS-native wrapper added.

## Exact replacement recipe

All anchors were checked unique on actual pinned source before generating this note; apply only the exact old → new replacement sequence, no active source changes:
- platform = `zag-poc/selfhost/native/native_platform.syl` blob dddd1a7fe6db1118316e7ee67eafe8ac8e8c7223
- universal = `zag-poc/selfhost/native/universal.syl` blob 28709a4de2fb08ddaa4ebbb5d4a6a3a465b3466c
- launch = `zag-poc/selfhost/native/universal_launch.syl` blob 716595ca492a8a4408b1c63f3ab87ba1b19e53b1

The proposed host support helper lives in actual minimal native_platform module; pure direct full parameter test can exercise reserved 0 without executing an unknown syscall path. The package CLI supported hosts remain unchanged. The opt-in lexical helper above in `universal_format.syl` stays separate and unwired until authenticated profile; current unsigned package behavior unchanged for existing hosts.

### 1. platform

Old:
```sylor
fn native_platform_linux_arm64() i32 { return 3; }
```
New:
```sylor
fn native_platform_linux_arm64() i32 { return 3; }

// Current package host ABI registry. The capability word still has only two
// platform bits; zero is reserved. Future platforms need a versioned ID ABI.
fn native_platform_package_supported(platform: i32) bool {
    return platform == native_platform_linux_x86_64() ||
        platform == native_platform_macos_arm64() ||
        platform == native_platform_linux_arm64();
}

fn native_platform_package_target(platform: i32) []u8 {
    if (platform == native_platform_linux_x86_64()) { return "linux-x86_64"; }
    if (platform == native_platform_macos_arm64()) { return "macos-arm64"; }
    if (platform == native_platform_linux_arm64()) { return "linux-arm64"; }
    return "";
}
```

### 2. universal

Old:
```sylor
fn universal_default_target() []u8 {
    let platform: i32 = _zag_native_platform();
    if (platform == native_platform_macos_arm64()) { return "macos-arm64"; }
    if (platform == native_platform_linux_arm64()) { return "linux-arm64"; }
    return "linux-x86_64";
}
```
New:
```sylor
fn universal_default_target() []u8 {
    return native_platform_package_target(_zag_native_platform());
}
```

### 3. universal

Old:
```sylor
fn universal_pack(cli: UniversalCli) i32 {
```
New:
```sylor
fn universal_pack(cli: UniversalCli) i32 {
    if (!native_platform_package_supported(_zag_native_platform())) {
        universal_report("portable package host ABI is unsupported", "");
        return 1;
    }
```

### 4. universal

Old:
```sylor
fn universal_prepare(cli: UniversalCli) i32 {
```
New:
```sylor
fn universal_prepare(cli: UniversalCli) i32 {
    if (!native_platform_package_supported(_zag_native_platform())) {
        universal_report("portable package host ABI is unsupported", "");
        return 1;
    }
```

### 5. universal

Old:
```sylor
fn universal_pack_command() i32 {
```
New:
```sylor
fn universal_pack_command() i32 {
    if (!native_platform_package_supported(_zag_native_platform())) {
        universal_report("portable package host ABI is unsupported", "");
        return 1;
    }
```

### 6. universal

Old:
```sylor
fn universal_prepare_command() i32 {
```
New:
```sylor
fn universal_prepare_command() i32 {
    if (!native_platform_package_supported(_zag_native_platform())) {
        universal_report("portable package host ABI is unsupported", "");
        return 1;
    }
```

### 7. universal

Old:
```sylor
fn universal_read(path: []u8, bound: i32) ForegroundBoundedRead {
    let result: ForegroundBoundedRead = ForegroundBoundedRead{.bytes=make[u8](1), .ok=0};
```
New:
```sylor
fn universal_read(path: []u8, bound: i32) ForegroundBoundedRead {
    let result: ForegroundBoundedRead = ForegroundBoundedRead{.bytes=make[u8](1), .ok=0};
    if (!native_platform_package_supported(_zag_native_platform())) { return result; }
```

### 8. universal

Old:
```sylor
fn universal_write_new(path: []u8, bytes: []u8, mode: i64) i32 {
```
New:
```sylor
fn universal_write_new(path: []u8, bytes: []u8, mode: i64) i32 {
    if (!native_platform_package_supported(_zag_native_platform())) { return 0; }
```

### 9. universal

Old:
```sylor
fn universal_mkdir(path: []u8) i32 {
```
New:
```sylor
fn universal_mkdir(path: []u8) i32 {
    if (!native_platform_package_supported(_zag_native_platform())) { return 0; }
```

### 10. universal

Old:
```sylor
fn universal_stage_begin() UniversalStage {
```
New:
```sylor
fn universal_stage_begin() UniversalStage {
    if (!native_platform_package_supported(_zag_native_platform())) {
        return UniversalStage{.root="", .dirs=make[[]u8](8), .files=make[[]u8](8)};
    }
```

### 11. launch

Old:
```sylor
fn universal_launch_open(path: []u8, flags: i64) i64 {
```
New:
```sylor
fn universal_launch_open(path: []u8, flags: i64) i64 {
    if (!native_platform_package_supported(_zag_native_platform())) { return 0 - 1; }
```

### 12. launch

Old:
```sylor
fn universal_launch_native(header: []u8, size: i64, platform: i32) bool {
```
New:
```sylor
fn universal_launch_native(header: []u8, size: i64, platform: i32) bool {
    if (!native_platform_package_supported(platform)) { return false; }
```

### 13. launch

Old:
```sylor
fn universal_launch_compiler(path: []u8, platform: i32) ArrayList[u8] {
    let identity: ArrayList[u8] = make[u8](56);
```
New:
```sylor
fn universal_launch_compiler(path: []u8, platform: i32) ArrayList[u8] {
    let identity: ArrayList[u8] = make[u8](56);
    if (!native_platform_package_supported(platform) || platform != _zag_native_platform()) { return identity; }
```

### 14. launch

Old:
```sylor
fn universal_launch_dir(path: []u8, uid: i64, platform: i32, policy: i32) bool {
```
New:
```sylor
fn universal_launch_dir(path: []u8, uid: i64, platform: i32, policy: i32) bool {
    if (!native_platform_package_supported(platform) || platform != _zag_native_platform()) { return false; }
```

### 15. launch

Old:
```sylor
fn universal_launch_cache_directory(uid: i64, platform: i32) []u8 {
```
New:
```sylor
fn universal_launch_cache_directory(uid: i64, platform: i32) []u8 {
    if (!native_platform_package_supported(platform) || platform != _zag_native_platform()) { return ""; }
```

### 16. launch

Old:
```sylor
fn universal_launch_record_read(path: []u8, uid: i64, platform: i32) ForegroundBoundedRead {
    let result: ForegroundBoundedRead = ForegroundBoundedRead{.bytes=make[u8](1), .ok=0};
```
New:
```sylor
fn universal_launch_record_read(path: []u8, uid: i64, platform: i32) ForegroundBoundedRead {
    let result: ForegroundBoundedRead = ForegroundBoundedRead{.bytes=make[u8](1), .ok=0};
    if (!native_platform_package_supported(platform) || platform != _zag_native_platform()) { return result; }
```

### 17. launch

Old:
```sylor
fn universal_launch_staged(stage: *UniversalStage, source: []u8, args: ArrayList[[]u8],
        executable: []u8, identity: []u8, uid: i64, target: []u8,
        policy: UniversalPolicy, cache: bool, report: bool) i32 {
    let platform: i32 = _zag_native_platform();
```
New:
```sylor
fn universal_launch_staged(stage: *UniversalStage, source: []u8, args: ArrayList[[]u8],
        executable: []u8, identity: []u8, uid: i64, target: []u8,
        policy: UniversalPolicy, cache: bool, report: bool) i32 {
    let platform: i32 = _zag_native_platform();
    if (!native_platform_package_supported(platform) ||
        !@strEq(target, native_platform_package_target(platform))) {
        universal_report("portable package host ABI is unsupported or target is mismatched", "");
        return 1;
    }
```

### 18. launch

Old:
```sylor
fn universal_launch_from(executable: []u8, source: []u8, args: ArrayList[[]u8],
        target: []u8, policy: UniversalPolicy, platform: i32, cache: bool, report: bool) i32 {
```
New:
```sylor
fn universal_launch_from(executable: []u8, source: []u8, args: ArrayList[[]u8],
        target: []u8, policy: UniversalPolicy, platform: i32, cache: bool, report: bool) i32 {
    if (!native_platform_package_supported(platform) || platform != _zag_native_platform() ||
        !@strEq(target, native_platform_package_target(platform))) {
        universal_report("portable package host ABI is unsupported or mismatched", "");
        return 1;
    }
```

### 19. launch

Old:
```sylor
fn universal_launch_run(path: []u8, args: ArrayList[[]u8], target: []u8,
        policy: UniversalPolicy, cache: bool, report: bool) i32 {
    let read: ForegroundBoundedRead = universal_read(path, universal_max_package());
```
New:
```sylor
fn universal_launch_run(path: []u8, args: ArrayList[[]u8], target: []u8,
        policy: UniversalPolicy, cache: bool, report: bool) i32 {
    let platform: i32 = _zag_native_platform();
    if (!native_platform_package_supported(platform) ||
        !@strEq(target, native_platform_package_target(platform))) {
        universal_report("portable package host ABI is unsupported or target is mismatched", "");
        return 1;
    }
    let read: ForegroundBoundedRead = universal_read(path, universal_max_package());
```

### 20. launch

Old:
```sylor
    let platform: i32 = _zag_native_platform();
    let executable: []u8 = "/proc/self/exe";
```
New:
```sylor
    let executable: []u8 = "/proc/self/exe";
```

### 21. launch

Old:
```sylor
fn universal_launch_command() i32 {
```
New:
```sylor
fn universal_launch_command() i32 {
    if (!native_platform_package_supported(_zag_native_platform())) {
        universal_report("portable package host ABI is unsupported", "");
        return 1;
    }
```

Notes: `universal_launch_from` returns positive refusal for unsupported/mismatched host, never the negative result that requests another path retry. `universal_launch_native` support guard is based on explicit supplied symbolic platform because it is a pure header predicate; file I/O helpers with supplied platform additionally require equality to actual supported host. This does not rewrite the existing platform capability bitfield, known-host raw syscall mapping, cross-prepare backend, cache policy, target flags or existing package footer. Stage cleanup remains existing owner cleanup, not a new unknown host path. Guard reporting is not a synthetic unknown host execution test.

## Actual future focused strict fixture: no I/O for injected host0

Use exact current source pin and a provenance-verified existing compiler, isolated disposable source tree, no active branch. Compile **actual imported** implementation, not a copied arithmetic model. Put the fixture at same module directory as actual `universal_format.syl` and `native_platform.syl`, with exact supported edition-2027 manifest; `@import("universal_format.syl")` and `@import("native_platform.syl")` as actual native modules. The format closure includes actual parser/source closure hash implementation; strict analyzer admission must pass. If current compiler refuses dependency closure, preserve diagnostics, no no-analyze or alternate routes. A future bounded build requires separate admission; not run for this proposal.

A. Pure table acceptance: include the unchanged 40 explicit case table above, plus 240/241-character boundary, empty component, leading dot, reserved sylor.mod/lock at every depth, all COM/LPT terminal digits 1..9 with extensions/nested dirs, ordinary near-prefix names, trailing period nested/resource, lowercase grammar and exact source/resource/entry. Use actual `universal_path` and new `universal_portable_path` (not JS oracle), compare independent expected booleans, unique nonzero mismatch exit. Do not materialize any reserved or unusual names. Construct in-memory canonical packages with admissible entry and less-portable file/resource at nested path; `universal_portable_paths` denies while legacy decoder admits valid canonical legacy package. Invalid syntax/path conflicts still refused by actual decoder, not helper only. Keep immutable package owner live through borrowed decoded fields; drop decoded views/lists before freeing encoded buffer. No new defaults.

B. Exact legacy identity, separate known host control: construct the same sorted SOURCE-1 plain package and SOURCE-2 resource fixture through real `universal_package_empty`, `universal_encode`, `universal_decode` in pinned baseline and isolated candidate; compare complete emitted package bytes (including footer, length and magic) against each other, same source, same bounded limits. Verify decode field equality/re-encode identity and trailing bytes/checksum/duplicate/prefix/invalid path negative fixtures. Capture byte receipts only to explicit owned temporary output, no user data. Repeat previous genuine checker-core actual source pack/repack digest, direct/cold/warm if separately authorized, unchanged canonical bytes. No support claim beyond real executed host. The lexical helper does not alter decode/encode; known host guards should not alter known target behavior or package bytes.

C. Host injection pure witness: call actual `native_platform_package_supported` and `native_platform_package_target` with 0, negative, 4, 5, 255 and known1/2/3. Unknown all must false + empty, known targets exact. This takes explicit argument only, not _zag_native_platform; no syscall spoof, no package staging, no filesystem paths/output, no process launch. Source anchor review proves actual guards precede I/O in each entry and direct low-level helper; pure witness isn't a real unknown host invocation. Strict actual compiler should confirm helper and source branch; if no legitimate injectable-I/O seam, do not claim native no-I/O runtime proof.

D. Pure header matcher, separate actual imported `universal_launch.syl` fixture only if closure strictly admits: take immutable bounded header bytes from previously verified own native image receipt (actual known x86 fixed ELF or allowed current ARM/Mac image). Validate its own supported platform true, known incompatible platform false, unknown0 false using actual `universal_launch_native`, no opening/executing/altering any binary in function. Include truncated/malformed controls and valid target mismatch; input bytes only. If exact closure can't strictly compile, stop and report source-only guard, not reimplement header matcher as test proof. Use actual supported compiler and strict driver with source provenance check. Never pass an unknown platform to host functions touching raw file/process ABI.


## Signed immutable payload and legitimate entry

Use exact canonical .sylor bytes, including existing integrity footer, as signed subject. First experiment detached attestation in same distribution bundle (explicitly two logical objects, not yet one native launchable file): a vetted external signature library or standard signing verifier, trusted publisher public key configured out of band by user/OS, deterministic domain-separated receipt binds package exact SHA-256 and byte length, portable admission version, edition-2027 semantics/ABI and allowed proof-policy identity. Signature algorithm externally selected fixed allowlist (e.g. Ed25519 via reviewed library, no handwritten cryptography). The signature is not self-authorizing from a key embedded in package. Verify bounded immutable input before graph/staging/cache; use existing decoder, verify all source/resource paths and full graph, then exact target feature/OS policy and compiler proof/cache receipt. Never rewrite signed original or silently normalize paths, even on cache miss. Prior exact adaptive feature contract remains separate; no specialized image accepted on weaker feature profile, baseline fallback only before execution, no side-effect replay.

Signature and publisher trust do not prove code safe, correct, efficient, or sandboxed. Current trusted package executes with caller permissions. Unknown key, signature absent in opted-in signed mode, altered bytes even if canonical checksum recomputed, altered metadata, mismatched package length/digest, wrong policy/edition, wrong feature or ABI, invalid/unsupported host and failed graph all refuse before native child. Existing old unsigned trusted CLI remains explicitly separate; no downgrade from opted-in signed mode. Actual same fixture 38 direct/cold/warm and original SHA before/after each host, compare native stdout/exit and verified target; artifact shipping immutable. Later single delivered container can embed the signed receipt plus exact existing .sylor inner bytes with a versioned outer wrapper, after actual signature/decoder review; do not pretend appended bytes pass today's decoder. No proof signature currently exists in active source; no new format now.

OS entry points: same payload may be launched by per-target signed installed Archimedes host or file-association, one payload delivered; optional legitimate app bundles/OS-native launch wrappers contain same signed payload. Linux ELF machine ABI, Windows PE machine headers and ARM64 variants, Mac Mach-O universal architecture slices under OS loader. Apple Silicon and Intel can share macOS fat Mach-O with independent per-arch signing; not Linux or Windows execution. Windows ARM64X/ARM64EC are Windows-specific ABI capabilities, not universal across OS. Native wrappers are separately signed; they never mutate their own signed executable or use loader bypass. If user insists one file and no runtime installed, one distributable container with target-specific OS-native bootstrap is realistic only when OS understands its file association/packaging; plain .bin does not confer executable semantics. Ternary remains abstract portable semantics/IR + hypothetical target verifier/interpreter/ABI on actual future hardware, not current execution or performance claim.

Primary references: [Windows PE format](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format), [Apple universal binary](https://developer.apple.com/documentation/apple-silicon/building-a-universal-macos-binary), [Apple code-signature hashes](https://developer.apple.com/documentation/Technotes/tn3126-inside-code-signing-hashes). Actual current source confirms support matrix above; no unsupported Windows/Mac Intel route enabled.


## Signature and snapshot correction (design, not implementation)

Prior current package format exact SHA-256 checksum footer is not signature; no trusted signing library integration in this candidate. A future opted-in verifier must read bounded canonical bytes once into an owned immutable snapshot, verify externally trusted publisher signature + domain/version/length/full digest/semantics/profile/policy and exact snapshot, then pass **that exact memory buffer** through decoder/graph/path profile and cache/preparation. Existing `universal_launch_run` reads once then stages bytes; do not wrap it by separately verifying a pathname then reopen. Existing `universal_prepare(cli)` reopens by path, so signature integration must factor a reviewed bytes-owned entry or child reverify exact immutable authenticated bytes. If process child consumes a private staged copy, verify same signed inner bytes in child or prove immutable byte identity across actual handoff, no original-path reopen gap. Warm-cache hit only after signature/trust and semantic/ABI/proof-policy checks. No packet can supply its own trust key, no unsigned fallback after opted-in signature gate, no silent normalize/rename. If verified bytes or ownership cannot be carried safely, refuse rather than use existing pathname preparation. Synthetic signature tests with vetted cryptographic implementation and explicit test key trust later; no homemade signing or user secrets. Native entry points remain OS-legitimate platform wrappers with separate signature and same exact signed payload, not one universal native executable or loader bypass. Future Windows and ternary unsupported until actual backend/ABI/host evidence.



## Next evidence gates (not run)

1. Apply only the exact uniquely matched research insertions/replacements to a disposable checkout, confirm source blobs and ordinary strict analyzer with the actual supported compiler. Run the imported lexical/host controls, actual legacy canonical encode/decode identity, and the separate header predicate fixture only if its actual import closure strictly admits. Synthetic path strings are not materialized as filesystem special names. Known-host baseline and candidate package bytes must match.
2. Repeat earlier real checker-core package on a second allowed actual ARM64 host, original SHA before and after, verified compiler lineage, actual stdout/exit and compatible target evidence. No second-host claim until this succeeds.
3. Add an independently reviewed authenticated-profile verifier using a vetted implementation and explicit offline synthetic trust configuration, exact immutable bytes, wrong-key/tamper/policy/downgrade refusal controls; then integrate into package ownership and cache handoff without pathname re-open. No claiming existing trust from unkeyed checksum. No real user secrets.
4. Add OS-native wrappers only as legitimate loaders or file-association applications, with actual runtime/architecture compatibility proven independently and no native executable self-rewrite. Future host registry/ABI/Windows/ternary are separate work. Keep performance→efficiency default ordered and performance floor locked; this admission proposal does not optimize or benchmark anything.
