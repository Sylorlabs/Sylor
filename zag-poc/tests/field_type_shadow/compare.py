#!/usr/bin/env python3
"""Check emitted ELF parity and independent exits after compile-time shadowing."""
import argparse
import hashlib
import subprocess
from pathlib import Path

def compile(driver, src, out):
    proc = subprocess.run([str(driver), str(src), str(out)], capture_output=True,
                          timeout=150, check=True)
    assert b"verified-ast-bridge\n" in proc.stdout, (src, proc.stdout)
    return proc.stdout, proc.stderr

def run(exe, argv=()):
    proc = subprocess.run([str(exe), *map(str, argv)], capture_output=True, timeout=20)
    return proc.returncode, proc.stdout, proc.stderr

def main():
    p = argparse.ArgumentParser()
    for name in ("source", "base", "shadow", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--fixtures", type=Path, default=Path(__file__).parent / "fixtures")
    p.add_argument("--with-arm-source-driver", action="store_true")
    a = p.parse_args()
    source, base, shadow, out, fixtures = [getattr(a, key).resolve()
        for key in ("source", "base", "shadow", "out", "fixtures")]
    assert subprocess.check_output(["git", "-C", source, "rev-parse", "HEAD"], text=True).strip() == (
        "b287e04fe118595f577f877fae29f70bb87a8133")
    out.mkdir(parents=True, exist_ok=False)
    cases = [(x, 42) for x in sorted(fixtures.glob("*.syl"))]
    # The second BL instruction in this actual smoke program has top byte 0x94.
    cases += [(source / "selfhost/native/aarch64_smoke.syl", 0x94),
              (source / "selfhost/native/aoptimize_test.syl", 0)]
    if a.with_arm_source_driver:
        cases += [(source / "selfhost/native/acodegen_source_test.syl", None)]
    for src, expected in cases:
        stem = src.stem
        binaries = [out / f"{stem}.{mode}.elf" for mode in ("base", "shadow")]
        for mode, exe, artifact in zip(("base", "shadow"), (base, shadow), binaries):
            stdout, stderr = compile(exe, src, artifact)
            (out / f"{stem}.{mode}.stdout").write_bytes(stdout)
            (out / f"{stem}.{mode}.stderr").write_bytes(stderr)
        blob = binaries[0].read_bytes()
        assert blob == binaries[1].read_bytes(), f"ELF changed for {stem}"
        if expected is not None:
            stdout = (b"aoptimize: checks run, fails=0\naoptimize: pass\n"
                      if stem == "aoptimize_test" else b"")
            assert run(binaries[0]) == run(binaries[1]) == (expected, stdout, b""), stem
        else:
            simple = out / "arm-input.syl"
            simple.write_text("fn main() i32 { return 42; }\n")
            nested = [out / f"arm-{mode}.elf" for mode in ("base", "shadow")]
            for binary, arm in zip(binaries, nested):
                assert run(binary, (simple, arm)) == (0, b"", b"")
            arm = nested[0].read_bytes()
            assert arm == nested[1].read_bytes() and arm[:4] == b"\x7fELF"
            assert int.from_bytes(arm[18:20], "little") == 183  # EM_AARCH64
        print(stem, expected, len(blob), hashlib.sha256(blob).hexdigest(), flush=True)

if __name__ == "__main__":
    main()
