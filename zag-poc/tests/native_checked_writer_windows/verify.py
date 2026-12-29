from hashlib import sha256
from pathlib import Path
import tempfile
import struct
import subprocess
import sys
import json
import zlib

probe=Path(sys.argv[1]).resolve()
sha=lambda b:sha256(b).hexdigest()
payload=lambda n:bytes(range(256))*(n//256)+bytes(range(n%256))
def http_ref(body,headers,status):
    prefix=(f'HTTP/1.1 {status} OK\r\n'.encode()+b'X-Trace: 42\r\n'*headers)
    if 100<=status<=199 or status in (204,304):return prefix+b'\r\n'
    return prefix+f'Content-Length: {len(body)}\r\n\r\n'.encode()
def zlib_ref(src):
    blocks=[src[i:i+65535] for i in range(0,len(src),65535)] or [b'']
    return b'\x78\x01'+b''.join(struct.pack('<BHH',int(i+1==len(blocks)),len(b),len(b)^65535)+b
         for i,b in enumerate(blocks))+struct.pack('>I',zlib.adler32(src)&0xffffffff)
out=[]
with tempfile.TemporaryDirectory() as path:
    root=Path(path);f=root/'input';g=root/'wire'
    def trial(label,src,mode,argv,want,code,cap):
        f.write_bytes(src)
        if g.exists():g.unlink()
        r=subprocess.run([probe,mode,f,g,*map(str,argv)],check=True,capture_output=True,timeout=15)
        assert not r.stderr
        ok,c,n,k,live,after,count=map(int,r.stdout[:-1].split(b'|'))
        assert (ok,c,n,k,after)==(int(want is not None),code,len(want or b''),cap,0),(label,r.stdout)
        if want is None:assert not g.exists() and live==0,label
        else:assert g.read_bytes()==want and live>=cap,label
        assert count>=0
        out.append(dict(case=label,input=len(src),output=n,capacity=k,
                         status=c,live_while_owned=live,live_released=after,logical_allocations=count,
                         sha256=sha(want) if want is not None else None))
    for size in (0,1,15,16,17,65534,65535,65536,131071,524288):
        b=payload(size);w=zlib_ref(b);assert zlib.decompress(w)==b
        trial('zlib-'+str(size),b,'z',[],w,0,len(w))
    roomy=(1048576,524288,65536)
    for ss,hs,sc in ((0,0,204),(0,0,200),(4,1,200),(65536,0,200),(524288,12,200)):
        b=payload(ss);w=http_ref(b,hs,sc)+b;c=128+ss
        while c<len(w):c*=2
        trial(f'http-{ss}-{hs}-{sc}',b,'h',[*roomy,hs,sc],w,0,c)
    b=payload(123);pref=http_ref(b,2,200);wire=pref+b
    for field,limit in ((0,len(wire)),(1,len(b)),(2,len(pref))):
        for delta in (-1,0,1):
            caps=[len(wire)+32,len(b)+8,len(pref)+8]
            if field==0:caps=[len(wire)+32,len(b),len(pref)]
            caps[field]=limit+delta
            trial(f'http-limit-{field}-{delta}',b,'h',[*caps,2,200],
                  None if delta<0 else wire,-7202 if delta<0 else 0,0 if delta<0 else 128+len(b))
    trial('http-invalid-first',b,'h',[20,0,4,0,99],None,-7201,0)
    trial('http-forbidden-body',b,'h',[*roomy,0,204],None,-7202,0)
print(json.dumps(dict(native_sha256=sha(probe.read_bytes()),conditions=len(out),results=out),indent=2))
