#!/usr/bin/env python3
"""Generate a research-only replacement ncodegen.syl for the focused driver."""
import argparse
from pathlib import Path
from hashlib import sha256


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline", type=Path, help="exact pinned main ncodegen.syl")
    p.add_argument("output", type=Path)
    args = p.parse_args()
    raw = args.baseline.read_bytes()
    if sha256(raw).hexdigest() != BASELINE:
        raise ValueError("unreviewed ncodegen source")
    text = raw.decode()
    marker = "    cg_lower_expr(out, bb.l, env, syms, cg);        // pushes l bits"
    if text.count(marker) != 1:
        raise ValueError("unexpected floating-point lowering")
    text = text.replace(marker, "    if (rfp_try(out,bb,env,syms,cg)==1) { return; }\n" + marker)
    text += "\n" + Path(__file__).with_name("sylor_fp_region.syl").read_text()
    with args.output.open("x") as f:
        f.write(text)


if __name__ == "__main__":
    BASELINE = "49b397cc1dc02511a758742415092c95a705f178630c8a9b7b0f86f786bfe443"
    main()
