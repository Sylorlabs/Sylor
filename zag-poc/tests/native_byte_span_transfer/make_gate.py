from pathlib import Path
import sys
p=Path(__file__).resolve().parent.parent/'native_checked_copy_window/copy_gate.syl'
s=p.read_text()
lo=s.index('fn ci_copy('); hi=s.index('fn ci_loop(',lo)
s=s[:lo]+'''fn ci_copy(n:*Node,p:[]u8,d:[]u8,q:[]u8,s:[]u8,i:[]u8)i32{
    switch(n.*){
        .assign=>|x| {
            if(ci_index(x.*.target,p,d,i)!=1){return 0;}
            let rhs:*Node=x.*.expr;
            switch(rhs.*){
                .bin=>|y| {
                    if(ci_index(y.*.l,q,s,i)!=1){return 0;}
                    if(@strEq(y.*.op,"^")&&ci_num(y.*.r,"165")==1){return 1;}
                    if(@strEq(y.*.op,"&")&&ci_num(y.*.r,"31")==1){return 2;}
                    return 0;
                }
                else=>{return 0;}
            }
        }
        else=>{return 0;}
    }
}
'''+s[hi:]
old='''            if(ci_copy(b.data[0],p,d,q,s,i)!=1){return 0;}
            return ci_increment(b.data[1],i);'''
new='''            if(ci_increment(b.data[1],i)!=1){return 0;}
            return ci_copy(b.data[0],p,d,q,s,i);'''
assert s.count(old)==1
s=s.replace(old,new)
old='''    if(ci_loop(f.body.data[1],params.data[0].name,params.data[1].name,
               params.data[2].name,params.data[3].name,params.data[4].name,local)!=1){return 0;}
    return 1;'''
assert s.count(old)==1
s=s.replace(old,'''    return ci_loop(f.body.data[1],params.data[0].name,params.data[1].name,
               params.data[2].name,params.data[3].name,params.data[4].name,local);''')
old='''        .fn_decl=>|x| {if(ci_check(x.*,unit,src)!=1){return 6;}
            _zag_println(x.*.name);return 0;}'''
assert s.count(old)==1
s=s.replace(old,'''        .fn_decl=>|x| {let kind:i32=ci_check(x.*,unit,src);
            if(kind==0){return 6;}
            if(kind==1){_zag_print("xor ");}else{_zag_print("and ");}
            _zag_println(x.*.name);return 0;}''')
Path(sys.argv[1]).write_text(s)
