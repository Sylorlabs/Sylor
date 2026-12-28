from pathlib import Path
import argparse, hashlib, shutil, subprocess
p=argparse.ArgumentParser()
p.add_argument("src",type=Path)
p.add_argument("out",type=Path)
a=p.parse_args()
src,out=a.src.resolve(),a.out.resolve()
assert subprocess.check_output(['git','-C',src,'rev-parse','HEAD'],text=True).strip()=='b287e04fe118595f577f877fae29f70bb87a8133'
assert not subprocess.check_output(['git','-C',src,'status','--porcelain','--untracked-files=no'],text=True).strip()
assert not out.is_relative_to(src.parent) and not src.parent.is_relative_to(out)
out.mkdir(parents=True,exist_ok=False)
raw=(src/'std'/'zlib_inflate.syl').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='6d22e3a9275884d8f3497f1e5d5ab549170810326b40c9856c4b1dd7c04c43c0'
orig=raw.decode()
s0=orig.index('    let value: i64 = 0;\n',orig.index('fn inflate_read_bits('))
s1=orig.index('    reader.*.bit_position = reader.*.bit_position + count as i64;',s0)
p0=orig.index('    let value: i64 = 0;\n',orig.index('fn inflate_peek_bits('))
p1=orig.index('    return value;',p0)
def window(reader, count):
    return f"""    let start: i64 = {reader}.bit_position;
    let index: i32 = (start >> 3) as i32;
    let shift: i32 = (start & 7) as i32;
    let span: i32 = shift + {count};
    // Load a byte only when it contains a requested, in-limit bit.
    let value: i64 = {reader}.input[index] as i64;
    if (span > 8) {{ value = value | (({reader}.input[index + 1] as i64) << 8); }}
    if (span > 16) {{ value = value | (({reader}.input[index + 2] as i64) << 16); }}
    value = (value >> shift) & (((1 as i64) << {count}) - 1);
"""
read='    if (count == 0) { return 0; }\n'+window('reader.*','count')
peek="""    let available: i64 = reader.bit_limit - reader.bit_position;
    if (available <= 0 || count <= 0) { return 0; }
    let live: i32 = count;
    if (available < count as i64) { live = available as i32; }
    // General helper fallback for out-of-cone callers. Actual Huffman tables
    // construct max_bits in 1..15.
    if (live > 16) {
"""+"\n".join("    "+x for x in orig[p0:p1].rstrip().splitlines())+"""
        return value;
    }
"""+window('reader','live')
cand=orig[:s0]+read+orig[s1:p0]+peek+orig[p1:]
for variant,source in [('base',orig),('window',cand)]:
    d=out/variant; (d/'tests').mkdir(parents=True)
    for f in ('list.syl','rt.syl','checksum.syl','zlib_store.syl'):
        shutil.copyfile(src/'std'/f,d/f)
    (d/'zlib_inflate.syl').write_text(source)
    test=(src/'tests'/'zlib_inflate.syl').read_text()
    for mod in ('list','zlib_store','zlib_inflate'):
        test=test.replace('@import("std:'+mod+'")','@import("../'+mod+'.syl")')
    (d/'tests'/'original.syl').write_text(test)
    for f in ('codec.syl','boundary.syl'):
        shutil.copyfile(Path(__file__).parent/f,d/f)
    print(variant,hashlib.sha256(source.encode()).hexdigest())
