from pathlib import Path
p=Path('selfhost/native/peephole_source_probe.zag')
s=p.read_text()
source='fn main() i32 {\n    let file:[]u8=_zag_arg(1);'
assert s.count(source)==1
s=s.replace(source,'fn compile_probe(file:[]u8, output:[]u8, mode:[]u8) i32 {',1)
assert s.count('_zag_arg(3)')==1 and s.count('_zag_arg(2)')==1
s=s.replace('_zag_arg(3)','mode').replace('_zag_arg(2)','output')
s+='''\nfn main() i32 {
    if(_zag_argc()==8 && @strEq(_zag_arg(1),"--repeat")){
        let i:i32=2;
        while(i<8){
            let result:i32=compile_probe(_zag_arg(i),_zag_arg(i+1),"owned");
            if(result!=0){return result;}
            i=i+2;
        }
        return 0;
    }
    return compile_probe(_zag_arg(1),_zag_arg(2),_zag_arg(3));
}
'''
p.write_text(s)
