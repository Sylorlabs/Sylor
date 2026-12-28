"""Experimental contract-to-native compiler. Run from repository root."""
import argparse
import json
import pathlib
import struct
import subprocess
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
PAIR = struct.Struct("<2q")
RECORD = struct.Struct("<4q")
WORD = struct.Struct("<q")
OBSERVERS = {"aggregate": 0, "first": 1, "rank": 2}
PREFERENCES = {"replay": 0, "prefer-events": 1, "tree": 2, "blocks": 3}


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate property: {key}")
        obj[key] = value
    return obj


def normalize(raw):
    if not isinstance(raw, dict) or set(raw)-{"width", "rows", "observe", "prefer", "event"}:
        raise ValueError("expected width, rows, observe and optional prefer/event")
    width, rows = raw.get("width"), raw.get("rows")
    if type(width) is not int or not 1 <= width <= 1024:
        raise ValueError("width must be an integer in [1,1024]")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 16:
        raise ValueError("expected 1 through 16 transition rows")
    for row in rows:
        if not isinstance(row, list) or len(row) != 2 or any(
                type(x) is not int or not 0 <= x <= 3 for x in row):
            raise ValueError("expected two packed atomic results per symbol, each in [0,3]")
    observe, prefer = raw.get("observe"), raw.get("prefer", "replay")
    if not isinstance(observe,str) or observe not in OBSERVERS:
        raise ValueError("unknown observation")
    if not isinstance(prefer,str) or prefer not in PREFERENCES:
        raise ValueError("unknown preference")
    mode = raw.get("event", "change")
    if mode not in ("change", "explicit"):
        raise ValueError("unknown event semantics")
    flags = OBSERVERS[observe] | (4 if mode=="explicit" else 0)
    return (width, tuple(tuple(row) for row in rows), flags, PREFERENCES[prefer])


def native_build(znc, path, output):
    subprocess.run([znc,"--analyze-strict","--no-foreground-cache","--no-zagd",
                    str(path),"-o",str(output)],check=True,timeout=30)


def source_parts():
    kernels = (HERE/"native.zag").read_text()
    checker = (HERE/"contract.zag").read_text()
    return kernels, checker


def build_checker(znc, temp):
    kernels, checker = source_parts()
    path = temp/"check.zag"
    path.write_text(kernels.split("fn main()",1)[0]+checker)
    out = temp/"check"
    native_build(znc, path, out)
    return out


def check_plan(checker, contract):
    width, rows, observe, prefer = contract
    data = RECORD.pack(len(rows), observe, prefer, width)
    data += b"".join(PAIR.pack(*row) for row in rows) + RECORD.pack(0,0,0,0)
    run = subprocess.run([checker],input=data,capture_output=True,timeout=10)
    if run.returncode == 3:
        raise ValueError("native checker rejected atomic semantics or initial identity")
    if run.returncode or run.stdout not in tuple(WORD.pack(i) for i in range(4)):
        raise RuntimeError("native checker failed without an admitted plan")
    return WORD.unpack(run.stdout)[0]


WRAPPER = """
fn run(words:*i64) i32 {
    let tape:*i64=_zag_malloc(@STORAGE@) as *i64;
    if(tape==null as *i64){return 7;}
    @INIT@
    words[0]=@PLAN@;
    let rc:i32=0;
    if(exact_io(1,words as i64,8)==0){rc=6;}
    while(rc==0){
        if(exact_io(0,words as i64,32)==0){rc=2;break;}
        if(words[0]==0){break;}
        if(words[0]==1){
            let idx:i64=words[1];let symbol:i64=words[2];
            if(idx<0||idx>=@WIDTH@||symbol<0||symbol>=@ALPHABET@){rc=4;break;}
            @EDIT@
        }else if(words[0]==2){
            let state:i64=words[3];
            if(state<0||state>1){rc=4;break;}
            @QUERY@
            if(exact_io(1,words as i64,@OUT@)==0){rc=6;break;}
        }else{rc=4;break;}
    }
    _zag_free(tape);
    return rc;
}
fn main() i32 {
    let words:*i64=_zag_malloc(32) as *i64;
    if(words==null as *i64){return 7;}
    let result:i32=run(words);
    _zag_free(words);
    return result;
}
"""


def between(text, start, end):
    assert text.count(start) == text.count(end) == 1, (start,end)
    a, b = text.index(start), text.index(end)
    assert a < b
    return text[a:b]


def lookup(rows, event=False):
    # Only decimal integers from the already checked table reach source text.
    if event:
        cases = [(a&1) if (a&1)==(b&1) else -1 for a,b in rows]
        head = "fn classify(symbol:i64) i64 {"
        lines = [f"    if(symbol=={i}){{return {v};}}" for i,v in enumerate(cases)]
    else:
        head = "fn row_at(symbol:i64,state:i64) i64 {"
        lines = [f"    if(symbol=={i}){{if(state==0){{return {a};}}return {b};}}"
                 for i,(a,b) in enumerate(rows)]
    return "\n".join((head,*lines,"    return -1;","}",""))


