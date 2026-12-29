"""Pin the providers and synthesize only private experimental encode roles."""
from pathlib import Path
from hashlib import sha256
import subprocess
import sys

here = Path(__file__).resolve().parent
pin, out = (Path(p).resolve() for p in sys.argv[1:3])
assert subprocess.check_output(['git', '-C', pin, 'rev-parse', 'HEAD']).decode().strip() == 'b287e04fe118595f577f877fae29f70bb87a8133'
assert sha256((pin/'znc').read_bytes()).hexdigest() == '498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef'
names = {
    'list': '002fb4dbf7bf302668ded758adac25c88dfca98b24b61f059e5a3cd9bf470608',
    'checksum': '113c6e0d3096c3579bb432a13bbe8abb301ce580f986062a0e4a0cf3c8c6bc91',
    'zlib_store': '61c30ed00473ef0134f1863f14b1d8373259e02f002565546bfb869a4de32d59',
    'rt': 'c177d853c704b820b2301354425d64477f2d2b004eece1bee99c79ffd8bb90ec',
}
out.mkdir()
(out/'std').mkdir()
for name, digest in names.items():
    path = f'std/{name}.syl'
    raw = (pin/path).read_bytes()
    assert sha256(raw).hexdigest() == digest
    (out/path).write_bytes(raw)

provider = out/'std/zlib_store.syl'
s = provider.read_text()
owner = 'fn zlib_store_encode(input: []u8) ZlibStoreEncodeResult {'
tail = 'fn zlib_store_encode_free('
assert s.count(owner) == s.count(tail) == 1
start, end = s.index(owner), s.index(tail)
original = s[start:end]
header = '    let offset: i32 = 0;'
payload = '''        let i: i32 = 0;
        while (i < length) {
            push[u8](&bytes, input[offset + i]);
            i = i + 1;
        }'''
trailer = '    zlib_store_push_u32_be(&bytes, checksum_adler32(input));'
assert all(original.count(x) == 1 for x in (header, payload, trailer))
fallback = '\n'.join('    '+line for line in payload.splitlines())
def overlay(role, body, checksum):
    candidate = original.replace(owner,owner.replace('_encode(',f'_encode_{role}('))
    candidate = candidate.replace(payload,body)
    if role == 'fused':
        candidate = candidate.replace(header,'    let ad:i64=1;\n'+header)
    return candidate.replace(trailer,f'    zlib_store_push_u32_be(&bytes, {checksum});')
bulk = '        if(stored_window(&bytes,input,offset,length)==1){\n' \
       '            _zag_memcpy((bytes.data+bytes.len) as *i8,((_zag_slice_ptr(input) as *u8)+offset) as *i8,length);\n' \
       '            bytes.len=bytes.len+length;\n        }else{\n'+fallback+'\n        }'
fused = '''        let at:i32=bytes.len;
        if(stored_window(&bytes,input,offset,length)==1){
            ad=stored_fold_block(&bytes,input,offset,length,ad,1);
            bytes.len=at+length;
        }else{
'''+fallback+'''
            ad=stored_fold_block(&bytes,input,offset,length,ad,0);
        }'''
roles = ''.join([
    overlay('bulk',bulk,'checksum_adler32(input)'),
    overlay('twopass',bulk,'stored_adler_in_blocks(&bytes,input)'),
    overlay('fused',fused,'ad'),
])
provider.write_text(s[:end]+(here/'fold.syl').read_text()+'\n'+roles+s[end:])
assert provider.read_text().endswith(s[end:])  # decoder untouched
(out/'probe.syl').write_bytes((here/'probe.syl').read_bytes())
subprocess.run([pin/'znc','build','probe.syl','--strict','--no-cache','--no-analyze','--no-zagd','-o','probe'],
               cwd=out,check=True,timeout=100)
