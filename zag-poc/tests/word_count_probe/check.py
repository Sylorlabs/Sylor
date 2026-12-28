"""Independent occupancy bitset test for the generic x86 popcount backend."""
import argparse
import csv
import os
from pathlib import Path
import random
import statistics
import struct
import subprocess
import tempfile

SOURCE = """
fn io(fd:i64,addr:i64,n:i64) i64 {
    let p:i64=0;
    while(p!=n){
        let got:i64=_zag_raw_syscall(fd,fd,addr+p,n-p,0,0,0);
        if(got==-4){continue;}
        if(got<=0){return 0;}
        p=p+got;
    }
    return 1;
}
fn now(ts:*i64) i64 {
    if(_zag_raw_syscall(228,1,ts as i64,0,0,0,0)!=0){return -1;}
    return ts[0]*1000000000+ts[1];
}
fn main() i32 {
    let meta:*i64=_zag_malloc(16) as *i64;
    if(meta==null as *i64){return 1;}
    if(io(0,meta as i64,8)==0){return 2;}
    let n:i64=meta[0];
    if(n<1||n>500000){return 3;}
    let words:*i64=_zag_malloc(n*8) as *i64;
    if(words==null as *i64){return 4;}
    if(io(0,words as i64,n*8)==0){return 5;}
    let prior:i64=now(meta);
    let i:i64=0;
    while(i<n){
        words[i]=popcount(words[i]) as i64;
        i=i+1;
    }
    let after:i64=now(meta);
    if(prior<0||after<prior){return 6;}
    meta[0]=after-prior;
    if(io(1,meta as i64,8)==0||io(1,words as i64,n*8)==0){return 7;}
    _zag_free(words);_zag_free(meta);
    return 0;
}
"""
WORD=struct.Struct("<Q")
MASK=2**64-1


def words(case):
    rng=random.Random(23103)
    if case=="edges":
        yield from (0,MASK,0x5555555555555555,0xAAAAAAAAAAAAAAAA)
        for i in range(64):
            yield 1<<i
            yield MASK^(1<<i)
            yield (1<<i)-1
        for n in range(65536):
            yield n<<((n%4)*16)
        for _ in range(16384):
            yield rng.getrandbits(64)
    else:
        for j in range(262144):
            if case=="zero":
                yield 0
                continue
            if case=="low-singleton":
                yield 1
                continue
            if case=="dense":
                yield MASK^(1<<(j%64)) if j%3 else rng.getrandbits(64)
            else:
                yield 0 if j%4 else 1<<(j%64)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("baseline",type=Path)
    p.add_argument("candidate",type=Path)
    p.add_argument("--cpu",type=int,required=True)
    p.add_argument("--csv",type=Path,required=True)
    args=p.parse_args()
    os.sched_setaffinity(0,{args.cpu})
    with tempfile.TemporaryDirectory() as tmp, args.csv.open("w",newline="") as outf:
        root=Path(tmp)
        src=root/"occupancy.zag"
        src.write_text(SOURCE)
        variants={name:root/name for name in ("baseline","candidate")}
        for name,path in variants.items():
            subprocess.run([getattr(args,name).resolve(),src,path,"owned"],check=True)
        writer=csv.writer(outf,lineterminator="\n")
        writer.writerow(("case","round","variant","elapsed_ns"))
        for name in ("edges","sparse","dense","zero","low-singleton"):
            data=list(words(name))
            stream=WORD.pack(len(data))+b"".join(map(WORD.pack,data))
            expected=b"".join(WORD.pack(x.bit_count()) for x in data)
            times={name:[] for name in variants}
            for trial in range(-2,13):
                order=list(variants)
                if trial%2:
                    order.reverse()
                for v in order:
                    run=subprocess.run([variants[v]],input=stream,check=True,capture_output=True,timeout=10)
                    assert run.stdout[8:]==expected,(name,v)
                    t=WORD.unpack_from(run.stdout)[0]
                    if trial>=0:
                        times[v].append(t)
                        writer.writerow((name,trial,v,t))
            paired=statistics.median(a/b for a,b in zip(times["baseline"],times["candidate"]))
            print(name,len(data),{v:statistics.median(ts)/1e6 for v,ts in times.items()},paired,flush=True)


if __name__=="__main__":
    main()
