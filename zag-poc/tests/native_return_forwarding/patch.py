"""Exact undoable transform of two self-generated x86-64 fixtures."""
from hashlib import sha256
from pathlib import Path
import os,sys

receipts={
    'probe':('aed9732ddc9785071126e8864386e1c71c67b64a8a69c415ea63a41ba9029a98',
             0x4c57,'4c8d95c0feffffe89de5ffff',0x4ca5,3),
    'utf':('618fad4312483545e913072a3a3dc11619fe5aa77020047cbee3a278f8533442',
           0x4d3d,'4c8d95a8ffffffe8e2b6ffff',0x4da0,4),
}
def write(src,dst,skip_without_forward=False):
    sha,where,before,resume,words=receipts[src.name]
    raw=bytearray(src.read_bytes())
    if sha256(raw).hexdigest()!=sha:raise ValueError('unrecognized compiler output')
    call_end=where+12
    copy=bytes.fromhex('4889c6')
    for i in range(words):
        disp=(8*i).to_bytes(4,'little')
        copy+=bytes.fromhex('488b86')+disp+bytes.fromhex('488b8df8ffffff488981')+disp
    assert raw[where:call_end]==bytes.fromhex(before)
    assert raw[call_end:resume]==copy
    assert raw[resume:resume+7]==bytes.fromhex('488b85f8ffffff')
    if not skip_without_forward:
        raw[where:where+7]=bytes.fromhex('4c8b95f8ffffff')
    delta=resume-call_end-2
    assert 0<delta<128
    raw[call_end:resume]=bytes([0xeb,delta])+b'\x90'*delta
    with dst.open('xb') as f:f.write(raw)
    os.chmod(dst,0o755)

if __name__=='__main__':
    src=Path(sys.argv[1])
    write(src,src.with_name(src.name+'-forward'))
    write(src,src.with_name(src.name+'-wrong'),True)
