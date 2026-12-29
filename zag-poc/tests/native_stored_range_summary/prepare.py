from pathlib import Path
import subprocess
import sys

here=Path(__file__).resolve().parent
pin,out=(Path(p).resolve() for p in sys.argv[1:3])
base=here.parent/'native_stored_checksum_fusion'
subprocess.run([sys.executable,base/'prepare.py',pin,out],check=True,timeout=120)
s=(out/'std/zlib_store.syl').read_text()
# Only clone the checked experimental roles; neither decoder nor baseline changes.
def function(name):
    start=s.index('fn '+name+'(')
    end=s.find('\nfn ',start)
    return s[start:end]+'\n'
two=function('zlib_store_encode_twopass'); fused=function('zlib_store_encode_fused')
assert fused.count('stored_fold_block(')==2
cases=[]
for k,wide in [('span',0),('chunk',1)]:
    man=function('stored_adler_in_blocks').replace('stored_adler_in_blocks','stored_adler_'+k)
    man=man.replace('stored_fold_block(out,src,at,n,ad,0)',f'stored_once(out,src,at,n,ad,0,{wide})')
    cases.append(man+two.replace('_encode_twopass(',f'_encode_{k}_two(').replace('stored_adler_in_blocks','stored_adler_'+k))
    cases.append(fused.replace('_encode_fused(',f'_encode_{k}_fused(').replace(
        'stored_fold_block(&bytes,input,offset,length,ad,1)',f'stored_once(&bytes,input,offset,length,ad,1,{wide})'))
(out/'std/zlib_store.syl').write_text(s+'\n'+(here/'range.syl').read_text()+'\n'+''.join(cases))
p=out/'probe.syl'; src=p.read_text()
needle='    return zlib_store_encode_fused(src);'
assert src.count(needle)==1
src=src.replace(needle,'''    if(role==3){return zlib_store_encode_fused(src);}
    if(role==4){return zlib_store_encode_span_two(src);}
    if(role==5){return zlib_store_encode_span_fused(src);}
    if(role==6){return zlib_store_encode_chunk_two(src);}
    return zlib_store_encode_chunk_fused(src);''').replace('role>3','role>7')
p.write_text(src)
subprocess.run([pin/'znc','build','probe.syl','--strict','--no-cache','--no-analyze','--no-zagd','-o','probe-new'],
               cwd=out,check=True,timeout=100)
