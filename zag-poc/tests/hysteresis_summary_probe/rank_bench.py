"""Paired bench of the same ranked replay, tree and word-block in each language."""
import argparse
import csv
import itertools
import os
from pathlib import Path
import random
import statistics
import subprocess
import tempfile

import aot
import bench
from block_check import ROWS as ALL_ROWS, truth as full_truth
from event_check import ROWS as FRAME_ROWS, scan

# query record (-1, 2*rank+start); result (packed aggregate, selected index).
METHODS=("replay","tree","blocks")
CASES=("read-heavy","mixed","edit-burst","dense-rank")
ZAG_RANK = (bench.ZAG.replace("nq*8","nq*16").replace("while(j<nq)","while(j<nq*2)")
            .replace("val<0||val>1","val<0")
            .replace("            @QUERY@", "            let state:i64=val&1;let rank:i64=val/2;\n            @QUERY@")
            .replace("idx>=1024","idx>=1024||val<0||val>=@ALPHABET@"))
CPP_RANK = (bench.CPP.replace("nq*8","nq*16").replace("output(nq)","output(nq*2)")
            .replace("val<0||val>1","val<0")
            .replace("            @QUERY@", "            const Word state=val&1,rank=val/2;\n            @QUERY@")
            .replace("idx>=1024","idx>=1024||val<0||val>=@ALPHABET@"))
ZINIT=dict(bench.ZAG_INIT,blocks="block_init(memory);")
ZEDIT=dict(bench.ZAG_EDIT,blocks="block_update(memory,idx,row_at(val,0),row_at(val,1));")
ZEDIT["tree"]=(ZEDIT["tree"].replace("transfer(val,","row_at(val,"))
ZQUERY={
    "replay":"""let s:i64=state;let count:i64=0;let where:i64=-1;let j:i64=0;
        while(j<1024){
            let row:i64=row_at(memory[j],s);let c:i64=row/2;
            if(c!=0&&count+c==rank){where=j;}
            count=count+c;s=row&1;j=j+1;
        }
        output[2*q]=2*count+s;output[2*q+1]=where;""",
    "tree":"""let root:i64=memory[2+state];
        output[2*q]=root; output[2*q+1]=ranked_change(memory,state,rank,root);""",
    "blocks":"""let root:i64=memory[98+state];
        output[2*q]=root; output[2*q+1]=block_rank(memory,state,rank,root);""",
}
ZINIT["replay"]=ZINIT["replay"].replace("=50","=0")
CINIT=dict(bench.CPP_INIT,blocks="auto* m=new Blocks;")
CINIT["replay"]=CINIT["replay"].replace("fill(50)","fill(0)")
CEDIT=dict(bench.CPP_EDIT,blocks="m->edit(idx,row_at(val,0),row_at(val,1));")
CEDIT["tree"]=CEDIT["tree"].replace("step(val,","row_at(val,").replace(
    "const Summary leaf{a+2*(a!=0),b+2*(b!=1)};","const Summary leaf{a,b};")
CQUERY={
    "replay":"""Word s=state,count=0,where=-1;
        for(Word j=0;j<1024;++j){
            const Word row=row_at((*m)[j],s), c=row/2;
            if(c!=0&&count+c==rank) where=j;
            count+=c;s=row&1;
        }
        output[2*q]=2*count+s;output[2*q+1]=where;""",
    "tree":"""const Word root=(*m)[1][state];
        output[2*q]=root; output[2*q+1]=rank_tree(*m,state,rank,root);""",
    "blocks":"""const Word root=m->tree[1][state];
        output[2*q]=root; output[2*q+1]=m->rank(state,rank,root);""",
}


