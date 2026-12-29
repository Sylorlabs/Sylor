"""Count match work separately from timing, using the exact long-match stream."""
import json,subprocess,sys,zlib
from pathlib import Path
from hashlib import sha256
w=Path(sys.argv[1]).resolve()
b=w/'zag-poc'
here=Path(__file__).resolve().parent
m=(b/'std/match_stock.syl').read_text()
anchor='''            let i: i32 = 0;
            while (i < length) {
                push[u8](output, output.*.data[output.*.len - distance]);'''
assert m.count(anchor)==1
m=m.replace(anchor,'''            _zag_print("match ");
            _zag_print(_zag_i64_to_str(output.*.len as i64));_zag_print(" ");
            _zag_print(_zag_i64_to_str(output.*.cap as i64));_zag_print(" ");
            _zag_print(_zag_i64_to_str(distance as i64));_zag_print(" ");
            _zag_println(_zag_i64_to_str(length as i64));
'''+anchor)
(b/'std/match_trace.syl').write_text(m)
(b/'match-trace.syl').write_text((here/'inflate_clock.syl').read_text().replace('std/zlib_inflate.syl','std/match_trace.syl'))
def run(*args):return subprocess.run(args,cwd=b,capture_output=True,check=True,timeout=30).stdout
run(w/'driver','match-trace.syl','trace.records','match-trace','off','unchecked')
expected=(b'function point(){return [x+y,z];}\n'*2048)[:65536]
raw=zlib.compress(expected)
(b/'trace-input').write_bytes(raw)
out=run(b/'match-trace','trace-input','1','1048576','trace-output').decode().splitlines()
assert list(map(int,out[-2:]))==[0,-1] and (b/'trace-output').read_bytes()==expected
rows=[tuple(map(int,line.split()[1:])) for line in out[:-3] if line.startswith('match ')]
assert len(rows)==len(out)-3
counts=dict(compressed=len(raw),input_sha256=sha256(raw).hexdigest(),matches=len(rows),matched_bytes=0,fit=0,
            fit_bytes=0,growth_matches=0,growth_bytes=0,bulk_copy_calls=0)
for start,cap,distance,length in rows:
    assert 0<distance<=start<=cap and 3<=length<=258 and start+length<=len(expected)
    counts['matched_bytes']+=length
    if length>cap-start:
        counts['growth_matches']+=1;counts['growth_bytes']+=length
    else:
        counts['fit']+=1;counts['fit_bytes']+=length
        count=min(distance,length)
        counts['bulk_copy_calls']+=1
        while count<length:
            count+=min(count,length-count)
            counts['bulk_copy_calls']+=1
print(json.dumps(counts,indent=2))
