#!/usr/bin/env python3
"""Independently reconstruct complete ELF bytes and exercise real runnable images."""
import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
from build import HERE,PIN,SEED,ELF,SOURCE,FN,BODY,fixture_source,emitted_body,require,sha

VADDR=0x400000
RDATA=0x4000000
BSS=0x8000000
HDR=232
PAGE=4096
def u32(n):return struct.pack("<I",n)
def template(code,data,entry):
    size=HDR+len(code)
    align=(size+PAGE-1)//PAGE*PAGE
    ident=bytes.fromhex("7f454c4602010100")+bytes(8)
    header=struct.pack("<16sHHIQQQIHHHHHH",ident,2,62,1,VADDR+HDR+entry,64,0,0,64,56,3,0,0,0)
    ph=lambda flags,off,va,fs,ms:struct.pack("<IIQQQQQQ",1,flags,off,va,va,fs,ms,PAGE)
    lead=header+ph(5,0,VADDR,size,size)+ph(4,align,RDATA,len(data),len(data))+ph(6,0,BSS,0,262144)
    require(len(lead)==HDR,len(lead))
    return lead+code+bytes(align-size)+data

def program(n,bytes_to_write,entry=0,status=42):
    # Defined standalone x86-64 sys_write (if needed) then sys_exit.
    # Mov EAX/EDI/ESI/EDX zero-extends all ABI argument registers.
    body=b""
    if bytes_to_write:
        body=b"\xb8"+u32(1)+b"\xbf"+u32(1)+b"\xbe"+u32(RDATA)+b"\xba"+u32(bytes_to_write)+b"\x0f\x05"
    body+=b"\xb8"+u32(60)+b"\xbf"+u32(status)+b"\x0f\x05"
    require(entry+len(body)<=n,(entry,len(body),n))
    return b"\x90"*entry+body+b"\x90"*(n-entry-len(body))