def trace(case, label, size):
    rng=random.Random(89933 if label=="framing" else 529062)
    state=[0]*1024
    data, expected=bytearray(),bytearray()
    count=4 if label=="framing" else 16
    for i in range(size):
        query = ((case=="read-heavy" and i%16!=0) or
                 (case=="mixed" and i%2!=0) or
                 (case=="edit-burst" and i%1024==1023) or
                 (case=="dense-rank" and i>=1024))
        if not query:
            idx=i if case=="dense-rank" else rng.randrange(1024)
            # Event-dense mask: outside delimiters, or a map that counts in both states.
            symbol=(3 if label=="framing" else ALL_ROWS.index((2,3))) if case=="dense-rank" else rng.randrange(count)
            state[idx]=symbol
            data.extend(aot.PAIR.pack(idx,symbol))
        else:
            start=rng.randrange(2)
            if label=="framing":
                aggregate,hits=scan([".[]\n"[i] for i in state],start)
            else:
                aggregate,hits=full_truth(state,start)
            k=(1,max(1,len(hits)//2),len(hits),len(hits)+1)[i%4]
            expected.extend(aot.PAIR.pack(aggregate,hits[k-1] if 1<=k<=len(hits) else -1))
            data.extend(aot.PAIR.pack(-1,2*k+start))
    return aot.PAIR.pack(size,len(expected)//16)+data,bytes(expected)


def source(method,rows,cpp):
    kernels,checker=aot.source_parts()
    if cpp:
        base=(aot.HERE/"reference.cpp").read_text().split("int main()",1)[0]
        row="".join("if(x==%d)return s==0?%d:%d;"%(i,v[0],v[1]) for i,v in enumerate(rows))
        return (base + '#include "rank_reference.hpp"\n' +
                f"static Word row_at(Word x,Word s){{{row}return -1;}}\n" +
                bench.render(CPP_RANK,CINIT[method],CEDIT[method],CQUERY[method])
                .replace("@ALPHABET@",str(len(rows))))
    base=aot.between(kernels,"fn exact_io(","fn main()")+aot.lookup(rows)
    if method=="tree":
        base+=aot.between(kernels,"fn join(","fn transfer(")
        base+=aot.between(checker,"fn ranked_change(","// begin word-block candidate")
    elif method=="blocks":
        base+=aot.between(kernels,"fn join(","fn rebuild(")
        base+=aot.between(checker,"// begin word-block candidate","// end word-block candidate")
    size={"replay":8192,"tree":32768,"blocks":1280}[method]
    code=bench.render(ZAG_RANK,ZINIT[method],ZEDIT[method],ZQUERY[method])
    return base+code.replace("@BYTES@",str(size)).replace("@ALPHABET@",str(len(rows)))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cpu",type=int,required=True)
    parser.add_argument("--pairs",type=int,default=13)
    parser.add_argument("--size",type=int,default=8192)
    parser.add_argument("--csv",type=Path,required=True)
    parser.add_argument("--cpp-arch",default="native")
    parser.add_argument("--with-zag-native",action="store_true")
    parser.add_argument("--keep-build",type=Path)
    parser.add_argument("--focused-baseline",type=Path)
    parser.add_argument("--focused-candidate",type=Path)
    arg=parser.parse_args()
    if arg.size<2048 or arg.size%1024 or arg.pairs<3:
        parser.error("size must be a multiple of 1024 and >=2048; pairs >=3")
    focused={}
    if arg.focused_baseline or arg.focused_candidate:
        if not (arg.focused_baseline and arg.focused_candidate) or arg.with_zag_native:
            parser.error("supply both focused drivers without --with-zag-native")
        focused={"focus-base":arg.focused_baseline.resolve(),"focus-new":arg.focused_candidate.resolve()}
    os.sched_setaffinity(0,{arg.cpu})
    rng=random.Random(6237)
    with tempfile.TemporaryDirectory() as tmp, arg.csv.open("w",newline="") as csvfile:
        writer=csv.writer(csvfile,lineterminator="\n")
        writer.writerow(("table","case","round","language","method","init_ns","work_ns"))
        for label,rows in (("framing",FRAME_ROWS),("holdout",ALL_ROWS)):
            root=Path(tmp) if arg.keep_build is None else arg.keep_build
            root.mkdir(parents=True,exist_ok=True)
            variants=("zag","cpp","zag-native") if arg.with_zag_native else ("zag","cpp")
            if focused:
                variants=(*focused,"cpp")
            builds={}
            for method,lang in itertools.product(METHODS,variants):
                path=root/f"{label}-{method}-{lang}"
                src=path.with_suffix(".cpp" if lang=="cpp" else ".zag")
                src.write_text(source(method,rows,lang=="cpp"))
                if lang=="cpp":
                    cmd=["g++","-std=c++20","-O3",f"-march={arg.cpp_arch}",
                         "-Wall","-Wextra","-Werror","-Wno-unused-function","-I",aot.HERE,src,"-o",path]
                elif lang in focused:
                    cmd=[focused[lang],src,path,"owned"]
                else:
                    cmd=["./znc","--analyze-strict","--no-foreground-cache","--no-zagd",
                         *(["--cpu=native"] if lang=="zag-native" else []),src,"-o",path]
                subprocess.run(cmd,check=True)
                builds[lang,method]=path
            if focused:
                for method in METHODS:
                    old=builds["focus-base",method].read_bytes()
                    new=builds["focus-new",method].read_bytes()
                    assert (old!=new)==(method=="blocks"), (label,method)
            for case in CASES:
                data,expected=trace(case,label,arg.size)
                all_times={k:[] for k in builds}
                for trial in range(-2,arg.pairs):
                    order=list(builds)
                    rng.shuffle(order)
                    for lang,method in order:
                        proc=subprocess.run([builds[lang,method]],input=data,capture_output=True,
                                            check=True,timeout=15)
                        assert proc.stdout[16:]==expected,(label,case,lang,method)
                        init,work=aot.PAIR.unpack_from(proc.stdout)
                        if trial>=0:
                            writer.writerow((label,case,trial,lang,method,init,work))
                            all_times[lang,method].append(init+work)
                print(label,case,len(expected)//16,{"/".join(k):round(statistics.median(v)/1e6,4)
                                                    for k,v in all_times.items()},flush=True)


if __name__=="__main__":
    main()
