from pathlib import Path
p=Path('snapshot/selfhost/native/research_field_boxed.syl')
s=p.read_text()
old='''                put_num(shadow.facts.data[0].refused);
                return 0;'''
new='''                put_num(shadow.facts.data[0].refused);
                if(winner.decl!=decls.data[0]||shadow.facts.data[0].visited!=1||
                    shadow.facts.data[0].agree!=1||shadow.facts.data[0].refused!=0){return 4;}
                let bad:*Node=owner; // same exact site, formal, field, and strings; only struct Node differs
                let bad_mask:i32=flags(&cg,&env,n,f,pt,bad,1,raw,legacy);
                put_num(bad_mask);
                cg_zf_observe(&cg,&env,n,f,pt,bad,1,raw,legacy);
                put_num(shadow.facts.data[0].visited);
                put_num(shadow.facts.data[0].agree);
                put_num(shadow.facts.data[0].refused);
                if(bad_mask!=1019||shadow.facts.data[0].visited!=2||shadow.facts.data[0].agree!=1||
                    shadow.facts.data[0].refused!=1){return 5;}
                return 0;'''
assert s.count(old)==1
p.with_name('research_field_boxed_checked.syl').write_text(s.replace(old,new))
