"""Byte-locked research receipt for one self-generated x86-64 probe."""
from hashlib import sha256
from pathlib import Path
import os,sys

sha='aed9732ddc9785071126e8864386e1c71c67b64a8a69c415ea63a41ba9029a98'
edits=[
 (0x24d4, '48f7d8e905000000', '48f7d831d2eb0690'),
 (0x24e8, '488b85c0ffffff50488b85b8ffffff50488b85c8ffffff4889c158480fafc14889c1584829c8488985b0ffffff',
  '488995b0ffffffeb24'+'90'*36),
]
def write(src,dst,wrong_register=False):
    raw=bytearray(src.read_bytes())
    if sha256(raw).hexdigest()!=sha:
        raise ValueError('not the pinned compiler output')
    for off,before,after in edits:
        a,b=bytes.fromhex(before),bytes.fromhex(after)
        if len(a)!=len(b) or raw[off:off+len(a)]!=a:
            raise ValueError('unexpected instruction span')
        raw[off:off+len(b)]=b
    if wrong_register:
        raw[0x24ea]=0x85
    with dst.open('xb') as f:
        f.write(raw)
    os.chmod(dst,0o755)

if __name__=='__main__':
    src=Path(sys.argv[1])
    write(src,src.with_name('divrem'))
    write(src,src.with_name('wrong-register'),True)
