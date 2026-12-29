#!/usr/bin/env python3
"""Three-register signed order-network experiment, not a Sylor backend patch."""
from collections import deque
import ctypes
from itertools import combinations, permutations, product
from pathlib import Path
import random
import re
import subprocess
import tempfile

ORDERS = sorted({tuple((0, cuts[0], sum(cuts))[p.index(i)] for i in range(3))
                 for p in permutations(range(3)) for cuts in product((0,1),repeat=2)})
NAMES = ("clamp", "median")
REG = ("%edi", "%esi", "%edx")  # SysV x86-64 i32 arguments, all caller-saved.
AUX = "%eax"                   # Explicit pair-swap temporary; also return register.


def need(ok,msg):
    if not ok:
        raise ValueError(msg)


def spec(name,r):
    x,lo,hi = r
    if name=="clamp":
        if hi<=lo or x<=lo: return lo
        if x>=hi: return hi
        return x
    if name=="median":
        return sorted(r)[1]
    raise ValueError("unknown spec")


def next_state(state,op):
    action,i,j = op
    a,b = state[i],state[j]
    out=list(state)
    if action=="min":
        out[i]=tuple(min(x,y) for x,y in zip(a,b))
    elif action=="max":
        out[i]=tuple(max(x,y) for x,y in zip(a,b))
    else:
        out[i]=tuple(min(x,y) for x,y in zip(a,b))
        out[j]=tuple(max(x,y) for x,y in zip(a,b))
    return tuple(out)


def search(name):
    expected=tuple(spec(name,r) for r in ORDERS)
    start=tuple(tuple(r[i] for r in ORDERS) for i in range(3))
    queue=deque([(start,())])
    seen={start}
    # Destructive one-result or dual-result min/max comparators. Both cost one
    # comparison but a pair also needs an extra conditional move and temporary.
    ops=[(a,i,j) for a in ("min","max") for i,j in permutations(range(3),2)]
    ops += [("pair",i,j) for i,j in combinations(range(3),2)]
    while queue:
        state,plan=queue.popleft()
        if expected in state:
            return plan,state.index(expected)
        if len(plan)==3: continue
        for op in ops:
            after=next_state(state,op)
            if after not in seen:
                seen.add(after)
                queue.append((after,plan+(op,)))
    raise ValueError("no plan in bound")


def checked(name,plan,ret):
    need(name in NAMES,"unknown spec")
    need(type(ret) is int and 0<=ret<3 and len(plan)<=3,"invalid return register or budget")
    for action,i,j in plan:
        need(action in ("min","max","pair") and type(i) is int and type(j) is int
             and 0<=i<3 and 0<=j<3 and i!=j,"invalid comparator")
    # Independent partition + math oracle (producer uses mutable register signatures).
    checked_orders=set()
    for row in product(range(3),repeat=3):
        checked_orders.add(tuple(sorted(set(row)).index(x) for x in row))
        signed=[(-2**31,0,2**31-1)[i] for i in row]
        r=signed.copy()
        for mode,i,j in plan:
            before_i,before_j=r[i],r[j]
            if before_i>before_j and mode in ("min","pair"):
                r[i]=before_j
                if mode=="pair": r[j]=before_i
            elif before_i<before_j and mode=="max":
                r[i]=before_j
        x,lo,hi=signed
        expected=max(lo,min(x,hi)) if name=="clamp" else sum(signed)-min(signed)-max(signed)
        need(r[ret]==expected,f"signed counterexample {signed}")
    need(len(checked_orders)==13,"incomplete symbolic coverage")


def assembly(name,plan,ret):
    checked(name,plan,ret)
    out=[f".globl {name}",f".type {name}, @function",f"{name}:"]
    for op,i,j in plan:
        a,b=REG[i],REG[j]
        if op=="pair": out.append(f"    movl {a}, {AUX}")
        out.append(f"    cmpl {b}, {a}")
        out.append(f"    cmov{'l' if op=='max' else 'g'} {b}, {a}")
        if op=="pair": out.append(f"    cmovg {AUX}, {b}")
    out += [f"    movl {REG[ret]}, %eax","    ret",f".size {name}, .-{name}"]
    return "\n".join(out)+"\n"


