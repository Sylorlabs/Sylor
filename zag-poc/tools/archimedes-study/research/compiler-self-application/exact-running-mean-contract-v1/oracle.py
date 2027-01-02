"""Independent source-only Fraction oracle and compact correctness matrix.
No subprocesses. Invocation: python3 oracle.py list | args CASE MODE | expected CASE.
"""
from fractions import Fraction
import json
import sys

# Arguments after mode: n, nx, nb, cap, witness, pattern, xrow, xkind, brow, bkind.
def case(n, *, nx=None, nb=None, cap=None, w=0, p=4, xr=0, xk=1, br=0, bk=1):
    return [n,n if nx is None else nx,n if nb is None else nb,n if cap is None else cap,
            w,p,xr,xk,br,bk]

CASES = {
    "empty": case(0),
    "negative-n": case(-1,nx=0,nb=0,cap=0),
    "too-big-n": case(65537,nx=0,nb=0,cap=0),
    "preflight-order": case(-1,nx=3,nb=2,cap=1,w=3),
    "empty-shape-refused": case(0,nx=1),
    "wrong-x-len": case(3,nx=2,nb=1,cap=0),
    "wrong-b-len": case(3,nb=2,cap=1),
    "wrong-output-cap": case(3,cap=2,w=3),
    "wrong-witness-mode": case(3,w=3),
    "hand-six": case(6,w=2,p=0),
    "single-positive-tie": case(1,w=1,p=1),
    "single-negative-tie": case(1,w=1,p=2),
    "zero-after-cancellation": case(2,w=2,p=3),
    "third": case(3,w=2,p=6),
    "fifth": case(5,w=2,p=6),
    "seventh": case(7,w=2,p=6),
    "zero-threshold-signs": case(31,w=1,p=5),
    "mixed-final": case(31,p=4),
    "mixed-named-witnesses": case(31,w=1,p=4),
    "mixed-every-witness": case(31,w=2,p=4),
    "max-positive": case(65536,p=1),
    "max-negative": case(65536,p=2),
    "max-alternating": case(65536,p=3),
    "max-mixed": case(65536,w=1,p=4),
    "max-every-witness": case(65536,w=2,p=4),
    "min-x-first": case(6,w=2,p=0,xr=1,xk=3,br=1,bk=4),
    "max-x": case(6,w=2,p=0,xr=4,xk=4),
    "x-plus-one": case(6,w=2,p=0,xr=4,xk=1),
    "x-minus-one": case(6,w=2,p=0,xr=4,xk=2),
    "b-plus-one": case(6,w=1,p=0,br=4,bk=1),
    "b-minus-one": case(6,w=1,p=0,br=4,bk=2),
    "min-b": case(6,w=2,p=0,br=3,bk=3),
    "max-b": case(6,w=2,p=0,br=3,bk=4),
    "x-before-b-at-same-row": case(6,w=2,p=0,xr=3,xk=2,br=3,bk=1),
    "earlier-b-before-later-x": case(6,w=2,p=0,xr=5,xk=1,br=3,bk=2),
    "last-row-refusal": case(7,w=1,p=6,br=7,bk=4),
}
def reading(i,p):
    if p==0:return (1,0,0,-2,6,0)[i%6]
    if p==1:return 1000000
    if p==2:return -1000000
    if p==3:return (1000000,-1000000)[i%2]
    if p==4:return (i*7919+i*i*17)%2000001-1000000
    return int(p==6 and i==0)
def threshold(i,p):
    if p==0:return (7,3,2,-2,7,6)[i%6]
    if p==1:return 7000000-i%2
    if p==2:return -7000000+i%2
    if p==3:return 0
    if p==4:return (i*104729+i*i*31)%14000001-7000000
    if p==6:return 2
    return i%3-1
def invalid(bound,kind):
    return (bound+1,-bound-1,-2**63,2**63-1)[kind-1]

def expected(args):
    n,nx,nb,cap,w,p,xr,xk,br,bk=args
    x=[invalid(1000000,xk) if j+1==xr else reading(j,p) for j in range(nx)]
    b=[invalid(7000000,bk) if j+1==br else threshold(j,p) for j in range(nb)]
    slots=[[-1,0,0] for _ in range(cap)]
    status,reason,row,done,read_x,read_b,has_mean,num,den=2,0,0,0,0,0,0,0,0
    checks=((0<=n<=65536,1),(nx==n,2),(nb==n,3),(cap==n,4),(0<=w<=2,5))
    for valid,code in checks:
        if not valid:
            reason=code
            break
    else:
        if n==0:
            status=1
        else:
            mean=Fraction(0,1)
            for i in range(n):
                k=i+1
                xv=x[i]; read_x+=1
                if not -1000000<=xv<=1000000:
                    reason,row=6,k
                    break
                bv=b[i]; read_b+=1
                if not -7000000<=bv<=7000000:
                    reason,row=7,k
                    break
                # Unbounded independent exact recurrence; not state elimination.
                mean=((k-1)*mean+xv)/k
                slots[i][0]=int(mean<=Fraction(bv,7))
                if w==2 or (w==1 and k in (1,3,7,n)):
                    slots[i][1:]=[mean.numerator,mean.denominator]
                done=k
            else:
                status=0
                has_mean,num,den=1,mean.numerator,mean.denominator
    header=[status,reason,row,done,read_x,read_b,has_mean,num,den,cap]
    return "\n".join(map(str,header+[v for slot in slots for v in slot]))+"\n"

if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="list":
        print(json.dumps(CASES,separators=(",",":")))
    elif len(sys.argv)==4 and sys.argv[1]=="args" and sys.argv[3] in ("0","1"):
        print(" ".join([sys.argv[3],*map(str,CASES[sys.argv[2]])]))
    elif len(sys.argv)==3 and sys.argv[1]=="expected":
        sys.stdout.write(expected(CASES[sys.argv[2]]))
    else:
        raise SystemExit(2)
