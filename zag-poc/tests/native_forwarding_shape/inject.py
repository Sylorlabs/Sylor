from pathlib import Path
import subprocess,sys
p=Path(sys.argv[1])
here=Path(__file__).resolve().parent
subprocess.run([sys.executable,here.parent/'native_forwarding_codegen/inject.py',p],check=True)
s=p.read_text()
a=s.index('                                            let allowed:i32=')
b=s.index('                                            if(allowed==1',a)
s=s[:a]+'''                                            let allowed:i32=0;
                                            if(n.local_signature.len==0){
                                                allowed=srt_shape_admit(cg,env,syms,r.expr,c,n.name,rty,nf);
                                            }
'''+s[b:]
s=s.replace('This probe is invoked only for a generated, frozen root and provider.',
            'Research-only structural admission; no general destination-escape proof.')
p.write_text(s+'\n'+(here/'shape.syl').read_text())
