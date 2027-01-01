"""Independent proof/ABI model, NOT actual Sylor emission or runtime timing."""
from fractions import Fraction
from itertools import product
from random import Random
import json, math, subprocess, tempfile, pathlib, hashlib, re

MAX=(1<<63)-1
MIN32=-(1<<31);MAX32=(1<<31)-1
B=10**9
NBOUND=B*(1<<31)+B
rng=Random(0x58a112)
def admitted(coeff,bias,d,n,ok=True):
    return ok and 1<=n<=8 and len(coeff)==8 and 1<=d<=B and abs(bias)<=B and sum(map(abs,coeff))<=B and all(c==0 for c in coeff[n:])

def sext_low32(raw):
    lo=raw & 0xffffffff
    return lo-(1<<32) if lo&(1<<31) else lo

def machine(coeff,bias,d,raw):
    assert admitted(coeff,bias,d,len(raw))
    # Incoming register identities and right-to-left stack layout at entry.
    abi=(7,6,2,1,8,9)
    reg={r:raw[i] for i,r in enumerate(abi[:len(raw)])}
    stack={8+8*(i-6):raw[i] for i in range(6,len(raw))}
    used=[]
    # Independent model of the emitted instruction schedule.
    have=bias!=0
    if have: reg[0]=bias
    max_prefix=abs(bias)
    for i,c in enumerate(coeff[:len(raw)]):
        if not c: continue
        dst=10 if have else 0
        val=reg[abi[i]] if i<6 else stack[8+8*(i-6)]
        reg[dst]=sext_low32(val)
        used.append(i)
        if c==-1:
            if have: reg[0]-=reg[dst]
            else: reg[dst]=-reg[dst]
        else:
            if c!=1: reg[11]=c;reg[dst]*=reg[11]
            if have: reg[0]+=reg[dst]
        have=True
        max_prefix=max(max_prefix,abs(reg[0]))
        assert abs(reg[dst])<=NBOUND and abs(reg[0])<=NBOUND
    if not have: reg[0]=0
    n=reg[0]
    if d!=1:
        # IDIV's quotient truncates toward zero; hardware remainder has
        # numerator's sign. This model intentionally does not use ceil().
        reg[11]=d
        q=(abs(n)//d)*(-1 if n<0 else 1)
        r=n-q*d
        assert -d<r<d and (not r or (r<0)==(n<0))
        reg[0]=q;reg[2]=r
        reg[10]=int(reg[2]>0);reg[0]+=reg[10]
    assert used==[i for i,c in enumerate(coeff[:len(raw)]) if c]
    assert abs(reg[0])<=MAX
    return reg[0],max_prefix
def oracle(coeff,bias,d,args):
    return math.ceil(sum((Fraction(c*x,d) for c,x in zip(coeff,args)),Fraction(bias,d)))

def poison(args): return [(rng.getrandbits(32)<<32)|(a&0xffffffff) for a in args]
def vector(cs):
    return tuple(cs)+(0,)*(8-len(cs))
cases=[([1],0,3),([-1],0,3),([B],B,1),([-B],-B,1),([0],0,1),([0],7,3),
       ([1, -1],-7,11),([2000,1600,1],0,48000),([1,2,-3,4,-5,6],7,13),
       ([0,0,0,0,0,0,1],0,7),([0,0,0,0,0,0,1,-1],0,7),
       ([1,-2,3,-4,5,-6,7,-8],-9,17),([0,-B],B,B)]
observations=0;maximum=0
for cs,b,d in cases:
    for args in product((MIN32,-1,0,1,MAX32) if len(cs)<=4 else (MIN32,0,MAX32), repeat=len(cs)):
        got,peak=machine(vector(cs),b,d,poison(args))
        assert got==oracle(cs,b,d,args),(cs,b,d,args,got)
        maximum=max(maximum,peak);observations+=1
# Random full-width values, every arg count. Random signed coefficient budget
# composed incrementally so |sum of coefficients| cannot mask overflow.
for n in range(1,9):
    for _ in range(1200):
        remain=B;cs=[]
        for i in range(n):
            c=rng.randrange(min(remain,10**7)+1);remain-=c
            cs.append(c*(-1 if rng.randrange(2) else 1))
        if rng.randrange(6)==0: cs[rng.randrange(n)]=0
        b=rng.randint(-B,B);d=rng.choice([1,2,3,7,48000,B,rng.randint(1,B)])
        args=tuple(rng.randint(MIN32,MAX32) for _ in cs)
        got,peak=machine(vector(cs),b,d,poison(args))
        assert got==oracle(cs,b,d,args)
        maximum=max(maximum,peak);observations+=1
# Falsify unsigned remainder/nonzero-increment and off-by-one stack order.
assert oracle([1],0,3,[-4])==-1 and (-4//3)+1 == -1
q=-(4//3);r=-4-q*3
assert q+int(r!=0)!=oracle([1],0,3,[-4])
assert machine(vector([0,0,0,0,0,0,1,-1]),0,7,poison([0]*6+[100,-100]))[0] != oracle([0]*6+[1,-1],0,7,[0]*6+[-100,100])
neg=[(vector([1]),0,0,1,True),(vector([1]),0,-1,1,True),(vector([1]),0,B+1,1,True),
     (vector([B,1]),0,1,2,True),(vector([1]),B+1,1,1,True),(vector([0,1]),0,1,1,True),
     (vector([1]),0,1,0,True),(vector([1]),0,1,9,True),(vector([1]),0,1,1,False)]
assert not any(admitted(*x) for x in neg)
# A reference byte model, externally disassembled for all hardware register
# encodings. This is not running the Sylor encoder or executing these bytes.
reg64=['rax','rcx','rdx','rbx','rsp','rbp','rsi','rdi']+[f'r{i}' for i in range(8,16)]
reg32=['eax','ecx','edx','ebx','esp','ebp','esi','edi']+[f'r{i}d' for i in range(8,16)]
code=b''.join(bytes((0x48+4*(d>=8)+(s>=8),0x63,0xc0+((d&7)<<3)+(s&7))) for d in range(16) for s in range(16))
with tempfile.TemporaryDirectory() as tmp:
    p=pathlib.Path(tmp)/'bytes.bin';p.write_bytes(code)
    dis=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64','-Mintel',str(p)],text=True)
    records=[re.search(r'\bmovsxd\s+(\w+),(\w+)',l) for l in dis.splitlines() if 'movsxd' in l]
    assert len(records)==256
    for i,r in enumerate(records):
        assert r and r.groups()==(reg64[i//16],reg32[i%16]),(i,r.groups() if r else None)
print(json.dumps(dict(status='model and reference instruction decoding only; no native candidate execution',
    observations=observations,denied_proof_cases=len(neg),falsifying_remainder_and_stack_cases=2,
    movsxd_register_encodings=256,reference_byte_sha256=hashlib.sha256(code).hexdigest(),maximum_prefix=maximum,
    permitted_prefix_bound=NBOUND),indent=2))
