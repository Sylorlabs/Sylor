"""Retain the direct candidate's preflight, but restore only its text owner/copy."""
from pathlib import Path
import sys
native=Path(sys.argv[1])
s=(native/'destination_gen.syl').read_text()
fn='fn dex_encode(prog:'
assert s.count(fn)==1
s=s[s.index(fn):]
def replace(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
replace(fn,'fn dex_encode_checked_copy(prog:')
replace('    let base:i32=buf.len;','    let base:i32=buf.len;\n    let textbuf:ArrayList[u8]=make[u8](scratch.len);')
replace('        let off:i32=buf.len-base;','        let off:i32=textbuf.len;')
replace('if(file_pc!=0){pc=buf.len;}','if(file_pc!=0){pc=textbuf.len+base;}')
replace('encode_one_mode(&buf,op,labels,pc,0)','encode_one_mode(&textbuf,op,labels,pc,0)')
replace('if((op.kind!=K_LABEL()&&buf.len-base<=off)||(op.kind==K_LABEL()&&buf.len-base!=off))','if((op.kind!=K_LABEL()&&textbuf.len<=off)||(op.kind==K_LABEL()&&textbuf.len!=off))')
replace('if(buf.len-base!=scratch.len){errs=errs+1;}','if(textbuf.len!=scratch.len){errs=errs+1;}')
replace('    if(errs!=0){free[i32](&labels);free[u8](&buf);return dex_empty();}',
'''    if(errs!=0){free[i32](&labels);free[u8](&buf);free[u8](&textbuf);return dex_empty();}
    let copied:i32=0;
    while(copied<textbuf.len){elf_eb(&buf,get[u8](textbuf,copied) as i32);copied=copied+1;}
    free[u8](&textbuf);''')
(native/'destination_checked_copy.syl').write_text('@import("destination_gen.syl")\n'+s)
