#!/usr/bin/env python3
"""Finite source-family admission: one private complete parse and one eager key."""
import hashlib
import json
import re
from pathlib import Path

HERE=Path(__file__).resolve().parent
HEAD="b287e04fe118595f577f877fae29f70bb87a8133"
SEED="498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"
FAMILY="f8604c9cb85f1e4b3264d7343dcd2f542c849ee5cb674e5aec8ff97a13290d90"
PINS={
    "std/config_flat.syl":"b9a34094bc0c376695ba0786ce7f84effcc74594009fd984f586a4cae2ad0979",
    "std/list.syl":"002fb4dbf7bf302668ded758adac25c88dfca98b24b61f059e5a3cd9bf470608",
    "std/rt.syl":"c177d853c704b820b2301354425d64477f2d2b004eece1bee99c79ffd8bb90ec",
    "sylor.mod":"fafd4ad53afaa3bfcbfd2cab60f02d610e0f9c3940dcfbf72bd7226aaf3927b9",
}
CONTRACT={
    "schema":1,"caller":"cfg_closed",
    "producer":"std/config_flat.syl::config_flat_parse_bounded",
    "lookup":"std/config_flat.syl::config_flat_find",
    "selection":"one_eager_query_after_complete_success",
    "observes":["ok","code","count","error_line","found","value_bytes"],
    "output_table":"private_until_free","input_and_query":"unchanged_through_report",
    "workspace_allocation":"preserve_original",
}
PAT=re.compile(r'[ \t\r\n]+|//[^\n]*|"(?:[^"\\\n\r])*"|@?[A-Za-z_][A-Za-z_0-9]*|[0-9]+|!=|==|<=|>=|&&|\|\||[{}\[\]().;=+*:/<>,\-&!]')


class Refusal(Exception):
    pass


def require(ok,why):
    if not ok: raise Refusal(why)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False)


def parse_contract(raw):
    def pairs(items):
        out={}
        for k,v in items:
            require(k not in out,"duplicate_contract_key")
            out[k]=v
        return out
    require(len(raw)<=4096,"contract_limit")
    return json.loads(raw,object_pairs_hook=pairs)


def tokens(raw):
    require(len(raw)<=32768 and raw.isascii() and b"\0" not in raw,"source_ascii_limit")
    text=raw.decode("ascii")
    out=[]
    pos=0
    while pos<len(text):
        m=PAT.match(text,pos)
        require(m is not None,"unsupported_syntax")
        s=m[0]
        if s[0] not in " \t\r\n" and not s.startswith("//"):
            out.append((s,m.start(),m.end()))
        pos=m.end()
    return text,out


def snapcheck(modules):
    require(set(modules)==set(PINS),"resolved_closure_not_exact")
    for name in PINS:
        require(digest(modules[name])==PINS[name],"changed_dependency:"+name)


def token_sig(toks):
    return [v[0] for v in toks]


def loc(toks,snippet):
    pat=token_sig(tokens(snippet.encode())[1])
    sig=token_sig(toks)
    starts=[i for i in range(len(toks)-len(pat)+1) if sig[i:i+len(pat)]==pat]
    require(len(starts)==1,"ambiguous_source_site")
    i=starts[0]
    return toks[i][1],toks[i+len(pat)-1][2]


STOCK_TAIL="""let r:ConfigFlatParseResult=config_flat_parse_bounded(input,entries.data,cap);
    let v:ConfigFlatValue=ConfigFlatValue{.found=0,.value=""};
    if(r.ok==1) { v=config_flat_find(entries.data,r.count,query); }"""

REPLACEMENT="""let result:CfgBoundDemand=cfg_bound_parse(input,entries.data,cap,query);
    let r:ConfigFlatParseResult=ConfigFlatParseResult{
        .ok=result.ok,.code=result.code,.count=result.count,.error_line=result.error_line,
    };
    let v:ConfigFlatValue=ConfigFlatValue{.found=result.found,.value=result.value};"""

