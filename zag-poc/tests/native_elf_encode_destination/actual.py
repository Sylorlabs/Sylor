"""Re-run the previously published exact compiler frontend/extracted lowerer."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
here=Path(__file__).parent
root,kit,work=map(lambda p:Path(p).resolve(),sys.argv[1:])
native=work/'zag-poc/selfhost/native'
os_python=sys.executable
def run(argv,*,timeout=120):
    subprocess.run(argv,cwd=work/'zag-poc',check=True,timeout=timeout)
prior=kit/'native_required_selection'
run([os_python,'-B',kit/'native_cmov_backend/patch_backend.py',native])
run([os_python,'-B',prior/'patch_integration.py',native])
(native/'zir_select.syl').write_bytes((kit/'native_zir_selection/zir_select.syl').read_bytes())
run([os_python,'-B',prior/'extract.py',native])
expanded=work/'zag-poc/expanded.syl'
run([os_python,'-B',prior/'make_fixture.py',kit/'native_zir_selection/stock_control.syl',expanded])
source=(kit/'native_encode_once/encode_actual_probe.syl').read_text().replace('@import("encode_once.syl")','@import("destination_gen.syl")')
pos=source.index('fn verify(')
end=source.index('fn main()',pos)
source=source[:pos]+(here/'actual_verify.syl').read_text()+'\n'+source[end:]
(native/'actual_destination.syl').write_text(source)
seed=root/'znc'
run([seed,'check','expanded.syl','--strict','--no-zagd'])
run(['timeout','-k','5s','155s',seed,'build','selfhost/native/actual_destination.syl','--no-zagd',
     '--no-analyze','--no-foreground-cache','-o','actual-dex'],timeout=165)
outputs=[work/'zag-poc'/f'dex-{label}' for label in ('raw','rank','clamp')]
run([work/'zag-poc/actual-dex',expanded,*outputs],timeout=60)
expected={line.split()[1].replace('expanded-','dex-'):line.split()[0]
          for line in (prior/'observed.sha256').read_text().splitlines() if line.strip()}
for f in outputs:
    digest=sha256(f.read_bytes()).hexdigest()
    assert digest==expected[f.name],(f,digest)
    print(f.name,digest,flush=True)
    r=subprocess.run([f],capture_output=True,timeout=5)
    assert r.returncode==42 and not r.stdout and not r.stderr,(f,r)
