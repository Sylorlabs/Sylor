# Browser-target WebAssembly: explicit integer narrowing

Sylor's old Wasm lowering handled float cases in `wo_cast_to` but did not
wrap a 64-bit integer to a 32-bit Wasm stack value, or normalize an explicit
cast to a signed/unsigned 8-bit value. Native x86 outputs for the scoped
controls already return the expected results. The emitted Wasm either
gave the wrong value or was rejected by a WebAssembly validator.

Examples exercised here: 255 explicitly cast to i8 becomes -1; 298 cast
to u8 becomes 42; a runtime i64 computation of 4,294,967,338 explicitly
cast to i32 becomes 42. The wide value is formed inside the Wasm module
from typed operands. A separate match of that expression returns exactly
4,294,967,338 as a host BigInt, avoiding the false-positive path where an
unsuffixed integer literal's high bits are already lost before the cast.

The candidate wraps i64 to i32, then sign-normalizes i8 or masks u8. The
32-bit cases keep the low word and its type-specific interpretation.
The set is explicit; no pointer, enum, bool, float, i16/u16, or implicit
promotion change. The sign normalization uses only Wasm MVP shift
instructions. i16/u16 and unsigned widening were not promoted; broader
native/Wasm behavior, unsuffixed wide literals, and i64 comparisons need
separate checks.

The ordinary pinned CLI in strict mode emitted the same Wasm bytes as
the focused baseline. Both corrected fixtures now validate and return
42 in V8. Three unchanged controls (plain integer, float-to-i32, and
true 64-bit return) preserve exact Wasm bytes. Pinned strict native smoke
matches all five. [Recorded gate and toolchain](evidence.txt).

[Minimal patch](integer-narrowing.patch) against pinned main was compiled
in a separate emitter build **without** the research selector; every
module matches the verified candidate bytes. It is included for review on
the authorized research branch. It has not been applied to main or used
to deploy a website. This is browser-target compatibility via the Node
V8 engine, not a native Sylor Wasm runtime, a browser UI test, or a full
rebuild of Archimedes.

## Reproduce

Set `BASE` to the Git root of pristine main at
`b287e04fe118595f577f877fae29f70bb87a8133` (its `zag-poc` is the
compiler source root), and `T` to this package. Use absolute scratch and
source paths.

```sh
mkdir -p "$W/conditional" "$W/exact"
for r in conditional exact; do
  cp -a "$BASE/zag-poc"/{selfhost,std,sylor.mod} "$W/$r/"
done
python3 "$T/prepare.py" "$W/conditional"
cp "$T/driver.syl" "$W/conditional/selfhost/native/wasm_narrow_driver.syl"
(cd "$W/conditional" && "$BASE/zag-poc/znc" \
  selfhost/native/wasm_narrow_driver.syl --no-analyze --no-zagd \
  --no-foreground-cache -o "$W/conditional-driver")
bash "$T/verify.sh" "$BASE/zag-poc" "$W/conditional-driver" "$W/verified"

(cd "$W/exact" && patch -p2 < "$T/integer-narrowing.patch")
cp "$T/exact_driver.syl" "$W/exact/selfhost/native/wasm_narrow_driver.syl"
(cd "$W/exact" && "$BASE/zag-poc/znc" \
  selfhost/native/wasm_narrow_driver.syl --no-analyze --no-zagd \
  --no-foreground-cache -o "$W/exact-driver")
for f in "$T"/fixtures/*.syl; do
  name=$(basename "$f" .syl)
  "$W/exact-driver" "$f" "$W/verified/$name.exact.wasm"
  cmp "$W/verified/$name.fix.wasm" "$W/verified/$name.exact.wasm"
done
```

No WebAssembly import is allowed to run in this verifier, so a browser
shim cannot hide an incorrect result. The input cases are new independent
regressions, not recovered website files.
