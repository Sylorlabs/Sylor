from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zlib
p=Path(sys.argv[1]).resolve()
def verify(b,w,h,rgb):
    assert b[:8]==b'\x89PNG\r\n\x1a\n'
    i=8;chunks={}
    while i<len(b):
        n=struct.unpack_from('>I',b,i)[0];k=b[i+4:i+8];e=i+8+n
        assert e+4<=len(b) and k not in chunks
        a=b[i+8:e]; assert zlib.crc32(k+a)==struct.unpack_from('>I',b,e)[0]
        chunks[k]=a;i=e+4
    assert list(chunks)==[b'IHDR',b'IDAT',b'IEND'] and chunks[b'IEND']==b''
    assert chunks[b'IHDR']==struct.pack('>IIBBBBB',w,h,8,2,0,0,0)
    r=zlib.decompress(chunks[b'IDAT']); assert len(r)==h*(1+3*w)
    z=chunks[b'IDAT']; assert z[:2]==b'x\x01'
    i=2;blocks=[];end=0
    while i<len(z)-4:
        assert end==0 and z[i] in (0,1)
        end=z[i];n,nn=struct.unpack_from('<HH',z,i+1)
        assert n^nn==65535
        blocks.append(n); i+=5+n
    assert end==1 and i==len(z)-4 and sum(blocks)==len(r)
    assert blocks==[min(65535,len(r)-j) for j in range(0,len(r),65535)]
    assert zlib.adler32(r)==struct.unpack_from('>I',z,i)[0]
    assert all(r[j*(1+3*w)]==0 for j in range(h))
    assert b''.join(r[j*(1+3*w)+1:(j+1)*(1+3*w)] for j in range(h))==rgb
    return blocks
out=[]
with tempfile.TemporaryDirectory() as d:
    d=Path(d)
    for w,h in [(1,1),(5,3),(6,3),(11,17),(72,302),(28,771),(85,256),(1920,1080)]:
        rgb=bytes((i*73+(i//131)*37+17)&255 for i in range(3*w*h));(d/'input').write_bytes(rgb)
        for role in ['stock','bulk']:
            subprocess.run([p/role,d/'input',d/role,str(w),str(h)],check=True,timeout=30)
        a=(d/'stock').read_bytes(); b=(d/'bulk').read_bytes()
        assert a==b
        blocks=verify(a,w,h,rgb)
        raw=h*(1+3*w);assert len(a)==raw+63+5*len(blocks)
        out.append(dict(width=w,height=h,bytes=len(a),blocks=blocks if len(blocks)<6 else [len(blocks),blocks[-1]],
                        input_sha256=sha256(rgb).hexdigest(),png_sha256=sha256(a).hexdigest()))
    for role in ['stock','bulk']:
        for w,h,raw,rc in [(0,1,b'',2),(1,0,b'',2),(2147483647,1,b'',2),(1,1,b'ab',3),(1,1,b'abcd',3)]:
            bad=d/'bad'; (d/'input').write_bytes(raw)
            result=subprocess.run([p/role,d/'input',bad,str(w),str(h)],check=False,timeout=3)
            assert result.returncode==rc and not bad.exists(),(role,w,h,rc)
print(json.dumps(dict(native={r:sha256((p/r).read_bytes()).hexdigest() for r in ['stock','bulk']},cases=out,refusals=10),indent=2))