def lower(contract, plan):
    width, rows, flags, _ = contract
    observe=flags&3
    kernels, checker = source_parts()
    support = between(kernels,"fn exact_io(","fn main()")
    rank = "1" if observe == 1 else "words[1]"
    if plan == 1:
        # The existing bitset reconstructs counts from state changes.
        if observe or any((a&1,b&1)==(1,0) or a not in (0,3) or b not in (1,2)
                          for a,b in rows):
            raise ValueError("inconsistent bitset admission")
        support += between(kernels,"fn edge(","// Contract probe:") + lookup(rows,event=True)
        storage = 272
        init = "let i:i64=0;while(i<34){tape[i]=0;i=i+1;}"
        edit = "edit_event(tape,idx,classify(symbol));"
        query = "words[0]=query_event(tape,state);"
    elif plan == 2:
        support += between(kernels,"fn join(","fn transfer(") + lookup(rows)
        storage = 32768
        init = """let i:i64=0;
            while(i<1024){tape[(1024+i)*2]=0;tape[(1024+i)*2+1]=1;i=i+1;}
            i=1023;while(i>0){rebuild(tape,i);i=i-1;}"""
        edit = """let node:i64=1024+idx;
            let a:i64=row_at(symbol,0);let b:i64=row_at(symbol,1);
            if(tape[2*node]!=a||tape[2*node+1]!=b){
                tape[2*node]=a;tape[2*node+1]=b;
                node=node/2;while(node>0){rebuild(tape,node);node=node/2;}
            }"""
        query = "words[0]=tape[2+state];"
        if observe:
            support += between(checker,"fn ranked_change(","// begin word-block candidate")
            query += f"words[1]=ranked_change(tape,state,{rank},words[0]);"
    elif plan == 3:
        support += between(kernels,"fn join(","fn rebuild(") + lookup(rows)
        support += between(checker,"// begin word-block candidate","// end word-block candidate")
        storage = 1280
        init = "block_init(tape);"
        edit = "block_update(tape,idx,row_at(symbol,0),row_at(symbol,1));"
        query = "words[0]=tape[98+state];"
        if observe:
            query += f"words[1]=block_rank(tape,state,{rank},words[0]);"
    elif plan == 0:
        support += lookup(rows)
        storage = width*8
        init = f"let i:i64=0;while(i<{width}){{tape[i]=0;i=i+1;}}"
        edit = "tape[idx]=symbol;"
        extra = ""
        if observe:
            extra = f"let rank:i64={rank};let where:i64=-1;"
        query = extra + f"""let i:i64=0;let s:i64=state;let count:i64=0;
            while(i<{width}){{
                let row:i64=row_at(tape[i],s);
                let c:i64=row/2;
                {"if(c!=0&&count+c==rank){where=i;}" if observe else ""}
                count=count+c;s=row&1;i=i+1;
            }}
            words[0]=2*count+s;
            {"words[1]=where;" if observe else ""}"""
    else:
        raise ValueError("invalid plan")
    slot = {"STORAGE":storage,"INIT":init,"PLAN":plan,"WIDTH":width,"ALPHABET":len(rows),
            "EDIT":edit,"QUERY":query,"OUT":16 if observe else 8}
    body = WRAPPER
    for k,v in slot.items():
        body = body.replace(f"@{k}@",str(v))
    return support+body


def build_contract(znc, checker, raw, out, temp):
    if out.exists() or out.is_symlink():
        raise ValueError("output already exists; refusing to replace it")
    contract = normalize(raw)
    plan = check_plan(checker,contract)
    source = lower(contract,plan)
    with tempfile.TemporaryDirectory(dir=temp) as work:
        src = pathlib.Path(work)/"residual.zag"
        src.write_text(source)
        # A same-filesystem hard link publishes a fully built file, refuses replacement.
        with tempfile.TemporaryDirectory(dir=out.parent) as stage:
            binary = pathlib.Path(stage)/"candidate"
            native_build(znc,src,binary)
            out.hardlink_to(binary)
    return plan,source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("contract", type=pathlib.Path)
    parser.add_argument("-o","--output",type=pathlib.Path,required=True)
    parser.add_argument("--znc",default="./znc")
    a = parser.parse_args()
    try:
        if a.contract.stat().st_size>16384:
            raise ValueError("contract descriptor exceeds 16 KiB")
        raw = json.loads(a.contract.read_text(),object_pairs_hook=unique_object)
        with tempfile.TemporaryDirectory() as work:
            temp = pathlib.Path(work)
            checker = build_checker(a.znc,temp)
            plan,_ = build_contract(a.znc,checker,raw,a.output,temp)
        print(f"emitted plan {plan} to {a.output}")
    except (ValueError,OSError,RuntimeError,subprocess.SubprocessError) as e:
        parser.exit(2,f"error: {e}\n")


if __name__=="__main__":
    main()
