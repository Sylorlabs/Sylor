"""Finite signed order proof of the exact, closed interval store frontier."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
SEED="498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"
RT="c177d853c704b820b2301354425d64477f2d2b004eece1bee99c79ffd8bb90ec"
PIN="b287e04fe118595f577f877fae29f70bb87a8133"
SPEC="245e3a2a4d27886580efa5d3933d4aa4dc75e86083803d5ebe5a54d001c1fc73"
PLAN=(
 ("fail_lt","a1","a0",-1),
 ("fail_lt","b1","b0",-2),
 ("select","max","lo","a0","b0"),
 ("select","min","hi","a1","b1"),
 ("finish","lo","hi"),
)
PARAMS=("a0","a1","b0","b1")
REG={"a0":"rdi","a1":"rsi","b0":"rdx","b1":"rcx","lo":"rdi","hi":"rsi"}
SENTINEL=(112358,-271828)
TOKEN=re.compile(r'[ \t\r\n]+|//[^\n]*|[a-zA-Z_][a-zA-Z_0-9]*|[0-9]+|<=|[{}\[\]();*:/=,<\-]')


def sha(raw): return sha256(raw).hexdigest()


def require(ok,why):
    if not ok: raise ValueError(why)


def tokens(raw):
    require(raw.isascii() and b"\0" not in raw and len(raw)<=4096,"unrecognized source bytes")
    text=raw.decode("ascii");at=0;seq=[]
    while at<len(text):
        m=TOKEN.match(text,at)
        require(m is not None,"unrecognized token")
        s=m[0]
        if s[0] not in " \t\r\n" and not s.startswith("//"):seq.append(s)
        at=m.end()
    return seq


def bind(source):
    pinned=(HERE/"clip.syl").read_bytes()
    require(sha(pinned)==SPEC,"closed source schema changed")
    require(tokens(source)==tokens(pinned),"not the admitted signed pure region and store guard")


def independent(row):
    a0,a1,b0,b1=row
    if a1<a0:return (-1,*SENTINEL)
    if b1<b0:return (-2,*SENTINEL)
    lo,hi=max(a0,b0),min(a1,b1)
    return (0,*SENTINEL) if lo>=hi else (1,lo,hi)


def plan_eval(plan,row):
    regs=dict(zip(PARAMS,row))
    for op,*args in plan:
        if op=="fail_lt":
            l,r,status=args
            if regs[l]<regs[r]:return (status,*SENTINEL)
        elif op=="select":
            kind,dst,first,second=args
            x,y=regs[first],regs[second]
            regs[dst]=y if ((x<y) if kind=="max" else (y<x)) else x
        else:
            lo,hi=map(regs.__getitem__,args)
            if lo>=hi:return (0,*SENTINEL)
            return (1,lo,hi)
    raise ValueError("no guarded result")


def prove(source,plan):
    bind(source)
    require(len(plan)==5,"one protected pair of stores")
    require(plan[:2] in (PLAN[:2],tuple(reversed(PLAN[:2]))),"signed failure guard set")
    for i in (2,3):
        op,kind,dst,l,r=plan[i]
        require(op=="select" and kind in ("max","min") and (dst,l,r)==PLAN[i][2:],
                "only flag-consuming register-to-register selects")
    require(plan[4]==PLAN[4],"must keep both stores after strict nonempty guard")
    # Enumerate all ordered tie partitions of the four endpoint identities.
    # A normalized rank representative is exact for every signed order,
    # because the admissible instructions never use coordinate arithmetic.
    ranks={tuple(sorted(set(xs)).index(x) for x in xs) for xs in product(range(4),repeat=4)}
    require(len(ranks)==75,"weak-order cover is incomplete")
    for xs in ranks:
        require(plan_eval(plan,xs)==independent(xs),f"order counterexample {xs}")
    return len(ranks)


def assembly(source,plan):
    prove(source,plan)
    code=[".text",".globl clip_axis",".type clip_axis,@function","clip_axis:"]
    for op,*args in plan:
        if op=="fail_lt":
            l,r,status=args
            code += [f"  cmpq %{REG[r]}, %{REG[l]}", f"  jl .Lbad{abs(status)}"]
        elif op=="select":
            kind,output,l,r=args
            require(REG[l]==REG[output],"destructive select unsafe")
            code += [f"  cmpq %{REG[r]}, %{REG[l]}",
                       f"  cmov{'l' if kind=='max' else 'g'}q %{REG[r]}, %{REG[output]}"]
        else:
            lo,hi=args
            code += [f"  cmpq %{REG[hi]}, %{REG[lo]}","  jge .Lempty",
                     f"  movq %{REG[lo]}, (%r8)",f"  movq %{REG[hi]}, 8(%r8)",
                     "  movl $1, %eax","  ret"]
    for label,ret in ((".Lbad1",-1),(".Lbad2",-2),(".Lempty",0)):
        code += [label+":", f"  movl ${ret}, %eax" if ret else "  xorl %eax, %eax","  ret"]
    code += [".size clip_axis, .-clip_axis",'.section .note.GNU-stack,"",@progbits']
    return ("\n".join(code)+"\n").encode()


def negative_controls(source):
    mutated={
     "side_effecting_arm":source.replace(b"lo=b0;",b"out[0]=b0;lo=b0;"),
     "potential_trap_operand":source.replace(b"lo=b0;",b"lo=b0/a0;"),
     "changed_signed_width":source.replace(b"b0:i64",b"b0:u64"),
     "moved_write":source.replace(b"    if(hi<=lo){return 0;}",b"").replace(b"    out[1]=hi;",b"    out[1]=hi;\n    if(hi<=lo){return 0;}"),
     "external_call":source.replace(b"hi=b1;",b"hi=other(b1);"),
    }
    result={}
    for label,new in mutated.items():
        require(new!=source,label)
        try:assembly(new,PLAN)
        except ValueError as e:result[label]=str(e)
        else:raise ValueError("missed changed source "+label)
    bad={"failure_precedence":tuple(reversed(PLAN[:2]))+PLAN[2:],
         "wrong_minimum":PLAN[:3]+(("select","max","hi","a1","b1"),)+PLAN[4:],
         "store_before_guard":PLAN[:4]+(("finish","hi","lo"),)}
    for label,plan in bad.items():
        try:assembly(source,plan)
        except ValueError as e:result[label]=str(e)
        else:raise ValueError("missed forged plan "+label)
    return result
