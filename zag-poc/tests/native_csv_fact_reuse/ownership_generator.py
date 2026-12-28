#!/usr/bin/env python3
"""Narrow source derivation from the actual pinned bounded CSV parser."""
import hashlib

CSV_SHA="f85b6e7e0ef1da69acb34a6e252f7dc9932015198082718c6c48b5d5c51c1e0f"
PINS={
 "std/csv.syl":CSV_SHA,
 "std/list.syl":"002fb4dbf7bf302668ded758adac25c88dfca98b24b61f059e5a3cd9bf470608",
 "std/rt.syl":"c177d853c704b820b2301354425d64477f2d2b004eece1bee99c79ffd8bb90ec",
 "sylor.mod":"fafd4ad53afaa3bfcbfd2cab60f02d610e0f9c3940dcfbf72bd7226aaf3927b9",
}
HEAD="b287e04fe118595f577f877fae29f70bb87a8133"
SEED="498abcb5ab346f8cb246222a1ca63699d035a4277dedfba4782e1373137e58ef"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def require(ok,why):
    if not ok: raise RuntimeError(why)


def rep(s,a,b,n=1):
    require(s.count(a)==n,(a,s.count(a),n))
    return s.replace(a,b)


def generate(modules,harness):
    require(set(modules)==set(PINS) and all(sha(modules[k])==PINS[k] for k in PINS),"pin mismatch")
    s=modules["std/csv.syl"].decode()

    def get(one,after):
        return s[s.index("fn "+one+"("):s.index("\nfn "+after+"(")]

    # Exact bounded field recognizer; no data/grammar change except final
    # representation. A partial rejected field still supplies a byte-empty
    # nonowned value.
    unquoted=get("csv_parse_unquoted_bounded","csv_parse_quoted")
    unquoted=rep(unquoted,"csv_parse_unquoted_bounded","view_parse_unquoted")
    unquoted=rep(unquoted,"csv_copy_slice(src, start, i)","src[start..i]")
    unquoted=rep(unquoted,"csv_copy_slice(src, start, src.len)","src[start..src.len]")
    # Actual quoted helper still allocates and unescapes; an explicit
    # ownership bit travels even for complete or partial empty quoted fields.
    field="""
fn view_parse_cell(src:[]u8,start:i32,next:*i32,ok:*i32,max_field_bytes:i32)CsvViewCell {
    if(start>=src.len){next.*=src.len;return CsvViewCell{.bytes="",.owns=0};}
    if(src[start]==34){
        let decoded:[]u8=csv_parse_quoted_bounded(src,start,next,ok,max_field_bytes);
        return CsvViewCell{.bytes=decoded,.owns=1};
    }
    let span:[]u8=view_parse_unquoted(src,start,next,ok,max_field_bytes);
    return CsvViewCell{.bytes=span,.owns=0};
}
"""
    push=get("csv_push_row_bounded","csv_parse_bounded")
    push=rep(push,"csv_push_row_bounded","view_push_row")
    push=rep(push,"CsvTable","CsvViewTable")
    push=rep(push,"CsvRow","CsvViewRow",2)
    push=rep(push,"csv_row_free","view_row_free",2)
    parse=get("csv_parse_bounded","csv_parse")
    for old,new,count in [
        ("csv_parse_bounded","view_parse_bounded",1),("CsvTable","CsvViewTable",2),
        ("CsvRow","CsvViewRow",1),("csv_row_free","view_row_free",1),
        ("csv_row_new","view_row_new",4),("csv_table_new","view_table_new",1),
        ("csv_push_row_bounded","view_push_row",7),("csv_append_cell","view_append",2),
        ("let empty: []u8 = csv_copy_slice(src, n, n);","let empty:CsvViewCell=CsvViewCell{.bytes=src[n..n],.owns=0};",1),
        ("let cell: []u8 = csv_parse_cell_bounded","let cell: CsvViewCell = view_parse_cell",1),
        ("cell.len","cell.bytes.len",1),
    ]:
        parse=rep(parse,old,new,count)
    return rep(harness.decode(),"@GENERATED@",unquoted+field+push+parse).encode()
