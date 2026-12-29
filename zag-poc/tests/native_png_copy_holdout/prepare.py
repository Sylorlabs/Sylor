from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
provider,seedroot,work=map(lambda s:Path(s).resolve(),sys.argv[1:])
raw=provider.read_bytes()
assert sha256(raw).hexdigest()=="6daed0eccd7b85b8ab17f3cc0701a2856722376aee1545c1d480a745156e81a4"
seed=seedroot/'znc'
assert sha256(seed.read_bytes()).hexdigest()=="498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"
s=raw.decode()
s=s[s.index('extern fn _zag_write_file'):]; i=s.index('pub fn write_rgb8('); j=s.index('// Encode into a caller',i)
s=s[:i]+s[j:]
base=s
pairs=[
('        let i: i32 = 0;\n        while (i < n_used) {\n            buf[o + 5 + i] = buf[src + done + i];\n            i = i + 1;\n        }',
 '        _zag_memcpy((buf + o + 5) as *i8, (buf + src + done) as *i8, n_used);'),
('        let i: i32 = 0;\n        while (i < stride) {\n            mem[row + 1 + i] = rgb[y * stride + i];\n            i = i + 1;\n        }',
 '        _zag_memcpy((mem + row + 1) as *i8, (rgb + y * stride) as *i8, stride);')]
for a,b in pairs:
    assert s.count(a)==1
    s=s.replace(a,b)
s='extern fn _zag_memcpy(dst: @borrows_mut *i8, src: @borrows *i8, n: i32) void;\n'+s
driver=Path(__file__).with_name('driver.syl').read_text()
work.mkdir()
(work/'sylor.mod').write_text('name = "png_holdout"\nversion = "0.1.0"\nedition = "2027"\n')
shutil.copyfile(work/'sylor.mod',work/'zag.mod')
shutil.copyfile(seedroot/'std/rt.syl',work/'rt.syl')
for name,code in [('stock',base),('bulk',s)]:
    (work/(name+'.syl')).write_text('@import("rt.syl")\n'+code+'\n'+driver)
    subprocess.run([str(seed),'build',name+'.syl','--strict','--no-analyze','--no-zagd',
                    '--no-foreground-cache','-o',name],cwd=work,timeout=90,check=True)
