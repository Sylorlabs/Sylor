from hashlib import sha256
from pathlib import Path
from random import Random
import json
import fcntl
import os
import subprocess
import sys
import tempfile
from verify import program, template

exe=Path(sys.argv[1]).resolve()
r=Random(64831)
def rand(n):return r.randbytes(n)
cases=[
 ('empty-map',b'',b'',0,None),('small',program(34,7),b'payload',0,42),
 ('one-short',program(3863,0),b'',0,42),('exact-page',program(3864,0),b'',0,42),
 ('exact-page-data',program(3864,40),rand(40),0,42),('over-page',program(3865,3),b'red',0,42),
 ('second-page-edge',program(7960,5,11,31),b"three"[:5],11,31),
 ('large-data',program(32789,37,5,17),rand(119357),5,17),
 ('two-large-lanes',program(524317,32,17,73),rand(641237),17,73),
]
with tempfile.TemporaryDirectory() as d:
    d=Path(d)
    text=d/'text';data=d/'data';dst=d/'test.elf'
    def launch(entry,mode,chunk,sink=subprocess.PIPE):
        return subprocess.run([exe,text,data,str(entry),mode,str(chunk)],stdout=sink,
                              stderr=subprocess.PIPE,check=False,timeout=30)
    reports=[]; observations=0; executions=0; refusals=0
    for label,t,b,entry,exitcode in cases:
        text.write_bytes(t);data.write_bytes(b)
        expected=template(t,b,entry)
        stock=launch(entry,'stock',16777216)
        assert stock.returncode==0 and stock.stderr==b'' and stock.stdout==expected,(label,stock.returncode)
        chunks=(1,17,231,232,233,4095,4096,65536,16777216)
        if len(expected)>130000:chunks=(231,4095,4096,65536,16777216)
        for limit in chunks:
            got=launch(entry,'plan',limit)
            assert got.returncode==0 and got.stderr==b'' and got.stdout==expected,(label,limit,got.returncode)
            observations+=1
            if exitcode is not None and limit in (4095,16777216):
                dst.write_bytes(got.stdout);dst.chmod(0o700)
                p=subprocess.run([dst],capture_output=True,timeout=5)
                n={'small':7,'exact-page-data':40,'over-page':3,'second-page-edge':5,'large-data':37,'two-large-lanes':32}.get(label,0)
                assert p.returncode==exitcode and p.stdout==b[:n] and not p.stderr,(label,p)
                executions+=1
        reports.append(dict(case=label,text_bytes=len(t),data_bytes=len(b),entry=entry,
            expected_bytes=len(expected),sha256=sha256(expected).hexdigest(),chunks=chunks,
            source_payload_bytes_not_recopied=len(t)+len(b)))
    text.write_bytes(program(25,0))
    data.write_bytes(b'')
    for offset,chunk,mode in ((-1,17,'plan'),(25,17,'plan'),(0,0,'plan'),
                              (0,16777217,'plan'),(0,17,'unknown')):
        got=launch(offset,mode,chunk)
        assert got.returncode==2 and not got.stdout,(offset,chunk,mode,got.returncode)
        refusals+=1
    with open('/dev/full','wb') as sink:
        got=launch(0,'plan',17,sink)
        assert got.returncode==5 and not got.stderr,got.returncode
        refusals+=1
    # Actual Linux short write: keep the read end open but undrained until
    # after child exit. Nonblocking precludes waiting on the second syscall.
    t=program(81920,0); text.write_bytes(t); data.write_bytes(b'')
    rd,wr=os.pipe()
    try:
        fcntl.fcntl(wr,fcntl.F_SETPIPE_SZ,4096)
        pipe=fcntl.fcntl(wr,fcntl.F_GETPIPE_SZ)
        os.set_blocking(wr,False)
        got=launch(0,'plan',16777216,wr)
        os.close(wr);wr=-1
        read=b''
        while True:
            block=os.read(rd,8192)
            if not block:break
            read+=block
        assert len(read)==pipe< len(template(t,b'',0)) and read==template(t,b'',0)[:pipe]
        assert got.returncode==5 and not got.stderr,got.returncode
    finally:
        if wr>=0:os.close(wr)
        os.close(rd)
    print(json.dumps(dict(elf_sha256=sha256(exe.read_bytes()).hexdigest(),baseline=len(cases),
        plan_image_observations=observations,executions=executions,refusals=refusals,actual_nonblocking_short_prefix=pipe,cases=reports),indent=2))