PLAN_TYPES="""
struct CfgBoundDemand { ok:i32, code:i64, count:i32, error_line:i32, found:i32, value:[]u8 }
fn cfg_bound_failure(code:i64,line:i32)CfgBoundDemand {
    return CfgBoundDemand{.ok=0,.code=code,.count=0,.error_line=line,.found=0,.value=""};
}
"""


def provider_plan(raw):
    text=raw.decode("ascii")
    start=text.index("fn config_flat_parse_bounded(")
    stop=text.index("\nfn config_flat_find(",start)
    body=text[start:stop]
    def change(old,new,count=1):
        nonlocal body
        require(body.count(old)==count,"producer_anchor_mismatch")
        body=body.replace(old,new)
    change("""fn config_flat_parse_bounded(input: []u8, entries: *ConfigFlatEntry,
                             entry_capacity: i32) ConfigFlatParseResult {""",
           """fn cfg_bound_parse(input: []u8, entries: *ConfigFlatEntry,
                   entry_capacity: i32, query: []u8) CfgBoundDemand {""")
    # Keep the original null/invalid-cap and input-extent failures first.
    change("config_flat_failure(","cfg_bound_failure(",6)
    change("    let count: i32 = 0;", """    let valid_request: i32 = config_flat_key_valid(query);
    let found: i32 = 0;
    let selected: []u8 = "";
    let count: i32 = 0;""")
    change("""            entries[count].value = value;
            entries[count].line = line_number;""","""            if (valid_request == 1 && found == 0 && @strEq(key,query)) {
                found = 1;
                selected = value;
            }""")
    change("""    return ConfigFlatParseResult{
        .ok = 1, .code = config_flat_status_ok(), .count = count,
        .error_line = 0,
    };""","""    return CfgBoundDemand{
        .ok = 1, .code = config_flat_status_ok(), .count = count,
        .error_line = 0, .found = found, .value = selected,
    };""")
    return PLAN_TYPES+body


def bind(raw, spec, modules):
    snapcheck(modules)
    require(canonical(parse_contract(spec))==canonical(CONTRACT),"unsupported_observation_contract")
    family=(HERE/"family.spec").read_bytes()
    require(digest(family)==FAMILY,"trusted_family_changed")
    _,rt=tokens(raw)
    require(token_sig(rt)==token_sig(tokens(family)[1]),"closed_caller_not_same_tokens")
    begin,end=loc(rt,STOCK_TAIL)
    text=raw.decode("ascii")
    provider=modules["std/config_flat.syl"]
    return {
      "caller_sha256":digest(raw),"closure_sha256":PINS.copy(),"family_sha256":FAMILY,
      "direct_parse":"std/config_flat.syl::config_flat_parse_bounded",
      "direct_find":"std/config_flat.syl::config_flat_find",
      "workspace":"fresh make[ConfigFlatEntry](128), original extent, key prefix then terminal free",
      "query":"unchanged eager argv value, sole lookup on complete success",
      "visibility":"only status/count/line/found/value copied to complete report before input free",
      "origin_sites":{"consumer_start":begin,"consumer_stop":end,
        "producer_byte_offset":provider.index(b"fn config_flat_parse_bounded("),
        "find_byte_offset":provider.index(b"fn config_flat_find(")},
      "precedence":["null_or_bad_capacity","input_limit","malformed","duplicate","capacity","complete_success"],
      "generated_projection_sha256":digest(provider_plan(provider).encode()),
    }


def render(raw,spec,modules,proof):
    expect=bind(raw,spec,modules)
    require(canonical(proof)==canonical(expect),"certificate_does_not_bind")
    site=proof["origin_sites"]
    return (raw[:site["consumer_start"]]+REPLACEMENT.encode()+raw[site["consumer_stop"]:]
            +b"\n"+provider_plan(modules["std/config_flat.syl"]).encode())


def choose(raw,spec,modules,stock=False):
    if stock: return raw,{"decision":"stock","reason":"opt_out"}
    try:
        proof=bind(raw,spec,modules)
        return render(raw,spec,modules,proof),{"decision":"selected","certificate":proof}
    except (Refusal,ValueError) as e:
        return raw,{"decision":"stock","reason":str(e)}
