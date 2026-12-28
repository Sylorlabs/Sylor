#!/usr/bin/env python3
"""Bounded offline synthesis for a total, signed three-parameter clamp."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from itertools import permutations, product
import json
from pathlib import Path
import re
import struct
import subprocess

PIN = "b287e04fe118595f577f877fae29f70bb87a8133"
SEED = "498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"
NAMES = ("x", "lo", "hi")
INDEX = {x:i for i,x in enumerate(NAMES)}
CONTRACT = dict(schema="sylor-order-contract-v1", function="clamp_spec",
                parameters=[[x, "i32"] for x in NAMES], result="i32",
                specification=["signed_max", "lo", ["signed_min", "x", "hi"]], body=None)
ENDPOINTS = (-2**31, 0, 2**31-1)
BAD = {
    "inverted": ("lt","x","lo",("ret","lo"),("lt","hi","x",("ret","hi"),("ret","x"))),
    "unsigned": ("ult","x","hi",("ret","lo"),("ret","hi")),
    "unbound": ("lt","x","tmp",("ret","lo"),("ret","hi")),
}
BASELINE = ("lt","hi","lo",("ret","lo"),
            ("lt","x","lo",("ret","lo"),("lt","hi","x",("ret","hi"),("ret","x"))))


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def load(path):
    def unique(pairs):
        out = {}
        for key, value in pairs:
            require(key not in out, "duplicate key")
            out[key] = value
        return out
    with path.open(encoding="utf-8") as src:
        data = src.read(8193)
    require(len(data) <= 8192, "oversized request")
    return json.loads(data, object_pairs_hook=unique)


def oracle(row):
    x, lo, hi = row
    if lo >= hi or x <= lo:
        return lo
    return hi if x >= hi else x


def cost(node):
    if node[0] == "ret":
        return (0,0)
    a,n = cost(node[3])
    b,m = cost(node[4])
    return 1+max(a,b), 1+n+m


@lru_cache(None)
def solve(rows, budget):
    for p,i in INDEX.items():
        if all(r[i] == oracle(r) for r in rows):
            return ("ret",p)
    if not budget:
        return None
    candidates = []
    for a,b in (("x","hi"),("x","lo"),("lo","hi"),("hi","x"),("lo","x"),("hi","lo")):
        i,j = INDEX[a],INDEX[b]
        yes = tuple(r for r in rows if r[i] < r[j])
        no = tuple(r for r in rows if r[i] >= r[j])
        if yes and no:
            y,n = solve(yes,budget-1),solve(no,budget-1)
            if y is not None and n is not None:
                candidates.append(("lt",a,b,y,n))
    return min(candidates,key=cost) if candidates else None


def validate(node, budget):
    require(isinstance(node,(tuple,list)) and node, "invalid tree")
    if node[0] == "ret":
        require(len(node)==2 and node[1] in NAMES, "invalid return binding")
        return
    require(node[0]=="lt", "only signed less-than admitted")
    require(budget>0 and len(node)==5, "comparison budget or arity")
    require(node[1] in NAMES and node[2] in NAMES and node[1]!=node[2], "invalid operands")
    validate(node[3],budget-1)
    validate(node[4],budget-1)


def evaluate(node, row):
    while node[0] != "ret":
        _, a,b,y,n = node
        node = y if row[INDEX[a]] < row[INDEX[b]] else n
    return row[INDEX[node[1]]]


def prove(node):
    validate(node,2)
    # Independent cover: partition each permutation into ordered tie blocks.
    orders = set()
    for perm in permutations(range(3)):
        for a,b in product((0,1),repeat=2):
            r = [0,0,0]
            for i,v in zip(perm,(0,a,a+b)):
                r[i] = v
            orders.add(tuple(r))
    require(len(orders)==13, "incomplete signed order partition")
    for r in sorted(orders):
        x,lo,hi = r
        require(evaluate(node,r)==max(lo,min(x,hi)),f"symbolic counterexample {r}")
    return len(orders)


def body(t, indent=1):
    pad = "    "*indent
    if t[0]=="ret":
        return pad+f"return {t[1]};\n"
    _,a,b,y,n = t
    return pad+f"if ({a} < {b}) {{\n"+body(y,indent+1)+pad+"} else {\n"+body(n,indent+1)+pad+"}\n"


def source(t):
    out = "fn clamp_spec(x:i32,lo:i32,hi:i32) i32 {\n"+body(t)+"}\nfn main() i32 {\n"
    out += "    let mn:i32=0-2147483647-1;\n    let mx:i32=2147483647;\n"
    lit = dict(zip(ENDPOINTS,("mn","0","mx")))
    for i,r in enumerate(product(ENDPOINTS,repeat=3),1):
        require(evaluate(t,r)==oracle(r), "numeric oracle mismatch")
        args = ",".join(lit[x] for x in r)
        out += f"    if (clamp_spec({args}) != {lit[oracle(r)]}) {{ return {i}; }}\n"
    return out+"    return 42;\n}\n"


def same_entry(image, code):
    require(image[:20] == bytes.fromhex("7f454c4602010100000000000000000002003e00"), "not Linux x86-64 ELF")
    entry, phoff = struct.unpack_from("<QQ",image,24)
    width,count = struct.unpack_from("<HH",image,54)
    require(width==56, "unexpected program header width")
    offsets = []
    for i in range(count):
        kind, flags, off, va, _, filesz, _, _ = struct.unpack_from("<IIQQQQQQ",image,phoff+i*width)
        if kind==1 and flags&1 and va<=entry<va+filesz and entry+len(code)<=va+filesz:
            offsets.append(off+entry-va)
    require(len(offsets)==1 and code and image[offsets[0]:offsets[0]+len(code)]==code,
            "native view does not match compiled entry bytes")
    return offsets[0]


def native(t, seed, work):
    seed = seed.resolve(strict=True)
    require(sha256(seed.read_bytes()).hexdigest()==SEED, "wrong seed")
    work = work.resolve()
    work.mkdir(parents=True,exist_ok=False)
    src = work/"clamp.syl"
    src.write_text(source(t),encoding="utf-8")
    def run(*args):
        return subprocess.run(args,cwd=work,capture_output=True,timeout=20)
    built = run(seed,"build","clamp.syl","-o","clamp.elf","--no-zagd","--no-analyze","--no-foreground-cache")
    require(built.returncode==0,built.stderr.decode(errors="replace"))
    check = run(seed,"check","clamp.syl","--strict","--no-zagd")
    require(check.returncode==0,check.stderr.decode(errors="replace"))
    exe = work/"clamp.elf"
    executed = run(exe)
    require(executed.returncode==42 and not executed.stdout and not executed.stderr,
            f"native test failed, exit {executed.returncode}")
    view = run(seed,"view","clamp.syl","--level","native","--no-zagd")
    machine = re.search(rb"^// machine-code-hex=([0-9a-f]+)$",view.stdout,re.M)
    require(view.returncode==0 and machine and b"lowering=zir-direct" in view.stdout
            and b"artifact_ir_consumed=1" in view.stdout
            and b"transform_count=0 artifact_transform_consumed=0" in view.stdout, "wrong native route")
    code,image = bytes.fromhex(machine[1].decode()),exe.read_bytes()
    return dict(route="zir-direct",cli_transform_consumed=0,strict_check_exit=0,native_exit=42,
                endpoint_cases=27,entry_file_offset=same_entry(image,code),code_bytes=len(code),
                elf_sha256=sha256(image).hexdigest())


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("contract",type=Path)
    p.add_argument("--candidate",type=Path)
    p.add_argument("--seed",type=Path)
    p.add_argument("--work",type=Path)
    a = p.parse_args()
    require(load(a.contract)==CONTRACT, "unsupported contract or nonblank body")
    require(bool(a.seed)==bool(a.work), "seed and work must be paired")
    rows = tuple(product(range(3),repeat=3))
    require(solve(rows,1) is None,"unexpected depth-one solution")
    tree = load(a.candidate) if a.candidate else solve(rows,2)
    orders = prove(tree)
    refusals = {}
    for name,mutant in BAD.items():
        try:
            prove(mutant)
        except ValueError as e:
            refusals[name] = str(e)
        else:
            raise ValueError("accepted invalid mutant")
    require(all(evaluate(BASELINE,r)==oracle(r) for r in rows),"invalid hand baseline")
    report = dict(pin=PIN,seed_sha256=SEED,tree=tree,weak_orders=orders,
                  depth_and_sites=cost(tree),hand_validity_first_depth_and_sites=cost(BASELINE),
                  source_sha256=sha256(source(tree).encode()).hexdigest(),refusals=refusals)
    if a.seed:
        report["native"] = native(tree,a.seed,a.work)
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    try:
        main()
    except (ValueError,OSError,RecursionError,subprocess.TimeoutExpired) as e:
        raise SystemExit("refused: "+str(e))
