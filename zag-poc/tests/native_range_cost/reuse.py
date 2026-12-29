from pathlib import Path
import sys
out=Path(sys.argv[1])
p=out/'std/range.syl'
text=p.read_text()
begin=text.index('fn range_item_one_div(')
body=text[begin:]
old='if(rmember(mag,dist,probe)==1){'
new=('let product:RangeMagnitude=rproduct(mag,probe);\n'
     '    if(product.hi<dist.hi||(product.hi==dist.hi&&product.lo<dist.lo)){')
assert body.count(old)==1 and body.count('        let product:RangeMagnitude=rproduct(mag,k);\n')==1
body=body.replace(old,new).replace('        let product:RangeMagnitude=rproduct(mag,k);\n','')
p.write_text(text+'\n'+body.replace('fn range_item_one_div(','fn range_item_reuse('))
p=out/'probe.syl'
src=p.read_text()
mark='    if(mode==3){'
assert src.count(mark)==1
p.write_text(src.replace(mark,'    if(mode==4){return range_item_reuse(start,stop,step,cap,k);}\n'+mark))
