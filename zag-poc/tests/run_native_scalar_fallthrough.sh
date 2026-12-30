#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd -P)
compiler=${ZNC:-"$root/archimedes"}
case "$compiler" in /*) ;; *) compiler="$PWD/$compiler" ;; esac
case "$(uname -s):$(uname -m)" in
    Darwin:arm64) host=macos-arm64 ;;
    Linux:aarch64|Linux:arm64) host=linux-arm64 ;;
    Linux:x86_64|Linux:amd64) host=linux-x86_64 ;;
    *) exit 77 ;;
esac

work=$(mktemp -d "${TMPDIR:-/tmp}/sylor-native-return.XXXXXX")
work=$(cd "$work" && pwd -P)
cleanup() {
    if [[ $? != 0 ]]; then
        printf 'Scalar fallthrough logs retained in %s\n' "$work" >&2
    else
        rm -rf "$work"
    fi
}
trap cleanup EXIT
ulimit -c 0
ulimit -t 60
mkdir "$work/empty-path" "$work/home"
cd "$work"
printf 'name = "native-return"\nedition = "2027"\n' >sylor.mod

offline() {
    /usr/bin/env -i PATH="$work/empty-path" HOME="$work/home" TMPDIR="$work" "$@"
}
build() {
    offline "$compiler" "$@" --no-analyze --no-zagd --no-foreground-cache >build.log 2>&1 ||
        { cat build.log >&2; return 1; }
}

cat >scalar.syl <<'SRC'
fn note() void { print_str("defer\n"); }

fn maybe_i64(value: i64, explicit: bool) i64 {
    defer note();
    if (explicit) { return value; }
}

fn missing_bool(value: bool) bool { let unused: bool = value; }
fn missing_f32(value: f32) f32 { let unused: f32 = value; }
fn missing_f64(value: f64) f64 { let unused: f64 = value; }
fn choose(value: bool) i32 {
    if (value) { return 17; } else { return 29; }
}
fn indefinite() i32 {
    while (true) { continue; }
}

fn main() i32 {
    if (maybe_i64(12345, false) != 0 || maybe_i64(12345, true) != 12345) { return 1; }
    if (missing_bool(true)) { return 2; }
    let a: f32 = missing_f32(7.0);
    let b: f64 = missing_f64(9.0);
    let one: f64 = 1.0;
    if (a != 0.0 || b != 0.0 || one / (a as f64) < 0.0 || one / b < 0.0) { return 3; }
    if (choose(true) != 17 || choose(false) != 29) { return 4; }
    print_str("scalar results\n");
    return 0;
}
SRC

cat >main-value.syl <<'SRC'
fn residue() i32 { return 41; }
fn main() i32 { residue(); }
SRC
cat >main-void.syl <<'SRC'
fn residue() i32 { return 41; }
fn main() void { residue(); }
SRC
cat >main-explicit.syl <<'SRC'
fn main() i32 { return 42; }
SRC
cat >compact.syls <<'SRC'
print("Script result")
SRC
cat >fallible.syl <<'SRC'
error { Failed }
fn outcome(fail: bool) !i32 {
    if (fail) { return error.Failed; }
    return 29;
}
fn main() i32 {
    let success: i32 = outcome(false) catch 0;
    let failure: i32 = outcome(true) catch 13;
    if (success != 29 || failure != 13) { return 1; }
    return 0;
}
SRC

for target in macos-arm64 linux-arm64 linux-x86_64; do
    for safety in default checked; do
        flags=(--target "$target")
        if [[ $safety == checked ]]; then flags+=(--safety=checked); fi
        if [[ $target == linux-x86_64 ]]; then flags+=(--static-pie); fi
        for app in scalar.syl main-value.syl main-void.syl main-explicit.syl compact.syls fallible.syl; do
            binary="$work/${app%.*}-$target-$safety"
            build "$app" "${flags[@]}" -o "$binary"
            if [[ $target != "$host" ]]; then continue; fi
            status=0
            offline "$binary" >actual || status=$?
            case "$app" in
                scalar.syl) [[ $status == 0 ]]; printf 'defer\ndefer\nscalar results\n' | cmp - actual ;;
                compact.syls) [[ $status == 0 ]]; printf 'Script result\n' | cmp - actual ;;
                main-explicit.syl) [[ $status == 42 ]] ;;
                *) [[ $status == 0 ]] ;;
            esac
        done
    done
done

if [[ $host == macos-arm64 ]]; then
    cat >library.syl <<'SRC'
pub fn result32(value: f32) f32 @cabi_export { let unused: f32 = value; }
pub fn result64(value: f64) f64 @cabi_export { let unused: f64 = value; }
SRC
    cat >consumer.syl <<'SRC'
extern fn result32(value: f32) f32 @cabi;
extern fn result64(value: f64) f64 @cabi;
fn main() i32 {
    unsafe {
        let a: f32 = result32(7.0);
        let b: f64 = result64(9.0);
        let one: f64 = 1.0;
        if (a != 0.0 || b != 0.0 || one / (a as f64) < 0.0 || one / b < 0.0) { return 1; }
    }
    return 0;
}
SRC
    build library.syl --target macos-arm64 --emit-dylib --install-name "$work/libresult.dylib" -o libresult.dylib
    build consumer.syl --target macos-arm64 --dynamic --needed "$work/libresult.dylib" -o consumer
    offline "$work/consumer"
fi
printf 'Native scalar fallthrough and explicit return controls passed on %s\n' "$host"
