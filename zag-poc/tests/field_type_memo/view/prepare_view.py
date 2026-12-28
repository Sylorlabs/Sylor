"""Extract the checked-in old resolver and build an isolated native comparator."""
import hashlib
import subprocess
import sys
from pathlib import Path
root=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
here=Path(__file__).resolve().parent
assert subprocess.check_output(["git","-C",root,"rev-parse","HEAD"],text=True).strip()==(
    "b287e04fe118595f577f877fae29f70bb87a8133")
n=(root/"selfhost/native/ncodegen.syl").read_text()
assert hashlib.sha256(n.encode()).hexdigest()=="49b397cc1dc02511a758742415092c95a705f178630c8a9b7b0f86f786bfe443"
layout=(root/"selfhost/native/ncodegen_layout.syl").read_text()
stub=n[n.index("struct GlobalSym "):n.index("// User globals occupy")]
old=layout[layout.index("fn cg_find_struct("):layout.index("// Field index of")]
key='            let sd: StructDecl = StructDecl{ .name = "", .fields = make[Param](1), .tparams = make[[]u8](1), .origin = "<root>" };'
i=n.index(key,n.index("fn cg_expr_type("))
j=n.index("        }\n        .idx =>",i)
block=n[i:j].replace("f.fname","fname")
assert n.count(key)==1 and "cg_find_struct" in block and "cg_norm_type" in block
program='@import("ncodegen_types.syl")\n'+stub+old+"fn legacy_ordinary(cg:*Cg,sname:[]u8,fname:[]u8)[]u8{\n"+block+"}\n"
out.write_text(program+(here/"resolve.syl").read_text()+(here/"fixture.syl").read_text())
