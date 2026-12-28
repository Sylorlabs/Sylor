"""Check packed prefix blocks against serial per-token replay."""
import itertools
from pathlib import Path
import random
import tempfile

import aot
from check import execute

ROWS = [(0,1)]+[(a,b) for a,b in itertools.product(range(4),repeat=2) if (a,b)!=(0,1)]


def truth(tape,start):
    s=start
    hits=[]
    for pos,symbol in enumerate(tape):
        row=ROWS[symbol][s]
        if row>=2:
            hits.append(pos)
        s=row%2
    return 2*len(hits)+s,hits


def trace(width):
    tape=[0]*width
    ops=bytearray()
    expected=bytearray(aot.WORD.pack(3))
    count=0
    def edit(i,symbol):
        tape[i]=symbol
        ops.extend(aot.RECORD.pack(1,i,symbol,0))
    def query():
        nonlocal count
        for s in (0,1):
            val,hits=truth(tape,s)
            for k in (0,1,2,len(hits)//2,len(hits),len(hits)+1,2**63-1):
                ops.extend(aot.RECORD.pack(2,k,0,s))
                expected.extend(aot.PAIR.pack(val,hits[k-1] if 1<=k<=len(hits) else -1))
                count+=1
    query()
    candidates=[(0,1),(2,1),(3,1),(3,2)]
    selected=[ROWS.index(x) for x in candidates]
    if width==129:
        for word in itertools.product(selected,repeat=6):
            for i,symbol in enumerate(word,59):
                edit(i,symbol)
            query()
    for p in sorted({min(width-1,x) for x in (0,62,63,64,65,126,127,128,1022,1023)}):
        for symbol in range(16):
            edit(p,symbol)
            query()
    rng=random.Random(10937+width)
    for cycle in range(64):
        for _ in range(cycle%17):
            edit(rng.randrange(width),rng.randrange(16))
        query()
    for i in range(width):
        edit(i,ROWS.index((2,3)))  # every token emits under either state
    query()
    for i in range(width):
        edit(i,0)
    query()
    ops.extend(aot.RECORD.pack(0,0,0,0))
    return bytes(ops),bytes(expected),count


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);znc="./znc"
        checker=aot.build_checker(znc,root)
        count=0
        for width in (1,17,63,64,65,127,128,129,1023,1024):
            raw={"width":width,"rows":[list(x) for x in ROWS],
                 "observe":"rank","event":"explicit","prefer":"blocks"}
            w,rows,flags,p=aot.normalize(raw)
            header=aot.RECORD.pack(len(rows),flags,p,w)+b"".join(aot.PAIR.pack(*r) for r in rows)
            ops,expected,n=trace(width)
            assert execute(checker,header+ops)==expected, width
            if width in (1,63,64,65,129,1024):
                out=root/f"blocks-{width}"
                plan,src=aot.build_contract(znc,checker,raw,out,root)
                assert plan==3 and "fn block_rank(" in src
                assert "fn checked_plan(" not in src and "fn rebuild(" not in src
                assert execute(out,ops)==expected,width
            count+=n
        kernels,driver=aot.source_parts()
        bad=root/"outgoing-state.zag"
        assert driver.count("let before0:i64=a<<1;")==1
        bad.write_text(kernels.split("fn main()",1)[0]+
                       driver.replace("let before0:i64=a<<1;","let before0:i64=a;"))
        mutant=root/"wrong-selection"
        aot.native_build(znc,bad,mutant)
        rows=((0,1),(3,1))
        inp=aot.RECORD.pack(2,6,3,1)+b"".join(aot.PAIR.pack(*r) for r in rows)
        inp+=b"".join(aot.RECORD.pack(*op) for op in ((1,0,1,0),(2,1,0,0),(0,0,0,0)))
        assert execute(checker,inp)==aot.WORD.pack(3)+aot.PAIR.pack(3,0)
        assert execute(mutant,inp)==aot.WORD.pack(3)+aot.PAIR.pack(1,-1)
        print(f"{count} exact native rank queries; outgoing-state mutant rejected")


if __name__=="__main__":
    main()
