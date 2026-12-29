from hashlib import sha256
from pathlib import Path
import subprocess,sys

here=Path(__file__).resolve().parent
pin,out=(Path(x).resolve() for x in sys.argv[1:3])
prior=here.parent/'native_direct_range'
assert subprocess.check_output(['git','-C',pin,'rev-parse','HEAD']).decode().strip()=='b287e04fe118595f577f877fae29f70bb87a8133'
assert sha256((pin/'znc').read_bytes()).hexdigest()=='498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef'
raw=(pin/'std/range.syl').read_bytes()
assert sha256(raw).hexdigest()=='1a61f7146d7dfb00a8be13e9b305f44636dc55d55a356765b3c9188b1ca34434'
out.mkdir();(out/'std').mkdir()
direct=(prior/'direct.syl').read_text()
start=direct.index('fn range_item_certified(')
body=direct[start:]
cut=body.index('    // Already exhausted at probe.')
setup='    let dist:RangeMagnitude=rdistance(stop,start);'
first='''    if(k==0){
        if(cap==0){return RangeNextI64{.status=3,.value=0,.index=0};}
        return RangeNextI64{.status=1,.value=start,.index=0};
    }
'''
assert body.count(setup)==1
small=body.replace('range_item_certified(','range_item_small(').replace(setup,first+setup)
divide=(body[:cut]+'''    let boundary:i32=range_first_excluded(dist,mag);
    return RangeNextI64{.status=2,.value=0,.index=boundary};
}
''').replace('range_item_certified(','range_item_one_div(').replace(setup,first+setup)
(out/'std/range.syl').write_text(raw.decode()+'\n'+direct+'\n'+(here/'quotient.syl').read_text()+'\n'+small+'\n'+divide)
p=(prior/'probe.syl').read_text()
p=p.replace('    return range_item_i64(start,stop,step,cap,k);','''    if(mode==2){return range_item_small(start,stop,step,cap,k);}
    if(mode==3){return range_item_one_div(start,stop,step,cap,k);}
    return range_item_i64(start,stop,step,cap,k);''')
(out/'probe.syl').write_text(p)
if "--sources-only" in sys.argv[3:]: sys.exit(0)
subprocess.run([pin/'znc','build','probe.syl','--strict','--no-analyze','--no-zagd','--no-foreground-cache','-o','probe'],
               cwd=out,check=True,timeout=90)
