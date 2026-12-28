"""Extract exact legacy and candidate resolvers from pinned inputs."""
import hashlib
import subprocess
import sys
from pathlib import Path

root, snapshot, out = (Path(a).resolve() for a in sys.argv[1:4])
mode = sys.argv[4] if len(sys.argv) == 5 else 'exact'
assert len(sys.argv) in (4,5) and mode in ('exact','fall-through','wrong-stride')
here = Path(__file__).resolve().parent
assert subprocess.check_output(['git','-C',root,'rev-parse','HEAD'],text=True).strip() == (
    'b287e04fe118595f577f877fae29f70bb87a8133')
n = (root/'selfhost/native/ncodegen.syl').read_text()
assert hashlib.sha256(n.encode()).hexdigest() == '49b397cc1dc02511a758742415092c95a705f178630c8a9b7b0f86f786bfe443'
c = (snapshot/'selfhost/native/ncodegen.syl').read_text()
assert hashlib.sha256(c.encode()).hexdigest() == 'df97420a2bb5ac5b1d573f009d8aa7a48b2d17a91d960ae97d662d56b147247d'
layout = (root/'selfhost/native/ncodegen_layout.syl').read_text()
stub = n[n.index('struct GlobalSym '):n.index('// User globals occupy')]
old = layout[layout.index('fn cg_find_struct('):layout.index('// Field index of')]
i = n.index('            let sd: StructDecl = StructDecl{ .name = "", .fields = make[Param](1), .tparams = make[[]u8](1), .origin = "<root>" };',n.index('fn cg_expr_type('))
j = n.index('        }\n        .idx =>',i)
block = n[i:j].replace('f.fname','fname')
assert 'cg_find_struct' in block and 'cg_norm_type' in block
view = c[c.index('fn cg_ordinary_field_type_view('):c.index('fn cg_expr_type(')]
assert 'let p:*Param=&s.fields.data[i];' in view
if mode == 'fall-through':
    stop = '                    return "";'
    assert view.count(stop) == 1
    view = view.replace(stop, '                    // Deliberate mutation: continue to later declarations.')
if mode == 'wrong-stride':
    anchor = 'let p:*Param=&s.fields.data[i];'
    assert view.count(anchor) == 1
    view = view.replace(anchor, 'let p:*Param=&s.fields.data[0];')

source = '@import("ncodegen_generics.syl")\n'+stub+old
source += 'fn legacy_ordinary(cg:*Cg,sname:[]u8,fname:[]u8)[]u8{\n'+block+'}\n'
source += view+(here/'fixtures'/'isolated.syl').read_text()
with out.open('x') as f:
    f.write(source)
