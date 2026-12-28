#!/usr/bin/env python3
"""Validate exact len-only shadow records, emitted ELF parity, and a runtime oracle."""
import argparse
import hashlib
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from prepare import PINS

# From pinned isa.syl. Only local branches can have label fields.
LABEL = 0
BRANCHES = set(range(10, 17))
SCALAR = {1,2,3,4,5,6,7,8,17,20,21,22,23,24,25,26,27,28,29,30,95,96,97,98}
FIELDS = {"clone", "visit", "lower", "ins"}

def check(ok, why):
    if not ok:
        raise ValueError(why)

def normalized(rows):
    check(rows, "empty body")
    labels = {}
    for kind, dst, src, imm, disp, lbl in rows:
        if kind == LABEL:
            check(lbl >= 0 and lbl not in labels, ("duplicate/malformed local label", lbl))
            labels[lbl] = len(labels)
    check(rows[0][0] == LABEL and rows[-1][0] == 17, "not a complete function trace")
    out = []
    for kind, dst, src, imm, disp, lbl in rows:
        if kind == LABEL or kind in BRANCHES:
            check(lbl in labels, ("non-local control transfer", kind, lbl))
            lbl = labels[lbl]
        else:
            check(kind in SCALAR and lbl == -1, ("call/unknown opcode/relocation", kind, lbl))
        out.append((kind, dst, src, imm, disp, lbl))
    return tuple(out)

def parse(path, cwd, provider, expect):
    groups = defaultdict(dict)
    instructions = defaultdict(dict)
    for line in path.read_text().splitlines():
        if not line.startswith("LENS|"): continue
        _, event, origin, mangled, payload, n = line.split("|")
        check(event in FIELDS, ("unknown record", event))
        check(mangled.startswith("len_") and len(mangled) > 4, ("unexpected callee", mangled))
        check((cwd/origin).resolve() == provider, ("not exact list provider path", origin))
        count = int(n)
        if event == "ins":
            check(count not in instructions[mangled] and count >= 0, ("bad instruction ordinal", mangled, count))
            fields = tuple(map(int, payload.split(",")))
            check(len(fields) == 6, ("bad instruction field count", fields))
            instructions[mangled][count] = fields
        else:
            check(event not in groups[mangled], ("double phase", mangled, event))
            groups[mangled][event] = (payload, count)
    check(set(groups) == set(instructions), "missing lower/clone/visit instruction group")
    check(len(groups) == expect, ("actual independently expected instantiation count", len(groups), expect))
    shapes = Counter()
    rows = []
    for symbol, g in sorted(groups.items()):
        check(set(g) == FIELDS-{"ins"}, ("incomplete observed phases", symbol))
        nominal, clones = g["clone"]
        pty, nins = g["lower"]
        check(nominal and clones == 1 and g["visit"] == ("", 1), ("not one exact stock len return block",symbol,g))
        check(pty.startswith("ArrayList_"), ("unexpected lowered parameter", symbol, pty))
        ins = instructions[symbol]
        check(set(ins) == set(range(nins)), ("non-contiguous lowered body", symbol))
        shape = normalized([ins[i] for i in range(nins)])
        fingerprint = hashlib.sha256(json.dumps(shape).encode()).hexdigest()
        shapes[fingerprint] += 1
        rows.append(dict(symbol=symbol, nominal_type=nominal, parameter=pty,
                         clone_top_level_stmts=clones, fixpoint_top_level_stmts=1,
                         lowering_calls=1, raw_instructions=nins, normalized_ir_sha256=fingerprint))
    check(len({x["nominal_type"] for x in rows}) == len(rows), "mangled/nominal collision")
    return rows, shapes

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ["trace", "route_log", "baseline", "observed", "provider", "source_cwd", "stdout_oracle"]:
        p.add_argument(name, type=Path)
    p.add_argument("--expected", type=int, required=True, help="independent actual expected len instantiation count")
    p.add_argument("--exit", type=int, required=True, help="independent runtime status oracle")
    p.add_argument("--arg", action="append", default=[])
    a = p.parse_args()
    a.baseline = a.baseline.resolve()
    a.observed = a.observed.resolve()
    check(a.expected >= 0, "negative expectation")
    check(a.route_log.read_text().splitlines()[0] == "verified-ast-bridge", "not ordinary AST bridge")
    elf = a.baseline.read_bytes()
    check(elf.startswith(b"\x7fELF"), "not ELF")
    check(a.observed.read_bytes() == elf, "instrumentation changed emitted program")
    provider = a.provider.resolve()
    check(hashlib.sha256(provider.read_bytes()).hexdigest() == PINS["std/list.syl"], "source provider pin mismatch")
    rows, shapes = parse(a.trace, a.source_cwd.resolve(), provider, a.expected)
    want = a.stdout_oracle.read_bytes()
    for exe in (a.baseline, a.observed):
        q = subprocess.run([str(exe), *a.arg], capture_output=True, timeout=30)
        check((q.returncode, q.stdout, q.stderr) == (a.exit, want, b""), ("independent runtime oracle mismatch", exe, q.returncode))
    print(json.dumps({
        "baseline_and_observed_elf_sha256": hashlib.sha256(elf).hexdigest(),
        "runtime_oracle_passed_for_both": True, "modes": "trace-only; no output optimization",
        "actual_len_clones": len(rows), "actual_len_fixpoint_visits": len(rows),
        "actual_len_body_lowerings": len(rows),
        "identical_pre_pass_groups": dict(shapes),
        "upper_bound_duplicate_body_opportunities": sum(n-1 for n in shapes.values()),
        "not_a_share_eligibility_or_speed_claim": True, "rows": rows}, indent=2))

if __name__ == "__main__":
    main()
