#!/usr/bin/env python3
"""Actual compact CST parser pair, with only source-bound fact movement."""
import hashlib
from pathlib import Path

HERE=Path(__file__).resolve().parent
PIN="b287e04fe118595f577f877fae29f70bb87a8133"
SEED="498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"
PARSE="25d2dab0bdeb18129939468292d6f3b70b93aaf0327355be79f461e1630afdf8"


def sha(raw):return hashlib.sha256(raw).hexdigest()


def require(ok,why):
    if not ok:raise ValueError(why)


def rep(s,a,b):
    require(s.count(a)==1,(a,s.count(a)))
    return s.replace(a,b)


SEARCH_BEGIN="""let lo0:i32=0;let hi0:i32=p.*.compact_cst.tokens.len;let lo:i32=lo0;let hi:i32=hi0;
    while(lo<hi){
        let mid:i32=lo+(hi-lo)/2;let tok:ZsCstToken=p.*.compact_cst.tokens.data[mid];
        if(tok.byte_end<=%s){lo=mid+1;}else{hi=mid;}
    }"""
TRACE="""fn cst_probe_count(lane:[]u8,hops:i32)void {
    _zag_print("W|");_zag_print(lane);_zag_print("|");
    let s:[]u8=_zag_i64_to_str(hops as i64);_zag_println(s);_zag_str_free(s);
}
"""


def stamp_once(body,needle,tag):
    lookup=SEARCH_BEGIN%needle
    with_steps=lookup.replace("    while(lo<hi){","    let hops:i32=0;\n    while(lo<hi){\n        hops=hops+1;")
    return rep(body,lookup,with_steps+f'\n    cst_probe_count("{tag}",hops);')


def instrumentation(raw,mode):
    require(sha(raw)==PARSE,"not exact pinned parser provider")
    s=raw.decode()
    start=s.index("struct ParserOriginSpan{")
    end=s.index("\nfn node_origin_find(",start)
    group=s[start:end]
    if mode=="base":
        group=stamp_once(group,"pos","location")
        group=stamp_once(group,"start","overlap")
    else:
        require(mode=="reuse","unrecognized mode")
        group=rep(group,"struct ParserOriginSpan{start:i32,end:i32,line:i32,col:i32,exact:i32}",
                        """struct ParserOriginSpan{start:i32,end:i32,line:i32,col:i32,exact:i32,overlap:i32}
struct ParserCstObservation{line:i32,col:i32,overlap:i32}""")
        group=rep(group,"fn parser_source_line_col(p:*Parser,pos:i32)ParserOriginSpan{",
                        "fn parser_source_line_col(p:*Parser,pos:i32,end:i32)ParserCstObservation{")
        group=stamp_once(group,"pos","location")
        group=rep(group,"let tok:ZsCstToken=p.*.compact_cst.tokens.data[lo];\n        if(tok.byte_start<=pos&&pos<tok.byte_end){",
                        """let tok:ZsCstToken=p.*.compact_cst.tokens.data[lo];
        let hit:i32=(tok.byte_start<end&&tok.byte_end>pos) as i32;
        if(tok.byte_start<=pos&&pos<tok.byte_end){""")
        for a,b in (
          ("ParserOriginSpan{.start=pos,.end=pos,.line=tok.line,\n                .col=tok.col+(pos-tok.byte_start),.exact=0}",
           "ParserCstObservation{.line=tok.line,.col=tok.col+(pos-tok.byte_start),.overlap=hit}"),
          ("ParserOriginSpan{.start=pos,.end=pos,.line=tok.line,.col=tok.col,.exact=0};\n    }\n    if(p.*.compact_cst.tokens.len>0)",
           "ParserCstObservation{.line=tok.line,.col=tok.col,.overlap=hit};\n    }\n    if(p.*.compact_cst.tokens.len>0)"),
          ("ParserOriginSpan{.start=pos,.end=pos,.line=tok.line,.col=tok.col,.exact=0};",
           "ParserCstObservation{.line=tok.line,.col=tok.col,.overlap=0};"),
          ("ParserOriginSpan{.start=pos,.end=pos,.line=1,.col=1,.exact=0};",
           "ParserCstObservation{.line=1,.col=1,.overlap=0};"),
          ("let lc:ParserOriginSpan=parser_source_line_col(p,projected_start);",
           "let lc:ParserCstObservation=parser_source_line_col(p,projected_start,projected_end);"),
          (".line=lc.line,.col=lc.col,.exact=exact};",".line=lc.line,.col=lc.col,.exact=exact,.overlap=lc.overlap};"),
          ("parser_cst_overlaps(p,span.start,span.end)==0","span.overlap==0")):
            group=rep(group,a,b)
        a=group.index("\nfn parser_cst_overlaps(");b=group.index("\nfn parser_mark(",a)
        group=group[:a]+group[b:]
    return (s[:start]+TRACE+group+s[end:]).encode()