def parse_seed_elf(raw):
    ident,typ,machine,ver,entry,phoff,_,_,eh,phsz,phnum,_,_,_=struct.unpack_from("<16sHHIQQQIHHHHHH",raw)
    require(ident[:7]==bytes.fromhex("7f454c46020101") and typ==2 and machine==62 and ver==1 and
            phoff==eh==64 and phsz==56 and phnum==3,"expected ordinary three program sections")
    a=struct.unpack_from("<IIQQQQQQ",raw,64)
    b=struct.unpack_from("<IIQQQQQQ",raw,120)
    require(a[:4]==(1,5,0,VADDR) and b[:2]==(1,4) and b[3]==RDATA,"unexpected ordinary placement")
    return raw[HDR:a[5]],raw[b[2]:b[2]+b[5]],entry-VADDR-HDR

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("repo",type=Path);ap.add_argument("work",type=Path)
    ap.add_argument("--cpu",type=int,default=8)
    a=ap.parse_args();repo=a.repo.resolve();work=a.work.resolve()
    os.sched_setaffinity(0,{a.cpu})
    build=json.loads((work/"build.json").read_bytes())
    seed=repo/"znc"
    require(subprocess.check_output(["git","-C",repo,"rev-parse","HEAD"],text=True).strip()==PIN and
            sha(seed.read_bytes())==SEED,"wrong seed")
    provider=(work/SOURCE).read_bytes()
    require(sha(provider)==ELF==sha((repo/SOURCE).read_bytes()) and
            (work/"selfhost/native/ec_seam.syl").read_bytes()==fixture_source(provider),"source drift")
    require(sha((work/"ec-witness").read_bytes())==build["witness_elf_sha256"] and
            sha((work/"ec-seam").read_bytes())==build["seam_elf_sha256"],"binary drift")
    def wit(file):
        return subprocess.run([str(work/"ec-witness"),file,"selfhost/native"],cwd=work,
                              capture_output=True,timeout=8)
    z=wit(SOURCE)
    require((z.returncode,z.stdout,z.stderr)==(0,b"ast-site",b""),z)
    decl=provider.decode()
    start=decl.index(FN);end=decl.index("\n// Like write_elf_exec_data",start)
    owned=decl[start:end]
    require(owned.count(BODY)==1,"ambiguous AST mutation anchor")
    def alter(replacement):
        return decl[:start]+owned.replace(BODY,replacement)+decl[end:]
    transforms={
      "step-two":alter(BODY.replace("i + 1","i + 2")),
      "changed-counter-limit":alter(BODY.replace("i < n","i <= n")),
      "wrong-source":alter(BODY.replace("get[u8](text, i)","get[u8](data, i)")),
      "wrong-width":alter(BODY.replace("get[u8]","get[i32]")),
      "observation":alter(BODY.replace("        i = i + 1;","        _zag_print(\"x\");\n        i = i + 1;")),
      "renamed-owner":decl.replace(FN,FN.replace("build_elf_exec_data","changed_elf_writer")),
      "same-site-different-callee-body":decl.replace("push[u8](buf, (b % 256) as u8)","push[u8](buf, 0 as u8)"),
      "same-site-altered-capacity":decl.replace("make[u8](192 + text.len","make[u8](232 + text.len"),
    }
    guard_name="selfhost/native/ec_mutation.syl"
    witness_mutations={}
    for key,variant in transforms.items():
        require(variant!=decl,("mutation did nothing",key))
        (work/guard_name).write_text(variant)
        q=wit(guard_name)
        accept=key.startswith("same-site")
        want=(0,b"ast-site",b"") if accept else (3,b"",b"")
        require((q.returncode,q.stdout,q.stderr)==want,(key,q.returncode,q.stdout,q.stderr))
        try:emitted_body(variant.encode())
        except RuntimeError:pass
        else:raise RuntimeError(("mutated closure generated",key))
        witness_mutations[key]={"ast_site_accepted":accept,"closed_provider_generated":False}
    seam=work/"ec-seam"
    g=subprocess.run([str(seam),"x","x","0","-","x","guards"],cwd=work,
                     capture_output=True,timeout=5)
    require((g.returncode,g.stdout,g.stderr)==(0,b"guards-pass",b""),g)

    demo=b'@import("../std/rt.syl")\nfn main()i32 { _zag_print("ordinary Sylor data witness\\n"); return 37; }\n'
    (work/"tests").mkdir(exist_ok=True);(work/"tests/ordinary.syl").write_bytes(demo)
    demos=["tests/ordinary.syl","--strict","--no-zagd","--no-analyze","--no-foreground-cache","-o","ordinary-elf"]
    d=subprocess.run([str(seed),*demos],cwd=work,capture_output=True,timeout=25)
    require(d.returncode==0 and not d.stderr,(d.returncode,d.stdout,d.stderr))
    ordinary=(work/"ordinary-elf").read_bytes()
    ct,cd,ce=parse_seed_elf(ordinary)
    fixture=[
      ("3864-zero-data",3864,0,0,0,True),
      ("3864-one-short",3864,39,0,39,True),
      ("3864-exact-text-fit",3864,40,0,40,True),
      ("3864-one-extra",3864,41,0,41,True),
      ("3863-one-short",3863,38,0,38,True),
      ("3863-exact-text-fit",3863,39,0,39,True),
      ("3865-next-page",3865,0,0,0,True),
      ("7960-second-boundary",7960,0,0,0,True),
      ("7960-second-exact",7960,40,5,40,True),
      ("large-nonzero-entry",65537,601,7,601,True),
      ("small-text",34,7,0,7,True),
      ("one-byte-structural",1,7,0,0,False),
      ("empty-text",0,123,0,0,False),
    ]
    results={};runs=0
    def compare(label,code,data,entry,run,outcome=None):
        nonlocal runs
        (work/"text.raw").write_bytes(code);(work/"data.raw").write_bytes(data)
        tlen=len(code);dlen=len(data);need=HDR+tlen
        pad=(-need)%PAGE
        initial=192+tlen+pad+dlen
        pre=initial-HDR
        detached=2 if tlen==0 else int(tlen<=pre)
        resolved=initial if detached else 2*initial
        want=template(code,data,entry)
        base_cap=2*initial  # writer still reserves exactly 40 fewer than entire final image
        for mode in ("stock","bulk"):
            target=f"{mode}.elf"
            command=[str(seam),"text.raw","data.raw",str(entry),"-",target,mode]
            r=subprocess.run(command,cwd=work,capture_output=True,timeout=12)
            expected=(len(want),base_cap) if mode=="stock" else (HDR,pre,tlen,detached,resolved,HDR+tlen,len(want),base_cap)
            require((r.returncode,r.stdout,r.stderr)==(0,("|".join(map(str,expected))+"|").encode(),b""),
                    (label,mode,r.returncode,r.stdout,r.stderr,expected))
            emitted=work/target
            require(emitted.read_bytes()==want and os.access(emitted,os.X_OK),(label,mode,"whole file drift"))
            if run:
                q=subprocess.run([str(emitted)],cwd=work,capture_output=True,timeout=5)
                require((q.returncode,q.stdout,q.stderr)==(*outcome,b""),(label,mode,q.returncode,q.stdout,q.stderr,outcome))
                runs+=1
        results[label]={"text_bytes":tlen,"data_bytes":dlen,"entry_offset":entry,"pad":pad,
                        "before_text_len":HDR,"before_text_spare":pre,"text_span_decision":detached,
                        "text_step_final_len":HDR+tlen,"text_step_capacity":resolved,
                        "file_sha256":sha(want),"final_capacity":base_cap,
                        "runtime_exit":outcome[0] if run else None,
                        "stdout_sha256":sha(outcome[1]) if run else None}
    for label,n,d,i,count,run in fixture:
        data=bytes((j*31+7)%251 for j in range(d))
        text=program(n,count,i) if run else b"\x90"*n
        compare(label,text,data,i,run,(42,data[:count]))
    compare("ordinary-seed-program",ct,cd,ce,True,(37,b"ordinary Sylor data witness\n"))
    print(json.dumps({"build":build,"independent_ELF_file_comparisons":2*len(results),
          "runnable_output_executions":runs,"AST_site_mutations":witness_mutations,
          "pure_geometry_controls":14,"cases":results,
          "ordinary_input":{"seed_elf_sha256":sha(ordinary),"source_sha256":sha(demo),
               "compile_arguments":demos,"original_file_matches_writer":ordinary==template(ct,cd,ce)}},
          sort_keys=True,indent=2))
if __name__=="__main__":main()
