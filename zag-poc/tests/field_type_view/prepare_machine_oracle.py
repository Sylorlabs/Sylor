import argparse,pathlib
P=pathlib.Path
p=argparse.ArgumentParser()
p.add_argument('root',type=P); p.add_argument('snapshot',type=P); p.add_argument('fixture',type=P)
a=p.parse_args()
old=(a.root/'selfhost/native/ncodegen.syl').read_text()
n=(a.snapshot/'selfhost/native/ncodegen.syl').read_text()
layout=(a.root/'selfhost/native/ncodegen_layout.syl').read_text()
decls=n[n.index('struct GlobalSym '):n.index('// User globals occupy')]
exact=layout[layout.index('fn cg_find_struct('):layout.index('// Field index of')]
key='            let sd: StructDecl = StructDecl{ .name = "", .fields = make[Param](1), .tparams = make[[]u8](1), .origin = "<root>" };'
i=old.index(key,old.index('fn cg_expr_type('));j=old.index('        }\n        .idx =>',i)
legacy=old[i:j].replace('f.fname','fname')
view=n[n.index('// Proposed ordinary field-query view.'):n.index('fn cg_expr_type(')]
fixture=a.fixture.read_text()
start=fixture.rindex('    return 42;')
gen='''    let unexpanded:ArrayList[*Node]=parse_program("struct Box_i64 { first:i32 } struct Box[T] { wanted:T } struct Use { box:Box[i64] }");
    cg.decls=cg_expand_generics(unexpanded);
    let matches:i32=0;
    let generated:i32=0;
    let j:i32=0;
    while(j<cg.decls.len){
        switch(cg.decls.data[j].*){
            .struct_=>|s|{
                if(@strEq(s.name,"Box_i64")){
                    matches=matches+1;
                    if(j>=unexpanded.len&&s.fields.len==1&&@strEq(s.fields.data[0].name,"wanted")&&
                        @strEq(s.fields.data[0].pty,"i64")){generated=generated+1;}
                }
            }
            else=>{}
        }
        j=j+1;
    }
    if(matches!=2||generated!=1){return 14;}
    if(!parity(&cg,"Box_i64","first","i32")){return 15;}
    if(!parity(&cg,"Box_i64","wanted","")){return 16;}
'''
fixture=fixture[:start]+gen+fixture[start:]
dest=a.snapshot/'selfhost/native/research_field_view_diagnostic.syl'
dest.write_text('@import("ncodegen_generics.syl")\n'+decls+exact+'\nfn legacy_ordinary(cg:*Cg,sname:[]u8,fname:[]u8)[]u8{\n'+legacy+'}\n'+view+fixture)
