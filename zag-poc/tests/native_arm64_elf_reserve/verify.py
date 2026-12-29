from hashlib import sha256
import json
from pathlib import Path
from random import Random
import struct
import subprocess
import sys
import tempfile

exe=Path(sys.argv[1]).resolve()
rng=Random(19140)
page=65536
hdr=232
def aligned(n):return (n+page-1)//page*page
def template(t,d,entry):
    ident=bytes.fromhex('7f454c4602010100')+bytes(8)
    head=struct.pack('<16sHHIQQQIHHHHHH',ident,2,183,1,0x400000+hdr+entry,64,0,0,64,56,3,0,0,0)
    size=hdr+len(t)
    data_off=aligned(size)
    bss_off=aligned(data_off+len(d))
    ph=lambda flags,off,addr,fs,ms:struct.pack('<IIQQQQQQ',1,flags,off,addr,addr,fs,ms,page)
    head+=ph(5,0,0x400000,size,size)+ph(6,data_off,0x4000000,len(d),len(d))+ph(6,bss_off,0x8000000,0,262144)
    assert len(head)==hdr
    return head+t+bytes(data_off-size)+d
def text(n,entry):
    nop=struct.pack('<I',0xd503201f)
    exit42=struct.pack('<III',0xd2800540,0xd2800ba8,0xd4000001)
    if n==0:return b''
    assert entry%4==0 and n%4==0 and n>=entry+len(exit42)
    return nop*(entry//4)+exit42+nop*((n-entry-12)//4)
out=[]
with tempfile.TemporaryDirectory() as d:
    p=Path(d);t=p/'text';dat=p/'data'
    cases=[(0,0,0),(24,7,4),(65300,0,0),(65304,0,0),(65304,39,0),
           (65304,40,0),(65308,0,4),(65308,65537,4),(130840,40,12)]
    for n,dn,entry in cases:
        t.write_bytes(text(n,entry));dat.write_bytes(rng.randbytes(dn))
        want=template(t.read_bytes(),dat.read_bytes(),entry)
        stats={}
        for mode in ['stock','exact']:
            dst=p/mode
            proc=subprocess.run([exe,t,dat,str(entry),dst,mode],capture_output=True,check=True,timeout=20)
            assert not proc.stderr and dst.read_bytes()==want,(n,dn,mode)
            size,cap,allocs,meter=map(int,proc.stdout[:-1].split(b'|'))
            assert size==len(want) and meter==1,(n,dn,mode,proc.stdout)
            assert cap==(2*(size-40) if mode=='stock' else size),(n,dn,mode,cap)
            stats[mode]=dict(capacity=cap,allocator_count=allocs)
        assert stats['stock']['allocator_count']>=stats['exact']['allocator_count']>=1
        data_off=aligned(hdr+n)
        assert len(want)==data_off+dn
        out.append(dict(text=n,data=dn,entry=entry,file=len(want),data_offset=data_off,
            bss_offset=aligned(data_off+dn),payload_slack_text= len(want)-40-hdr-n,
            digest=sha256(want).hexdigest(),stats=stats))
    rejects=0
    for n,entry in [(15,0),(24,1),(24,24),(24,-4),(0,4)]:
        t.write_bytes(bytes(n));dat.write_bytes(b'')
        dst=p/'reject'
        for mode in ('stock','exact'):
            proc=subprocess.run([exe,t,dat,str(entry),dst,mode],capture_output=True,timeout=4)
            assert proc.returncode==2 and not dst.exists() and not proc.stdout,(n,entry,mode)
            rejects+=1
print(json.dumps(dict(witness_sha256=sha256(exe.read_bytes()).hexdigest(),arch_execution="not_run",
    images=2*len(out),refusals=rejects,cases=out),indent=2))
