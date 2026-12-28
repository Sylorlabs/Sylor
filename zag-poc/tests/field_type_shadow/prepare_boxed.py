"""Reproduce the shadow-only repair: carry the native resolver winner in a witness record."""
import sys, subprocess
from pathlib import Path
assert len(sys.argv)==4
tool=Path(__file__).parent/'prepare.py'
subprocess.run([sys.executable,'-B',tool,*sys.argv[1:]],check=True)
d=Path(sys.argv[2]).resolve()/'selfhost/native'
def replace(p,updates):
    s=p.read_text()
    for old,new in updates:
        assert s.count(old)==1,(p.name,old,s.count(old))
        s=s.replace(old,new)
    p.write_text(s)
replace(d/'ncodegen_layout.syl',[
    ('return cg_find_struct_zf(cg,sname,out,null as **Node);',
     'return cg_find_struct_zf(cg,sname,out,null as *ZfWinner);'),
    ('out:*StructDecl,found:**Node)i32{','out:*StructDecl,found:*ZfWinner)i32{'),
    ('if(found!=null as **Node){found.*=d;}','if(found!=null as *ZfWinner){found.*.decl=d;}'),
])
replace(d/'ncodegen.syl',[
    ('let winner:*Node=null as *Node;\n            let wp:**Node=null as **Node;',
     'let winner:ZfWinner=ZfWinner{.decl=null as *Node,.ordinal=0-1};\n            let wp:*ZfWinner=null as *ZfWinner;'),
    ('cg_zf_observe(cg,env,n,f,bt2,winner,i,raw,legacy);',
     'cg_zf_observe(cg,env,n,f,bt2,winner.decl,i,raw,legacy);'),
    ('cg_zf_observe(cg,env,n,f,bt2,winner,0-1,"","");',
     'cg_zf_observe(cg,env,n,f,bt2,winner.decl,0-1,"","");'),
])
