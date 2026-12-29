"""Build a separate measured-allocation image; never use it for timing."""
import shutil
from pathlib import Path
import subprocess
import sys
here=Path(__file__).resolve().parent
source,new=map(lambda p:Path(p).resolve(),sys.argv[1:3])
new.mkdir()
builder=new/'recipe'
builder.mkdir()
shutil.copyfile(here/'build.py',builder/'build.py')
p=here.joinpath('probe.syl').read_text()
start=p.index('    let os0:i64=',p.index('    let t:CsvPhase=reset_phase();',p.index('_zag_free(_zag_slice_ptr(input));return 0;\n    }',p.index('if(dig==1)'))))
end=p.index('    field(t.encode_count)',start)
p=p[:start]+'''    let alloc0:i64=_zag_allocator_allocation_count();
    let live0:i64=_zag_allocator_live_bytes();
    csv_phase(&t,fwd,input,ib,rs,cs,fs,os,nl,reps);
    let alloc1:i64=_zag_allocator_allocation_count();
    let live1:i64=_zag_allocator_live_bytes();
    field(alloc1-alloc0);field(live1-live0);field(reps as i64);field(t.parse_count);
'''+p[end:]
(builder/'probe.syl').write_text(p)
subprocess.run([sys.executable,'-B',str(builder/'build.py'),str(source),str(new/'bin'),'--cpu',sys.argv[3]],check=True)
