#!/usr/bin/env python3
"""One ordinary x86 compiler seed, exact runtime import, independent Jacobi oracle."""
import argparse
import copy
import json
import os
import random
import struct
import subprocess
from pathlib import Path
from plan import (HERE, PIN, SEED, RUNTIME, MODULE, SHELL, CONTRACT, Refusal,
                  choose, render, fingerprint, verify_schedule)


def require(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def digest(path):
    return fingerprint(path.read_bytes())


def case(seed, n, t, x, y, variant="random"):
    rng = random.Random(seed)
    if variant == "random":
        cells = [rng.randrange(65536) for _ in range(n*n)]
    else:
        cells = [65535 if variant == "max" else 0] * (n*n)
        if variant == "corner":
            cells[8*n+11] = 512
        if variant == "sided":
            cells[4*n+8] = 512
        if variant in ("stale", "round"):
            cells[4*n+4] = 256 if variant == "stale" else 7
    return n, t, x, y, cells


def replay(n, t, x, y, raw, weights, divisor):
    # Independent full Python replay, fresh zero grid per stage, coordinate
    # tuples and integer // (no plan, crop, parity swap, or flattened offsets).
    cur = [[raw[yy*n+xx] if 0 < xx < n-1 and 0 < yy < n-1 else 0
            for xx in range(n)] for yy in range(n)]
    prior = cur
    for _ in range(t):
        nxt = [[0]*n for _ in range(n)]
        for yy in range(1, n-1):
            for xx in range(1, n-1):
                nxt[yy][xx] = sum(cur[yy+dy][xx+dx] * w for dx, dy, w in weights)//divisor
        prior, cur = cur, nxt
    return cur[y][x], prior[y][x]


def expected_source_edits(raw, contract):
    records = {}
    a = b"4*(src[i] as i32)+(src[i-1] as i32)+(src[i+1] as i32)+\n                        (src[i-n] as i32)+(src[i+n] as i32)"
    require(raw.count(a) == 1, "positive zone not found")
    swapped = raw.replace(a, b"2*(src[i+n] as i32)+(src[i] as i32)+3*(src[i-1] as i32)")
    swapped = swapped.replace(b"(s/8)", b"(s/7)")
    # Legal alternate formatting and a comment with a deliberately misleading
    # observer/import. Only actual pinned lexer // comments are ignored.
    swapped = b'// emit(q[yq*n+xq]); @import("lie.syl")\r\n' + swapped.replace(b"while(y<=n-2)", b"while ( y <= n - 2 )")
    center = raw.replace(a, b"(src[i] as i32)").replace(b"(s/8)", b"(s/1)")
    extra = raw.replace(b"emit(p[yq*n+xq] as i32);", b"emit(p[yq*n+xq] as i32);emit(p[xq*n+yq] as i32);")
    stale = raw.replace(b"emit(p[yq*n+xq] as i32);", b"emit(q[yq*n+xq] as i32);")
    mutations = {
        "added_observer": extra,
        "pre_final_swap": stale,
        "axis_swapped_observation": raw.replace(b"yq*n+xq", b"xq*n+yq"),
        "destination_alias": raw.replace(b"update(p,q,n)", b"update(p,p,n)"),
        "dropped_swap": raw.replace(b"p=q;q=tmp;", b"q=tmp;"),
        "phase_order": raw.replace(b"update(p,q,n);\n        let tmp:*i64=p;p=q;q=tmp;", b"let tmp:*i64=p;p=q;q=tmp;\n        update(p,q,n);"),
        "relaxed_grid_extent": raw.replace(b"n>512", b"n>513"),
        "relaxed_file_extent": raw.replace(b"!=2*n*n", b"<2*n*n"),
        "changed_boundary": raw.replace(b"p[i]=0;q[i]=0;", b"p[i]=1;q[i]=0;"),
        "changed_runtime": raw.replace(b"../std/rt.syl", b"../std/alt.syl"),
        "changed_decoder": raw.replace(b"256*(bytes", b"128*(bytes"),
        "escaped_pointer": raw.replace(b"let t:i32=0;", b"emit(p[0] as i32);let t:i32=0;"),
        "unknown_provider": raw.replace(b"update(p,q,n)", b"alternate(p,q,n)"),
        "different_program": raw+b"\nfn extra()i32{return 1;}\n",
        "second_import": b'@import("observer.syl")\n'+raw,
        "offset_plus_two": raw.replace(b"src[i+1]", b"src[i+2]"),
        "op_subtraction": raw.replace(b"+(src[i+1]", b"-(src[i+1]"),
        "duplicate_offset": raw.replace(b"src[i+1]", b"src[i-1]"),
        "mixed_width": raw.replace(b"src[i+1] as i32", b"src[i+1] as i64"),
        "unknown_expression_call": raw.replace(b"(src[i+1] as i32)", b"readarg(i)"),
        "zero_weight": raw.replace(b"4*(src", b"0*(src"),
        "huge_product": raw.replace(b"4*(src", b"50000*(src").replace(b"(s/8)", b"(s/50004)"),
        "zero_divisor": raw.replace(b"(s/8)", b"(s/0)"),
        "growth": raw.replace(b"(s/8)", b"(s/7)"),
        "unsupported_block_comment": b"/* check */\n"+raw,
        "unrecognized_bytes": b"\x00"+raw,
    }
    for label, src in mutations.items():
        out, report = choose(src, contract)
        require(src != raw and out == src and report["decision"] == "stock", label)
        records[label] = report["reason"]
    for field, val in [("boundary", "replicate"), ("schema", True),
                       ("observation", {"schedule": "after_final_swap", "points": [["xq", "yq"], ["yq", "xq"]]})]:
        spec = copy.deepcopy(CONTRACT)
        spec[field] = val
        label = f"contract_{field}"
        out, report = choose(raw, json.dumps(spec).encode())
        require(out == raw and report["decision"] == "stock", label)
        records[label] = report["reason"]
    for label, spec in [("duplicate_contract_key", contract.replace(b'{', b'{"schema":2,', 1)),
                        ("malformed_contract", b"{")]:
        out, report = choose(raw, spec)
        require(out == raw and report["decision"] == "stock", label)
        records[label] = report["reason"]
    out, status = choose(raw, contract, True)
    require(out == raw and status == {"decision": "stock", "reason": "opt_out"}, "opt-out")
    records["opt_out"] = status["reason"]
    return swapped, center, extra, stale, records


def check_geometry():
    # Independently enumerate all four cross reads in small grids, real clipped
    # edges, and interval endpoints on the max grid; count checks, no timing.
    checks = 0
    for n in [*range(4, 13), 31, 512]:
        qs = range(1,n-1) if n < 9 else (1,2,n//2,n-3,n-2)
        for x in qs:
            for y in qs:
                for steps in (1,2,3,5,24):
                    for rstep in (0,1):
                        for t in range(steps):
                            rr = (steps-1-t)*rstep
                            xmin,xmax = max(1,x-rr),min(n-2,x+rr)
                            ymin,ymax = max(1,y-rr),min(n-2,y+rr)
                            for xx in (xmin,xmax):
                                for yy in (ymin,ymax):
                                    for dx,dy in ((0,0),(-rstep,0),(rstep,0),(0,-rstep),(0,rstep)):
                                        px,py = xx+dx,yy+dy
                                        require(0<=px<n and 0<=py<n, "out-of-grid predecessor")
                                        require(abs(px-x)<=rr+rstep and abs(py-y)<=rr+rstep,
                                                "unavailable dependency")
                                        checks += 1
    return checks


def nwork(n, t, x, y, r):
    def count(stage_r, lo, hi):
        return (min(hi,x+stage_r)-max(lo,x-stage_r)+1)*(min(hi,y+stage_r)-max(lo,y-stage_r)+1)
    return {"full_updates": t*(n-2)**2, "cone_updates": sum(count(k*r,1,n-2) for k in range(t)),
            "full_initial_input_cells": (n-2)**2, "cone_initial_input_cells": count(t*r,1,n-2),
            "native_allocated_bytes_both_modes": 16*n*n, "file_bytes_both_modes": 2*n*n}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("repo",type=Path)
    p.add_argument("work",type=Path)
    p.add_argument("--cpu",type=int,default=2)
    args=p.parse_args()
    root, work=args.repo.resolve(),args.work.resolve()
    git=lambda *c:subprocess.check_output(["git","-C",root,*c],text=True).strip()
    require(git("rev-parse","HEAD")==PIN and not git("status","--porcelain","--untracked-files=no"), "not clean pinned tree")
    require(not work.exists() and not work.is_relative_to(Path(git("rev-parse","--show-toplevel"))), "new external work dir required")
    for name, expected in [("znc",SEED),("std/rt.syl",RUNTIME),("sylor.mod",MODULE)]:
        require(digest(root/name)==expected, f"bad pinned {name}")
    require(digest(HERE/"shell.spec")==SHELL, "changed checker authority")
    os.sched_setaffinity(0,{args.cpu})
    (work/"std").mkdir(parents=True)
    (work/"tests").mkdir()
    for path in ("std/rt.syl","sylor.mod"):
        (work/path).write_bytes((root/path).read_bytes())
    require(digest(work/"std/rt.syl")==RUNTIME and digest(work/"sylor.mod")==MODULE,
            "actual copied compiler closure differs")
    raw=(HERE/"full.syl").read_bytes()
    spec=(HERE/"contract.json").read_bytes()
    alternate, center, extra, stale, rejects = expected_source_edits(raw, spec)
    variants = {
        "cross": (raw, [(0,0,4),(-1,0,1),(1,0,1),(0,-1,1),(0,1,1)], 8),
        "alternate": (alternate, [(0,1,2),(0,0,1),(-1,0,3)], 7),
        "center": (center, [(0,0,1)], 1),
    }
    report={"pin":PIN,"seed_sha256":SEED,"runtime_sha256":RUNTIME,"module_sha256":MODULE,
            "target":"ordinary strict 2026 Linux x86-64 checked-in seed",
            "trusted_shell_sha256":SHELL, "bound_actual_imports":["std/rt.syl"], "timing":False,
            "compiler_command":["znc","tests/<case>.syl","--strict","--no-zagd","--no-analyze","--no-cache","-o","<case>"],
            "builds":{},"admissions":{},"refusals":rejects,"certificate_refusals":{},
            "geometry_checks":check_geometry(),"runs":{}, "examples":{}}
    def compile_native(label, data):
        name=f"tests/{label}.syl"
        (work/name).write_bytes(data)
        cmd=[str(root/"znc"),name,"--strict","--no-zagd","--no-analyze","--no-cache","-o",label]
        r=subprocess.run(cmd,cwd=work,capture_output=True,timeout=45)
        require(r.returncode==0 and not r.stderr, f"{label} seed failure: {r.stderr!r} {r.stdout!r}")
        report["builds"][label]={"source_sha256":fingerprint(data),"elf_sha256":digest(work/label)}
    for label, (source, _, _) in variants.items():
        planned, decision=choose(source,spec)
        require(decision["decision"]=="clipped" and planned!=source, f"{label} not admitted: {decision}")
        cert=decision["certificate"]
        report["admissions"][label]=cert
        if label=="cross":
            for key,val in [("radius_per_step",0),("max_numerator",0),("source_sha256","0"*64),("divide",9)]:
                forged={**cert,key:val}
                try:
                    render(source,spec,forged)
                except Refusal as e:
                    report["certificate_refusals"][key]=str(e)
                else:
                    raise RuntimeError("forged certificate accepted")
            try:
                verify_schedule({**cert,"radius_per_step":0})
            except Refusal as e:
                report["certificate_refusals"]["broken_schedule_direct"]=str(e)
            else:
                raise RuntimeError("missing neighbor geometry check")
        compile_native(label+"-stock",source)
        compile_native(label+"-plan",planned)
    # Only known-valid semantic mutations are compiled after fallback, not
    # malformed or potentially memory-unsafe negative specimens.
    compile_native("extra-stock",choose(extra,spec)[0])
    compile_native("stale-stock",choose(stale,spec)[0])

    def execute(label, n, t, x, y, answer, rc=0):
        r=subprocess.run([str(work/label),str(n),str(t),"input.bin",str(x),str(y)],
                         cwd=work,capture_output=True,timeout=10)
        require((r.returncode,r.stdout,r.stderr)==(rc,answer,b""),(label,n,t,x,y,r,answer,rc))
        report["runs"][label]=report["runs"].get(label,0)+1

    cases=[case(0,16,3,8,8,"corner"),case(0,9,2,4,4,"stale"),
           case(0,9,2,4,4,"round"),case(0,12,1,7,4,"sided"),
           case(0,5,1,2,2,"max"),case(0,5,1,1,1,"max"),
           case(0,3,2,1,1,"max"),case(2,11,0,3,7),case(2,11,3,0,9),
           case(3,11,3,10,10),case(7,9,24,4,4),case(17,256,24,2,253),
           case(19,256,24,128,128),case(5,512,2,511,200)]
    rng=random.Random(137)
    for i in range(42):
        n=rng.randrange(3,29)
        cases.append(case(i,n,rng.randrange(0,25),rng.randrange(n),rng.randrange(n)))
    for k, (n,t,x,y,values) in enumerate(cases):
        (work/"input.bin").write_bytes(struct.pack("<"+"H"*(n*n),*values))
        for label, (_,weights,denom) in variants.items():
            answer, prior=replay(n,t,x,y,values,weights,denom)
            for mode in ("stock","plan"):
                execute(label+"-"+mode,n,t,x,y,f"{answer}\n".encode())
            if label=="cross":
                if k in (0,1,2,3,4,5,6,7,8,9,10,11,12,13):
                    report["examples"][str(k)]={"n":n,"steps":t,"x":x,"y":y,"answer":answer}
                    if 0<x<n-1 and 0<y<n-1 and t and n>3:
                        report["examples"][str(k)].update(nwork(n,t,x,y,1))
                if k==1:
                    require((answer,prior)==(80,128),"stale independent witness not discriminating")
                    execute("stale-stock",n,t,x,y,b"128\n")
                if k==3:
                    other,_=replay(n,t,y,x,values,weights,denom)
                    require((answer,other)==(64,0),"axis witness not discriminating")
                    execute("extra-stock",n,t,x,y,b"64\n0\n")
    for label in variants:
        # Bad argv extent, bad file byte count, bad coordinate, bad step bound.
        (work/"input.bin").write_bytes(b"\0"*15)
        for mode in ("stock","plan"):
            for n,t,x,y in [(9,2,4,4),(513,0,4,4),(9,25,4,4),(9,2,-1,4),(9,2,9,4)]:
                execute(label+"-"+mode,n,t,x,y,b"",2)
    require([report["examples"][str(k)]["answer"] for k in range(7)]
            ==[1,80,1,64,65535,49151,16383],"oracle fixture drift")
    report["valid_cases_per_variant"]=len(cases)
    report["total_native_runs"]=sum(report["runs"].values())
    (work/"verification.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(json.dumps({"native_runs":report["total_native_runs"],"geometry_checks":report["geometry_checks"],
                      "source_or_contract_refusals":len(rejects),"certificate_refusals":len(report["certificate_refusals"])}))

if __name__=="__main__":
    main()
