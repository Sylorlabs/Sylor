from pathlib import Path
import shutil
import subprocess
import sys
here=Path(__file__).resolve().parent
root,tests,work=map(lambda p:Path(p).resolve(),sys.argv[1:])
dex=tests/'native_elf_encode_destination'; prior=tests/'native_required_selection'; seed=root/'znc'
def run(cmd,cwd=None,limit=190):
    subprocess.run(cmd,cwd=cwd,check=True,timeout=limit)
run([sys.executable,'-B',dex/'prepare.py',root,work])
p=work/'zag-poc'; native=p/'selfhost/native'
run([sys.executable,'-B',here/'make_checked_copy.py',native])
run([sys.executable,'-B',tests/'native_cmov_backend/patch_backend.py',native])
run([sys.executable,'-B',prior/'patch_integration.py',native])
shutil.copyfile(tests/'native_zir_selection/zir_select.syl',native/'zir_select.syl')
run([sys.executable,'-B',prior/'extract.py',native])
run([sys.executable,'-B',prior/'make_fixture.py',tests/'native_zir_selection/stock_control.syl',p/'mixed.syl'])
(p/'tiny.syl').write_text("fn main() i32 { return 42; }\n")
(p/'branch.syl').write_text('fn safe(v:i32,d:i32)i32 { if(d==0){return 42;} return v/d; } fn main()i32{return safe(84,2); }\n')
for role in ('mixed','tiny','branch'):
    run([seed,'check',p/(role+'.syl'),'--strict','--no-zagd'],p)
shutil.copyfile(here/'bench.syl',native/'bench_dex.syl')
run(['timeout','-k','5s','165s',seed,'build','selfhost/native/bench_dex.syl','--no-analyze',
     '--no-zagd','--no-foreground-cache','-o','bench-dex'],p)
