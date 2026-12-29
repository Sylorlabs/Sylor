from pathlib import Path
import subprocess,sys
here=Path(__file__).resolve().parent
pin,out=(Path(p).resolve() for p in sys.argv[1:3])
prior=here.parent/'native_utf8_ascii_proof'
subprocess.run([sys.executable,prior/'prepare.py',pin,out],check=True)
s=(here/'direct.syl').read_text()
step = '''if(size-i>=8&&cap-count>=8){
                let word:*i64=(ptr+i) as *i64;
                if((word[0]&mask)==0){i=i+8;count=count+8;continue;}
            }'''
def clone(name,pre,post):
    return s.replace('DIRECT','utf8_project_'+name).replace('PRE',pre).replace('POST',post)
direct=clone('plain','','')
direct+=clone('group',step,'')
direct+=clone('lead','',step.replace('if(size-i','if(b0<128&&size-i'))
p=out/'std/utf8.syl';p.write_text(p.read_text()+'\n'+direct)
p=out/'probe.syl';h=p.read_text()
k='    return utf8_validate_bounded(s,cap);'
assert h.count(k)==1
p.write_text(h.replace(k,'''    if(r==3){return utf8_project_plain(s,cap);}
    if(r==4){return utf8_project_group(s,cap);}
    if(r==5){return utf8_project_lead(s,cap);}
'''+k))
p=out/'pages.syl';h=p.read_text()
k='let a:Utf8Validation=utf8_validate_ascii8(s,cap);'
assert h.count(k)==1
p.write_text(h.replace(k,k+'''
            let x:Utf8Validation=utf8_project_group(s,cap);
            let y:Utf8Validation=utf8_project_lead(s,cap);
            if(a.status!=x.status||a.scalar_count!=x.scalar_count||a.error_offset!=x.error_offset||
               a.status!=y.status||a.scalar_count!=y.scalar_count||a.error_offset!=y.error_offset){return 10;}'''))
for f in ('probe.syl','pages.syl'):
    subprocess.run([pin/'znc','build',f,'--strict','--no-cache','--no-analyze','--no-zagd','-o',Path(f).stem],
                   cwd=out,check=True,timeout=100)
