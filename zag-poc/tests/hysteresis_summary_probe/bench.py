"""Phase timing: each executable maintains exactly one representation."""
import argparse
import csv
import os
from pathlib import Path
import random
import statistics
import struct
import subprocess
import tempfile

from check import HERE, oracle

N = 1024
OP = struct.Struct("<2q")
WORD = struct.Struct("<q")
PHASES = struct.Struct("<2q")
METHODS = ("replay", "tree", "event")
ZAG_INIT = {
    "replay": "while(j<1024){memory[j]=50;j=j+1;}",
    "tree": ("while(j<1024){memory[(1024+j)*2]=0;memory[(1024+j)*2+1]=1;j=j+1;}"
             "j=1023;while(j>0){rebuild(memory,j);j=j-1;}"),
    "event": "while(j<34){memory[j]=0;j=j+1;}",
}
ZAG_EDIT = {
    "replay": "memory[idx]=val;",
    "tree": """
        let node:i64=1024+idx;
        let a:i64=transfer(val,0);
        let b:i64=transfer(val,1);
        if(memory[node*2]!=a||memory[node*2+1]!=b){
            memory[node*2]=a;memory[node*2+1]=b;
            node=node/2; while(node>0){rebuild(memory,node);node=node/2;}
        }""",
    "event": "edit_event(memory,idx,class_of(val));",
}
ZAG_QUERY = {
    "replay": """
        let j:i64=0; let s:i64=val; let c:i64=0;
        while(j<1024){
            let next:i64=step(memory[j],s);
            if(s!=next){c=c+1;}s=next;j=j+1;
        }
        output[q]=c*2+s;""",
    "tree": "output[q]=memory[2+val];",
    "event": "output[q]=query_event(memory,val);",
}
ZAG = """
fn tick(ts:*i64) i64 {
    if(_zag_raw_syscall(228,1,ts as i64,0,0,0,0)!=0){return -1;}
    return ts[0]*1000000000+ts[1];
}
fn main() i32 {
    let header:*i64=_zag_malloc(16) as *i64;
    if(header==null as *i64){return 10;}
    if(exact_io(0,header as i64,16)==0){return 11;}
    let n:i64=header[0];let nq:i64=header[1];
    if(n<=0||n>1000000||nq<=0||nq>n){return 12;}
    let ops:*i64=_zag_malloc(n*16) as *i64;
    let output:*i64=_zag_malloc(nq*8) as *i64;
    let ts:*i64=_zag_malloc(16) as *i64;
    if(ops==null as *i64||output==null as *i64||ts==null as *i64){return 13;}
    if(exact_io(0,ops as i64,n*16)==0){return 14;}
    let j:i64=0;
    while(j<nq){output[j]=0;j=j+1;}
    let start:i64=tick(ts);
    let memory:*i64=_zag_malloc(@BYTES@) as *i64;
    if(memory==null as *i64){return 15;}
    j=0;
    @INIT@
    let ready:i64=tick(ts);
    let i:i64=0;let q:i64=0;
    while(i<n){
        let idx:i64=ops[2*i];
        let val:i64=ops[2*i+1];
        if(idx==-1){
            if(q>=nq||val<0||val>1){return 16;}
            @QUERY@
            q=q+1;
        }else{
            if(idx<0||idx>=1024){return 17;}
            @EDIT@
        }
        i=i+1;
    }
    let end:i64=tick(ts);
    if(q!=nq||start<0||ready<start||end<ready){return 18;}
    header[0]=ready-start;
    header[1]=end-ready;
    if(exact_io(1,header as i64,16)==0||exact_io(1,output as i64,nq*8)==0){return 19;}
    _zag_free(memory);_zag_free(ts);_zag_free(output);_zag_free(ops);_zag_free(header);
    return 0;
}
"""
CPP_INIT = {
    "replay": "auto* m = new std::array<Word,N>; m->fill(50);",
    "tree": """auto* m = new std::array<Summary,2*N>;
        for(Word i=N;i<2*N;++i)(*m)[i]={0,1};
        for(Word i=N-1;i>0;--i)(*m)[i]=compose((*m)[i*2],(*m)[i*2+1]);""",
    "event": "auto* m = new EventBits;",
}
CPP_EDIT = {
    "replay": "(*m)[idx]=val;",
    "tree": """Word node=N+idx;const Word a=step(val,0),b=step(val,1);
        const Summary leaf{a+2*(a!=0),b+2*(b!=1)};
        if((*m)[node]!=leaf){
            (*m)[node]=leaf;
            for(node/=2;node>0;node/=2)(*m)[node]=compose((*m)[2*node],(*m)[2*node+1]);
        }""",
    "event": "m->edit(static_cast<unsigned>(idx),EventBits::class_of(val));",
}
CPP_QUERY = {
    "replay": """Word s=val,c=0;for(Word x:*m){const Word next=step(x,s);c+=(s!=next);s=next;}
        output[q]=2*c+s;""",
    "tree": "output[q]=(*m)[1][val];",
    "event": "output[q]=m->query(static_cast<int>(val));",
}
CPP = """
#include <time.h>
#include <sys/syscall.h>
#include <vector>
static Word tick(){
    timespec ts{};
    if(syscall(SYS_clock_gettime,CLOCK_MONOTONIC,&ts)!=0)return -1;
    return ts.tv_sec*1000000000LL+ts.tv_nsec;
}
int main(){
    Word header[2];
    if(!exact_io(0,header,16))return 11;
    const Word n=header[0],nq=header[1];
    if(n<=0||n>1000000||nq<=0||nq>n)return 12;
    std::vector<Word> ops(n*2),output(nq);
    if(!exact_io(0,ops.data(),n*16))return 14;
    const Word start=tick();
    @INIT@
    const Word ready=tick();
    Word q=0;
    for(Word i=0;i<n;++i){
        const Word idx=ops[2*i],val=ops[2*i+1];
        if(idx==-1){
            if(q>=nq||val<0||val>1)return 16;
            @QUERY@
            ++q;
        }else{
            if(idx<0||idx>=1024)return 17;
            @EDIT@
        }
    }
    const Word end=tick();
    if(q!=nq||start<0||ready<start||end<ready)return 18;
    header[0]=ready-start;
    header[1]=end-ready;
    if(!exact_io(1,header,16)||!exact_io(1,output.data(),nq*8))return 19;
    delete m;
    return 0;
}
"""


