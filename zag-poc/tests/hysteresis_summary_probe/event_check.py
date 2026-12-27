"""Non-sensor holdout: index paragraph/log boundaries outside marked spans."""
import itertools
from pathlib import Path
import random
import tempfile

import aot
from check import execute

# Explicit grammar: . ordinary, [ opens, ] closes, newline emits only outside.
# Markers are literal tokens. This is not a CSV parser or a validity checker.
TOKENS = ".[]\n"
ROWS = [[0,1],[1,1],[0,0],[2,1]]


def scan(text,start):
    inside=bool(start)
    breaks=[]
    for i,c in enumerate(text):
        if c=="[":
            inside=True
        elif c=="]":
            inside=False
        elif c=="\n" and not inside:
            breaks.append(i)
    return 2*len(breaks)+inside,breaks


def payload(observe,width):
    tape=["."]*width
    stream=bytearray()
    expected=bytearray()
    count=0
    def edit(i,c):
        tape[i]=c
        stream.extend(aot.RECORD.pack(1,i,TOKENS.index(c),0))
    def query():
        nonlocal count
        for s in (0,1):
            agg,where=scan(tape,s)
            ranks=(1,len(where),len(where)+1,0) if observe=="rank" else (1,)
            for k in ranks:
                stream.extend(aot.RECORD.pack(2,k,0,s))
                expected.extend(aot.WORD.pack(agg))
                if observe!="aggregate":
                    expected.extend(aot.WORD.pack(where[k-1] if 1<=k<=len(where) else -1))
                count+=1
    query()
    ix=width//2-3
    for word in itertools.product(TOKENS,repeat=6):
        for i,c in enumerate(word,ix):
            edit(i,c)
        query()
    rng=random.Random(3788)
    for i in range(128):
        for _ in range(i%16):
            edit(rng.randrange(width),rng.choice(TOKENS))
        query()
    stream.extend(aot.RECORD.pack(0,0,0,0))
    return bytes(stream),bytes(expected),count


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        znc="./znc"
        checker=aot.build_checker(znc,root)
        count=0
        for observe,prefer,width in (("aggregate","prefer-events",1024),
                                     ("first","prefer-events",65),
                                     ("rank","tree",1024),("rank","replay",65)):
            desc={"width":width,"rows":ROWS,"observe":observe,"prefer":prefer,"event":"explicit"}
            out=root/f"{observe}-{prefer}"
            plan,source=aot.build_contract(znc,checker,desc,out,root)
            assert plan==(0 if prefer=="replay" else 2)
            assert "fn edit_event(" not in source
            commands,body,n=payload(observe,width)
            count+=n
            expected=aot.WORD.pack(plan)+body
            w,rows,flags,p=aot.normalize(desc)
            header=aot.RECORD.pack(len(rows),flags,p,w)+b"".join(aot.PAIR.pack(*r) for r in rows)
            assert execute(checker,header+commands)==expected
            assert execute(out,commands)==expected

        # Domain-independent all-16-rows admission/projection crosscheck, including
        # maps with uncounted changes and counted no-ops on either input state.
        for a,b in itertools.product(range(4),repeat=2):
            table=((0,1),(a,b))
            compact = a in (0,3) and b in (1,2) and (a,b)!=(3,2)
            plan = aot.check_plan(checker,(1,table,4,1))
            assert plan == (1 if compact else 2), (a,b)
            header=aot.RECORD.pack(2,6,1,1)+b"".join(aot.PAIR.pack(*r) for r in table)
            cmds=b"".join(aot.RECORD.pack(*op) for op in (
                (1,0,1,0),(2,1,0,0),(2,1,0,1),(0,0,0,0)))
            expected=(2,a,0 if a>=2 else -1,b,0 if b>=2 else -1)
            assert execute(checker,header+cmds)==b"".join(aot.WORD.pack(x) for x in expected)

        # A counted no-op must invalidate compact, even without toggle or markers.
        # The identical rows are invalid under the default state-change-only mode.
        delim=((0,1),(2,1))
        assert aot.check_plan(checker,(1,delim,4,1))==2
        try:
            aot.check_plan(checker,(1,delim,0,1))
        except ValueError:
            pass
        else:
            raise AssertionError("state-change mode accepted an event without a change")
        try:
            aot.lower((1,delim,4,1),1)
        except ValueError:
            pass
        else:
            raise AssertionError("residual lowerer accepted a false compact proof")
        crafted = aot.RECORD.pack(2,4,1,1)+b"".join(aot.PAIR.pack(*r) for r in delim)
        cmds=b"".join(aot.RECORD.pack(*op) for op in ((1,0,1,0),(2,0,0,0),(0,0,0,0)))
        assert execute(checker,crafted+cmds)==aot.PAIR.pack(2,2)
        kernels, driver=aot.source_parts()
        mutant=root/"same-endpoint.zag"
        mutate="request==1&&not_compact==0"
        assert driver.count(mutate)==1
        mutant.write_text(kernels.split("fn main()",1)[0]+driver.replace(mutate,"request==1&&not_compact<=1"))
        binary=root/"mutant"
        aot.native_build(znc,mutant,binary)
        assert execute(binary,crafted+cmds)==aot.PAIR.pack(1,0)
        print(f"{count} exact span-framing queries in both native routes; 16 atomic pairs; counted-no-op mutant rejected")


if __name__=="__main__":
    main()