def command(*args):
    return subprocess.run(args,check=True,capture_output=True,text=True,timeout=20).stdout


def compare(path, names):
    items={}
    for name in names:
        asm=command("objdump","-d","--disassemble="+name,path)
        ops=re.findall(r"^\s*[0-9a-f]+:\s+(?:[0-9a-f]{2} )+\s*(\w+)",asm,re.M)
        need(ops and ops[-1]=="ret","missing emitted function")
        items[name]=ops
    return items


def main():
    baseline = Path(__file__).with_name("reference.c")
    selected={name:search(name) for name in NAMES}
    for name,(plan,ret) in selected.items():
        checked(name,plan,ret)
        first,i,j=plan[0]
        for mutant,output in ((("max" if first=="min" else "min",i,j),ret), (plan[0],(ret+1)%3)):
            try: checked(name,(mutant,)+plan[1:],output)
            except ValueError: pass
            else: raise ValueError("mutant incorrectly accepted")
    with tempfile.TemporaryDirectory() as tmp:
        w=Path(tmp)
        source=w/"selection.S"
        source.write_text(".text\n"+"".join(assembly(name,*selected[name]) for name in NAMES)
                          +'.section .note.GNU-stack,"",@progbits\n')
        generated=w/"selection.so"
        command("gcc","-shared","-fPIC",source,"-o",generated)
        # A deliberately misencoded first predicate must fail real native
        # execution; a correct plan alone cannot certify executable bytes.
        mutant=w/"unsigned.S"
        mutant.write_text(source.read_text().replace("cmovg","cmova",1))
        bad=w/"unsigned.so"
        command("gcc","-shared","-fPIC",mutant,"-o",bad)
        badlib=ctypes.CDLL(str(bad))
        badclamp=badlib.clamp
        badclamp.argtypes=[ctypes.c_int32]*3
        badclamp.restype=ctypes.c_int32
        witness=(-1,-2,1)
        need(badclamp(*witness)!=spec("clamp",witness),"bad machine predicate escaped")
        print("unsigned native mutant rejected on",witness)
        controls=[]
        for lang,std in (("c","c17"),("c++","c++20")):
            path=w/f"{lang}.so"
            command("gcc","-x",lang,"-std="+std,"-O3","-march=native","-fPIC","-shared",baseline,"-o",path)
            controls.append(path)
        names=(generated,*controls)
        funcs=[]
        for index,f in enumerate(names):
            m=ctypes.CDLL(str(f))
            current={n:getattr(m,n) for n in NAMES}
            if index:
                current["median_same_schedule"]=m.median_same_schedule
            for function in current.values():
                function.argtypes=[ctypes.c_int32]*3
                function.restype=ctypes.c_int32
            funcs.append(current)
        rng=random.Random(20261228)
        data=list(product((-2**31,-2,-1,0,1,2,2**31-1),repeat=3))
        data += [tuple(rng.randrange(-2**31,2**31) for _ in range(3)) for _ in range(32768)]
        for row in data:
            for n in NAMES:
                expected=spec(n,row)
                need(all(f[n](*row)==expected for f in funcs), f"native disagreement {n}:{row}")
            need(all(f["median_same_schedule"](*row)==sorted(row)[1] for f in funcs[1:]), "median schedule mismatch")
        decoded=[compare(f,NAMES if i==0 else NAMES+("median_same_schedule",)) for i,f in enumerate(names)]
        for name in NAMES:
            print(name,selected[name],*[r[name] for r in decoded])
        print("median same comparator schedule in C/C++",*[r["median_same_schedule"] for r in decoded[1:]])
        print(len(data),"triples per function, eight functions; signed ordering, ties and mutations checked")


if __name__=="__main__":
    main()
