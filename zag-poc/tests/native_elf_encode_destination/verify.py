from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

native=Path(sys.argv[1]).resolve()
base=0x400000
header=232
def check_length(b,n):
    assert b[:7]==bytes.fromhex('7f454c46020101')
    entry,phoff=struct.unpack_from('<QQ',b,24);assert entry==base+header+1 and phoff==64
    code=struct.unpack_from('<IIQQQQQQ',b,64);data=struct.unpack_from('<IIQQQQQQ',b,120)
    assert code[5]==header+n and code[4]==base
    assert data[2]==(header+n+4095)//4096*4096 and data[5]==5
    assert b[header+n:data[2]]==bytes(data[2]-header-n) and b[data[2]:]==b'\x2a\x00\xff\x81\x60'
def inspect(file,n):
    output=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64',
        '--adjust-vma='+str(base),'--start-address='+str(base+header),
        '--stop-address='+str(base+header+n),str(file)],text=True)
    relative=[]
    for line in output.splitlines():
        m=re.match(r'\s*([0-9a-f]+):\s+((?:[0-9a-f][0-9a-f] )+)\s+',line)
        if not m:continue
        at=int(m[1],16)-base-header
        op=bytes.fromhex(m[2])
        if op[:1] in (b'\xe8',b'\xe9') and len(op)==5: kind=op[:1].hex()
        elif len(op)==6 and op[0]==15 and op[1] in (132,133,140,141,142,143):kind=op[:2].hex()
        elif len(op)==7 and op[0] in (72,76) and op[1]==141 and (op[2]&199)==5:kind='lea'
        else:continue
        target=at+len(op)+struct.unpack('<i',op[-4:])[0]
        relative.append((at,kind,target))
    return relative
out=[]
with tempfile.TemporaryDirectory() as d:
    d=Path(d)
    for n in (3863,3864,3865,7960):
        good,bad=d/'good.elf',d/'bad.elf'
        subprocess.run([native,str(n),good,bad],timeout=20,check=True)
        a,b=good.read_bytes(),bad.read_bytes()
        check_length(a,n);check_length(b,n)
        r=inspect(good,n);m=inspect(bad,n)
        assert len(r)==len(m)==10 and len({k for _,k,_ in r})==9
        sites=set()
        for (i,k,t),(j,l,u) in zip(r,m):
            assert (i,k)==(j,l) and 0<t<n and u==t-header,(i,k,t,u)
            sites.add(i)
        rc=subprocess.run([good],timeout=3,capture_output=True)
        assert rc.returncode==42 and not rc.stdout and not rc.stderr
        out.append(dict(text_len=n,sha256=sha256(a).hexdigest(),file_bytes=len(a),
            rel32_sites=len(sites),rel32_opcode_families=len({k for _,k,_ in r}),
            abs_cursor_mutant_offset=-header,program_exit=rc.returncode))
print(json.dumps(dict(elf_sha256=sha256(native.read_bytes()).hexdigest(),refusals_per_fixture=7,
    cases=out),indent=2))
