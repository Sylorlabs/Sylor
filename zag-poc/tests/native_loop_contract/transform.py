"""Exact source-bound loop region -> native state recurrence; not a general matcher."""
import pathlib,sys,json,hashlib
from proof import read,save,prove,normalized_body,PROVIDER_BODY_SHA,require
from audit import frames
def op(k,d=0,s=0,imm=0,disp=0,l=-1):return k,d,s,imm,disp,l
def transform(raw,f,mode):
    start=f[2];end=f[3][-1][2];body=raw[start:end]
    require(normalized_body(body)==PROVIDER_BODY_SHA,'changed provider authority')
    _,proof=prove(raw,start,end,f[3])
    # The exact normalized body gives stable relative region indices. Region
    # contains initialization and loop, exit label untouched. Source liveness:
    # after loop only magnitude (-72) and sign (-56) are read; invalid exits
    # use already initialized bad result and saved sret, then shared cleanup.
    lo=start+306; hi=start+479
    require(raw[lo]==op(1,0,imm=0) and raw[hi][0]==0,'region bounds')
    loop=raw[lo+4][5];done=raw[hi][5]
    require(raw[lo+4][0]==0,'header')
    internal={r[5] for r in raw[lo:hi] if r[0]==0}
    require(not any(r[0] in range(9,17) and r[5] in internal for r in raw[:lo]+raw[hi:]),'external ingress to replaced region')
    require(not any(r[0] in range(9,17) and r[5] not in internal|{done,raw[start+47][5]} for r in raw[lo:hi]),'unmodeled exit')
    # Original bad-result return sequence at +35..+47 has no labels;
    # copies the two words in original order and jumps to shared cleanup.
    bad=body[35:48]
    require(bad[0]==op(25,0,5,disp=-40) and bad[-1][0]==10,'bad exit shape')
    new_label=max(r[5] for r in raw)+1
    fail=new_label; finish=new_label+1
    # State: RCX index, RDX len, R8 data cursor, RAX accumulated i64,
    # R11 digit, RDI ten, R10 bound. All caller-saved; no calls or syscalls
    # in the admitted successful range. Existing callee-saved assignments stay.
    seq=[op(23,8,5,disp=-24),op(23,2,8,disp=8),op(23,8,8),
         op(23,1,5,disp=-64),op(3,8,1),op(1,0,imm=0),
         op(1,7,imm=10),op(1,10,imm=2147483648)]
    if mode=='extent':
        # Exact source: canonical first nonzero unless positive singleton 0.
        # More than ten significant digits cannot fit signed i32. No fault /
        # volatile reads in the declared valid borrowed ordinary slice.
        seq += [op(2,11,2),op(4,11,1),op(28,11,imm=10),op(15,l=fail)]
    seq += [op(0,l=loop),op(6,1,2),op(16,l=finish),
            op(79,11,8),op(27,11,imm=48),op(28,11,imm=0),op(13,l=fail),
            op(28,11,imm=9),op(15,l=fail),op(5,0,7),op(3,0,11)]
    if mode=='loop':seq += [op(6,0,10),op(15,l=fail)]
    seq += [op(26,1,imm=1),op(26,8,imm=1),op(10,l=loop),op(0,l=finish)]
    if mode=='extent':seq += [op(6,0,10),op(15,l=fail)]
    seq += [op(24,5,0,disp=-72),op(10,l=done),op(0,l=fail),*bad]
    result=raw[:lo]+seq+raw[hi:]
    proof.update(mode=mode,region_start=lo,region_end=hi,old_region_records=hi-lo,new_region_records=len(seq),normal_exit=done,fail=fail,finish=finish)
    return result,proof
if __name__=='__main__':
    inp,log,out=map(pathlib.Path,sys.argv[1:4]);mode=sys.argv[4]
    require(mode in ('loop','extent'),'mode')
    orig=read(inp);f=next(f for f in frames(log.read_text()) if f[0]=='ztp_parse_i32')
    new,e=transform(orig,f,mode);save(out,new)
    e.update(original_sha256=hashlib.sha256(inp.read_bytes()).hexdigest(),output_sha256=hashlib.sha256(out.read_bytes()).hexdigest())
    print(json.dumps(e,indent=2))
