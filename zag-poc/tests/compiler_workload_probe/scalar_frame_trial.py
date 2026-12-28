"""Independent arithmetic and final x86 frame checks for the opt-in pilot."""
import argparse
from hashlib import sha256
from phase_trace import INPUTS
from pathlib import Path
import re
import struct
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SOURCE=HERE/"scalar_frame_control.zag"


def first_frame(path,tmp):
    raw=path.read_bytes()
    assert raw[:5]==b"\x7fELF\x02" and raw[5]==1
    entry,off=struct.unpack_from("<QQ",raw,24)
    size,count=struct.unpack_from("<HH",raw,54)
    chunks=[]
    for i in range(count):
        k,flags,pos,va,_,n,_,_=struct.unpack_from("<II6Q",raw,off+i*size)
        if k==1 and flags&1 and va<=entry<va+n:
            chunks.append(raw[pos+entry-va:pos+n])
    assert len(chunks)==1
    text=tmp/"text.bin"
    text.write_bytes(chunks[0])
    asm=subprocess.check_output(["objdump","-D","-b","binary","-m","i386:x86-64",
                                 "-M","intel","--no-show-raw-insn",text],text=True)
    code=[line.split(":",1)[1].strip() for line in asm.splitlines()
          if re.match(r"^\s*[0-9a-f]+:",line)]
    # spin is the first declared, nonleaf function after the process entry.
    i=next(i for i in range(len(code)-2) if re.fullmatch(r"push\s+rbp",code[i])
           and re.fullmatch(r"mov\s+rbp,rsp",code[i+1]))
    m=re.fullmatch(r"sub\s+rsp,(0x[0-9a-f]+)",code[i+2])
    assert m,code[i:i+4]
    frame=int(m.group(1),16)
    first=i+3
    while re.fullmatch(r"push\s+(rbx|r12|r13|r14|r15)",code[first]):
        first+=1
    saved=8*(first-i-3)
    bound=frame+saved
    assert bound%16==0,(frame,saved)
    seen=[]
    for line in code[first:]:
        if line=="ret":
            break
        assert not re.match(r"^call\b",line),line
        if "[rbp" in line:
            m=re.search(r"\b(QWORD|DWORD|WORD|BYTE) PTR \[rbp-(0x[0-9a-f]+)\]",line)
            assert m,line
            width={"QWORD":8,"DWORD":4,"WORD":2,"BYTE":1}[m.group(1)]
            d=int(m.group(2),16)
            assert width<=d<=bound,(line,bound)
            seen.append(d)
    else:
        raise AssertionError("could not locate return")
    assert seen
    return frame,saved,len(seen),max(seen)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("driver",type=Path)
    p.add_argument("--holdouts",action="store_true")
    a=p.parse_args()
    driver=a.driver.resolve()
    with tempfile.TemporaryDirectory() as t:
        d=Path(t)
        out={}
        for name,flag in (("base",""),("skip","frame-skip"),("bad","frame-skip-reject")):
            dest=d/(name+".elf")
            r=subprocess.run([driver,SOURCE,dest,"owned",flag],cwd=ROOT,capture_output=True,timeout=90)
            if name=="bad":
                assert r.returncode==2 and b"scalar frame pilot refused" in r.stderr and not dest.exists(),r
                print("forced zero-bound refusal before ELF",flush=True)
                continue
            assert r.returncode==0,r
            if name=="skip":
                logs=r.stderr.decode().splitlines()
                assert sorted(x for x in logs if x.startswith("frame-skip:"))==["frame-skip: spin"],logs
                for fn in ("pair","divided","shifted","main"):
                    assert f"frame-legacy: {fn}" in logs,logs
            else:
                assert not r.stderr,r.stderr
            out[name]=dest
            print(name,"encoded frame, saved-register bytes, accesses, deepest",first_frame(dest,d),
                  sha256(dest.read_bytes()).hexdigest(),flush=True)
        for n in range(128):
            expect=[7+sum((1 if i<11 else -1)*(i*3+2) for i in range(n)),
                    n+19,n-4,(n+81)//3,n<<2]
            for name,elf in out.items():
                r=subprocess.run([elf,str(n)],capture_output=True,timeout=5,check=True)
                assert [int(x) for x in r.stdout.splitlines()]==expect,(name,n,r)
        print("128 independent five-result oracle cases per path",flush=True)
        if a.holdouts:
            for name,src in INPUTS.items():
                outs=[]
                for mode in ("","frame-skip"):
                    dest=d/("holdout"+mode+".elf")
                    r=subprocess.run([driver,src,dest,"owned",mode],cwd=ROOT,capture_output=True,timeout=120)
                    assert r.returncode==0,(name,mode,r)
                    outs.append(dest.read_bytes())
                    logs=r.stderr.decode().splitlines()
                    assert all(x.startswith(("frame-skip: ","frame-legacy: ")) for x in logs)
                    if mode:
                        assert logs,(name,mode)
                        print(name,"skip",sum(x.startswith("frame-skip: ") for x in logs),
                              "fallback",sum(x.startswith("frame-legacy: ") for x in logs),flush=True)
                assert outs[0]==outs[1],name
                print(name,"exact ELF",sha256(outs[0]).hexdigest(),flush=True)



if __name__=="__main__":
    main()
