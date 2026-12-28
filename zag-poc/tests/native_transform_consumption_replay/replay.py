#!/usr/bin/env python3
"""Replay explicit transformation admission versus actual native consumption."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

SEED = "498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"
FLAG = ("--foreground-transform", "const-i32-add-v1")
COMMON = ("--no-zagd", "--no-analyze", "--no-foreground-cache")
SIMPLE = (
    "fn main() i32 { let x:i32=2147483647+1; "
    "if (x<0) { return 42; } else { return 1; } }\n"
)
CASES = {
    "direct": SIMPLE,
    "live-wide-ast-bridge": "fn wide(n:i64) i64 { return n+2147483648; }\n"
        + SIMPLE.replace("x<0", "x<0 && wide(1)>2147483648"),
    "no-add": "fn main() i32 { let x:i32=3; return x; }\n",
}


def execute(*args):
    return subprocess.run(args, capture_output=True, text=True, timeout=15)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replay(compiler, folder):
    results = {}
    for name, source in CASES.items():
        path = folder / (name + ".syl")
        path.write_text(source, encoding="utf-8")
        row = {}
        for variant, flags in (("stock", ()), ("selected", FLAG)):
            product = folder / (name + "." + variant)
            build = execute(compiler, "build", path, "-o", product, *COMMON, *flags)
            view = execute(compiler, "view", path, "--level", "native", "--no-zagd", *flags)
            item = {"build_exit": build.returncode, "view_exit": view.returncode}
            if product.is_file():
                emitted = re.search(r"\((\d+) bytes main,", build.stdout)
                assert build.returncode == 0 and emitted, build
                native = execute(product)
                assert not native.stdout and not native.stderr, native
                item.update(elf_sha256=digest(product), runtime_exit=native.returncode,
                            main_code_bytes=int(emitted.group(1)))
            else:
                assert build.returncode == 1 and view.returncode == 1, (build, view)
                assert "had no checked source match" in build.stderr and "had no checked source match" in view.stderr
            if view.returncode == 0:
                route = re.search(r" lowering=(\S+)", view.stdout)
                status = re.search(r" transform_count=(\d+) artifact_transform_consumed=(\d+)", view.stdout)
                assert route and status, view
                item.update(route=route.group(1), checked_count=int(status.group(1)),
                            consumed=int(status.group(2)))
            row[variant] = item
        results[name] = row

    direct = results["direct"]
    assert [direct[v]["runtime_exit"] for v in ("stock", "selected")] == [42, 42]
    assert [direct[v]["main_code_bytes"] for v in ("stock", "selected")] == [230, 198]
    assert direct["selected"]["route"] == "zir-direct" and direct["selected"]["consumed"] == 1
    assert direct["stock"]["consumed"] == 0
    assert direct["stock"]["elf_sha256"] != direct["selected"]["elf_sha256"]

    mixed = results["live-wide-ast-bridge"]
    for result in mixed.values():
        assert result["route"] == "verified-ast-bridge" and result["consumed"] == 0
        assert result["runtime_exit"] == 42
    assert mixed["selected"]["checked_count"] == 1 and mixed["stock"]["checked_count"] == 0
    assert mixed["stock"]["elf_sha256"] == mixed["selected"]["elf_sha256"]
    assert results["no-add"]["selected"] == {"build_exit": 1, "view_exit": 1}
    assert results["no-add"]["stock"]["runtime_exit"] == 3
    return results


if __name__ == "__main__":
    compiler = Path(sys.argv[1]).resolve(strict=True)
    if digest(compiler) != SEED:
        raise SystemExit("This historical replay requires the pinned tracked Linux seed")
    with tempfile.TemporaryDirectory(prefix="sylor-transform-route-") as tmp:
        print(json.dumps(replay(compiler, Path(tmp)), indent=2, sort_keys=True))