def trace(case, size):
    rnd = random.Random(72189)
    state = [50] * N
    ops, results = bytearray(), bytearray()
    def edit(i, x):
        state[i] = x
        ops.extend(OP.pack(i, x))
    def query(s):
        ops.extend(OP.pack(-1, s))
        results.extend(WORD.pack(oracle(state, s)))

    for i in range(size):
        if case == "read-heavy":
            if i % 16 == 0:
                edit(rnd.randrange(N), rnd.choice((30,50,70)))
            else:
                query(i&1)
        elif case == "mixed":
            if i % 2:
                query((i//2)&1)
            else:
                edit(rnd.randrange(N), rnd.choice((30,50,70)))
        elif case == "edit-burst":
            if i % 1024 == 1023:
                query((i//1024)&1)
            else:
                edit(rnd.randrange(N), rnd.choice((30,50,70)))
        elif case == "same-class":
            if i % 64 == 63:
                query((i//64)&1)
            else:
                edit(rnd.randrange(N), rnd.choice((31,50,69)))
        else:
            raise ValueError(case)
    return OP.pack(len(ops)//OP.size,len(results)//WORD.size)+ops, bytes(results)


def render(body, init, edit, query):
    return body.replace("@INIT@",init).replace("@EDIT@",edit).replace("@QUERY@",query)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--znc",default="./znc")
    p.add_argument("--size",type=int,default=12288)
    p.add_argument("--pairs",type=int,default=13)
    p.add_argument("--cpu",type=int,required=True)
    p.add_argument("--csv",type=Path,required=True)
    p.add_argument("--with-zag-native",action="store_true")
    p.add_argument("--cpp-arch",default="native")
    a = p.parse_args()
    if a.size<1024 or a.size%1024 or a.pairs<3:
        p.error("size must be a positive multiple of 1024 and pairs must be at least 3")
    os.sched_setaffinity(0,{a.cpu})
    rng=random.Random(714)
    cases=("read-heavy","mixed","edit-burst","same-class")
    with tempfile.TemporaryDirectory() as t, a.csv.open("w",newline="") as outfile:
        root=Path(t)
        builds={}
        writer=csv.writer(outfile,lineterminator="\n")
        writer.writerow(("case","round","language","method","init_ns","work_ns"))
        for method, scratch in zip(METHODS,(8192,32768,272),strict=True):
            variants=[("zag","zag"),("cpp","cpp")]
            if a.with_zag_native:
                variants.append(("zag-native","zag"))
            for lang, ext in variants:
                src=root/f"{method}-{lang}.{ext}"
                dest=src.with_suffix("")
                builds[lang,method]=dest
                if ext=="zag":
                    base=(HERE/"native.zag").read_text().split("fn main()",1)[0]
                    code=render(ZAG,ZAG_INIT[method],ZAG_EDIT[method],ZAG_QUERY[method])
                    src.write_text(base+code.replace("@BYTES@",str(scratch)))
                    cmd=[a.znc,"--analyze-strict","--no-foreground-cache","--no-zagd",
                         *(["--cpu=native"] if lang=="zag-native" else []),src,"-o",dest]
                else:
                    base=(HERE/"reference.cpp").read_text().split("int main()",1)[0]
                    code=render(CPP,CPP_INIT[method],CPP_EDIT[method],CPP_QUERY[method])
                    src.write_text(base+code)
                    cmd=["g++","-std=c++20","-O3",f"-march={a.cpp_arch}",
                         "-Wall","-Wextra","-Werror","-Wno-unused-function","-I",HERE,src,"-o",dest]
                subprocess.run(cmd,check=True)
        for case in cases:
            data, expected=trace(case,a.size)
            times={k:[] for k in builds}
            for trial in range(-2,a.pairs):
                order=list(builds)
                rng.shuffle(order)
                for lang,method in order:
                    result=subprocess.run([builds[lang,method]],input=data,capture_output=True,
                                          check=True,timeout=10).stdout
                    assert result[PHASES.size:]==expected, (case,lang,method)
                    init,work=PHASES.unpack_from(result)
                    if trial>=0:
                        writer.writerow((case,trial,lang,method,init,work))
                        times[lang,method].append(init+work)
            print(case, len(expected)//WORD.size, {"/".join(k): round(statistics.median(v)/1e6,4)
                                                  for k,v in times.items()},flush=True)


if __name__=="__main__":
    main()
