"""Audit measured wire hashes against literal symbols logged by the real decoder."""
import json,random,struct,subprocess,sys,zlib
from hashlib import sha256
from pathlib import Path

w=Path(sys.argv[1]).resolve()
b=w/'zag-poc'
here=Path(__file__).resolve().parent
m=(b/'std/match_trace.syl').read_text()
anchor='            push[u8](output, symbol as u8);'
assert m.count(anchor)==1
m=m.replace(anchor,'''            _zag_print("literal ");
            _zag_println(_zag_i64_to_str(symbol as i64));
'''+anchor)
(b/'std/trace_events.syl').write_text(m)
(b/'trace_event_main.syl').write_text((here/'inflate_clock.syl').read_text().replace('std/zlib_inflate.syl','std/trace_events.syl'))
def run(*args):return subprocess.run(args,cwd=b,check=True,capture_output=True,timeout=45).stdout
run(w/'driver','trace_event_main.syl','event.records','trace_event_main','off','unchecked')
rng=random.Random(260728)
expected={
    'long':(b'function point(){return [x+y,z];}\n'*2048)[:65536],
    'literals':bytes(rng.choices(range(32),weights=range(1,33),k=32768)),
    'tiny':b'kite kite kite kite',
}
measured=json.loads((w/'trace-replay.json').read_text())['cases']
for name,data in expected.items():
    (b/'event-input').write_bytes(zlib.compress(data))
    messages=run(b/'trace_event_main','event-input','1','1048576','event-output').decode().splitlines()
    assert list(map(int,messages[-2:]))==[0,-1] and (b/'event-output').read_bytes()==data
    out=bytearray(); rows=[];cap=256
    def append(v):
        global cap
        if len(out)==cap:cap*=2
        out.append(v)
    for line in messages[:-3]:
        fields=line.split()
        if fields[0]=='literal':
            v=int(fields[1]);rows.append((0,v,0));append(v)
        else:
            assert fields[0]=='match'
            pos,c,d,n=map(int,fields[1:])
            assert (pos,c)==(len(out),cap) and 0<d<=pos and 3<=n<=258
            rows.append((d,n,int(pos+n<=cap)))
            for _ in range(n):append(out[-d])
    assert out==data and len(rows)==measured[name]['operations']
    assert sha256(b''.join(struct.pack('<3q',*row) for row in rows)).hexdigest()==measured[name]['trace_sha256']
print('Exact native symbol-event wire hashes: 3')
