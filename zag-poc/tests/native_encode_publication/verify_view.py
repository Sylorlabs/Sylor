"""Re-encode the pinned stock CLI's actual post-pipeline instruction stream."""
from hashlib import sha256
from pathlib import Path
import json
import re
import struct
import subprocess
import sys

pin, driver, work = (Path(x).resolve() for x in sys.argv[1:4])
seed = pin / 'znc'
commit = 'b287e04fe118595f577f877fae29f70bb87a8133'
def sha(data):
    return sha256(data).hexdigest()
def run(args, cwd=None):
    return subprocess.run(args, cwd=cwd, capture_output=True, timeout=60, check=True)
assert run(['git', '-C', pin, 'rev-parse', 'HEAD']).stdout.strip().decode() == commit
assert sha(seed.read_bytes()) == '498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef'

row = re.compile(rb'// x86\[(\d+)\] \S* kind=(-?\d+) dst=(-?\d+) src=(-?\d+) imm=(-?\d+) disp=(-?\d+) label=(-?\d+)')
def one(prefix, pattern, lines):
    selected = [line for line in lines if line.startswith(prefix)]
    assert len(selected) == 1, selected
    m = re.fullmatch(pattern, selected[0])
    assert m, selected[0]
    return m.groups()

def parse(data):
    lines = data.splitlines()
    (count, size) = map(int, one(b'// machine-pipeline=', rb'// machine-pipeline=regalloc,optimize,peephole raw-instructions=\d+ selected-instructions=(\d+) machine-code-bytes=(\d+)', lines))
    (hex_bytes,) = one(b'// machine-code-hex=', rb'// machine-code-hex=([a-f0-9]+)', lines)
    (route,) = one(b'// native-target=', rb'// native-target=linux-x86_64 cpu=x86-64-v1 lowering=(zir-direct|verified-ast-bridge) .*', lines)
    ref = bytes.fromhex(hex_bytes.decode())
    assert len(ref) == size > 0
    records = []
    for line in lines:
        if not line.startswith(b'// x86['):
            continue
        m = row.fullmatch(line)
        assert m, line
        i, *v = map(int, m.groups())
        assert i == len(records)
        assert all(-(1 << 31) <= v[j] < (1 << 31) for j in (0, 1, 2, 4, 5))
        records.append(struct.pack('<6q', *v))
    assert len(records) == count > 0
    return route.decode(), b''.join(records), ref, count

def exec_text(image):
    # Static Linux/x86-64 ELF from the pinned writer. Extract only entry through
    # RX file end, not the ELF headers or the separate read-only data mapping.
    assert image[:7] == b'\x7fELF\x02\x01\x01'
    et, em = struct.unpack_from('<HH', image, 16)
    assert (et, em) == (2, 62)
    entry, phoff = struct.unpack_from('<QQ', image, 24)
    phsize, phnum = struct.unpack_from('<HH', image, 54)
    assert phsize == 56 and 0 < phnum < 32
    assert 64 <= phoff <= len(image) - phsize * phnum
    segments = []
    for j in range(phnum):
        kind, flags, start, address, _, size, memsize, _ = struct.unpack_from('<II6Q', image, phoff + j * phsize)
        if kind == 1 and flags & 1:
            assert flags == 5 and address <= entry < address + size == address + memsize
            assert phoff + phsize * phnum <= start + entry - address < start + size <= len(image)
            segments.append(image[start + entry - address:start + size])
    assert len(segments) == 1
    return segments[0]

cases = {'tiny': b'fn main()i32{return 42;}\n'}
for name in ('audio_render', 'embedded_sensor', 'heap_lifecycle', 'methods', 'numeric', 'struct_basic'):
    cases[name] = run(['git', '-C', pin, 'show', f'{commit}:zag-poc/examples/{name}.syl']).stdout
cases['signed_bounds'] = run(
    ['git', '-C', pin, 'show', f'{commit}:zag-poc/examples/utils.syl']).stdout + b"""
fn main()i32{
    if(clamp(3,2,1)!=1){return 1;}
    if(abs_i32(0-7)!=7){return 2;}
    if(max_i32(0-1,0-2)!=0-1){return 3;}
    if(min_i32(0-1,0-2)!=0-2){return 4;}
    return 42;
}
"""
result = {}
for name, source in cases.items():
    d = work / name
    d.mkdir(parents=True)
    (d / 'input.syl').write_bytes(source)
    args = ['--strict', '--cpu', 'generic', '--vectorize=off', '--no-zagd', '--no-foreground-cache']
    view = run([seed, 'view', 'input.syl', '--level', 'native', *args], d)
    assert not view.stderr, view.stderr
    (d / 'view.txt').write_bytes(view.stdout)
    route, records, ref, count = parse(view.stdout)
    (d / 'records').write_bytes(records)
    run([driver, 'records', 'candidate'], d)
    assert (d / 'candidate').read_bytes() == ref, name
    run([seed, 'build', 'input.syl', *args, '--no-analyze', '-o', 'stock'], d)
    stock = exec_text((d / 'stock').read_bytes())
    assert ref == stock, (name, len(ref), len(stock))
    if name in ('tiny', 'signed_bounds'):
        assert route == 'zir-direct', name
        obs = subprocess.run([d / 'stock'], cwd=d, capture_output=True, timeout=5)
        assert (obs.returncode, obs.stdout, obs.stderr) == (42, b'', b'')
    result[name] = dict(route=route, selected_records=count, code_bytes=len(ref),
                        candidate_equals_stock_view=True,
                        view_equals_stock_executable_text=ref == stock,
                        code_sha256=sha(ref), executable_text_sha256=sha(stock))
assert {x['route'] for x in result.values()} == {'zir-direct', 'verified-ast-bridge'}
print(json.dumps(dict(pin=commit, patched_cli_built=False, timing=False, cases=result), indent=2))
