"""Shared typed recurrence lowering with exact raw binding as temporary gate."""
import json,pathlib,sys,hashlib
from dataclasses import asdict
from contract import recognize,require
from authority import prove,trap_target
from proof import read,save,normalized_body
from audit import frames
def op(k,d=0,s=0,imm=0,disp=0,l=-1):return k,d,s,imm,disp,l
# These bind actual lowering coordinates, not recognizer names. Until a
# source-origin/typed-IR bridge exists we refuse any changed machine boundary.
BINDINGS={
 'post':dict(digests=['e5a7a29b522e9aece2f668ebabd420ee5d2827ca1569fc5367262b460065f75a'],lo=310,hi=479,header=-24,index=-64,acc=-72,bad=(35,48),abi='sret'),
 'pre':dict(digests=['843940be460ce6e0058273160cf95a45013348e1439e0e077eaf03028ae6fa70','6140581faf652989828eb30dec8a7dae1ca716b5398928cb51701350d3786350'],lo=355,hi=604,header=-24,index=-88,acc=-80,bad=(462,475),limit=-72,abi='sret'),
 'wrap':dict(digests=['ed5c708d24791ccb6786e7a878ceb1fd914d80cba08ec0ea87ad8552666c9c35'],lo=25,hi=129,header=-16,index=-32,acc=-24,bad=None,abi='scalar'),
}
def lower(raw,frame,contract):
    k=contract.profile;b=BINDINGS[k];s=frame[2];e=frame[3][-1][2];body=raw[s:e]
    calls=[r for r in body if r[0]==9]
    require(len(calls)==(1 if k=='pre' else 0),'call coverage')
    for r in calls:trap_target(raw,r[5])
    norm=[(*r[:5],-2) if r[0]==9 else r for r in body]
    require(normalized_body(norm) in b['digests'],'raw authority mismatch')
    evidence=prove(raw,s,e,frame[3],candidate=b['header'],abi=b['abi'],divisions=k=='pre')
    lo=s+b['lo'];hi=s+b['hi'];require(raw[lo][0]==0 and raw[hi][0]==0,'loop boundaries')
    oldhead=raw[lo][5];done=raw[hi][5]
    intern={r[5] for r in raw[lo:hi] if r[0]==0}
    require(not any(r[0] in range(9,17) and r[5] in intern for r in raw[:lo]+raw[hi:]),'outside ingress')
    bad=[];exit_labels={done}
    if b['bad']:
        p,q=b['bad'];bad=body[p:q]
        require(bad[0]==op(25,0,5,disp=-40) and bad[-1][0]==10,'bad result path')
        exit_labels.add(bad[-1][5])
    require(not any(r[0] in range(10,17) and r[5] not in intern|exit_labels for r in raw[lo:hi]),'unmodeled exit')
    fresh=max(r[5] for r in raw)+1
    fast,finish,fail,accept=fresh,fresh+1,fresh+2,fresh+3
    # Shared demand transformation: index exists only to advance a byte
    # address and observe i<len. Once the source extent proves i in [0,len],
    # carry cursor and end instead. Equality is valid for monotone one-byte
    # steps across one valid, nonwrapping object; no integer address ordering.
    # R8 cursor, RDX end, RAX accumulator, R11 byte, RDI base.
    seq=[op(23,8,5,disp=b['header']),op(23,2,8,disp=8),op(23,8,8)]
    if k=='wrap':
        # valid i32 iteration extent guard; if outside the proven range, use
        # the intact old loop, original frame state unchanged.
        seq += [op(28,2,imm=0),op(13,l=oldhead),op(28,2,imm=2147483647),op(15,l=oldhead)]
    seq += [op(3,2,8),op(23,1,5,disp=b['index']),op(3,8,1),
            op(23,0,5,disp=b['acc']),op(1,7,imm=contract.base)]
    if k=='post':seq += [op(1,10,imm=contract.limit)]
    if k=='pre':
        seq += [op(1,10,imm=contract.quotient),op(23,9,5,disp=b['limit']),op(27,9,imm=contract.quotient*contract.base)]
    seq += [op(0,l=fast),op(6,8,2),op(11,l=finish),op(79,11,8)]
    if k!='wrap':
        seq += [op(27,11,imm=contract.offset),op(28,11,imm=0),op(13,l=fail),op(28,11,imm=9),op(15,l=fail)]
    if k=='pre':
        seq += [op(6,0,10),op(15,l=fail),op(13,l=accept),op(6,11,9),op(15,l=fail),op(0,l=accept)]
    # In the modular profile x86 multiply/add wrap modulo 2^64. Projecting
    # low 31 bits commutes with every update, so no per-step i32 truncation
    # or sign extension is required. Original exit mask is retained.
    seq += [op(5,0,7),op(3,0,11)]
    if k=='post':seq += [op(6,0,10),op(15,l=fail)]
    seq += [op(26,8,imm=1),op(10,l=fast),op(0,l=finish),op(24,5,0,disp=b['acc']),op(10,l=done)]
    if k!='wrap':seq += [op(0,l=fail),*bad]
    if k=='wrap':seq+=raw[lo:hi]  # guarded legacy fallback
    result=raw[:lo]+seq+raw[hi:]
    return result,dict(contract=asdict(contract),authority=evidence,region=[lo,hi],old_records=hi-lo,new_records=len(seq),fast_label=fast,finish_label=finish,legacy_fallback=k=='wrap')
def run(rawpath,logpath,astpath,func,out):
    raw=read(rawpath);fns=json.loads(astpath.read_text())['decls']
    f=next(f for f in fns if f.get('kind')=='fn_decl' and f.get('name')==func)
    c=recognize(f)
    # Module qualification is an explicit capture identity, not recognizer.
    f=next(f for f in frames(logpath.read_text()) if f[0]==func or f[0]=='map__'+func)
    new,e=lower(raw,f,c);save(out,new)
    e.update(raw_sha256=hashlib.sha256(rawpath.read_bytes()).hexdigest(),transformed_sha256=hashlib.sha256(out.read_bytes()).hexdigest())
    return e
if __name__=='__main__':
    a,b,c,d,e=sys.argv[1:]
    print(json.dumps(run(pathlib.Path(a),pathlib.Path(b),pathlib.Path(c),d,pathlib.Path(e)),indent=2))
