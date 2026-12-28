#!/usr/bin/env python3
"""Bind an unquoted-classification fact from the exact parser into the encoder."""
from ownership_generator import HEAD,PINS,SEED,generate as ownership,rep,require,sha


def generate(modules,harness):
    base=ownership(modules,harness).decode()
    source=modules["std/csv.syl"].decode("utf-8")
    def get(first,after):
        return source[source.index("fn "+first+"("):source.index("\nfn "+after+"(")]

    base=rep(base,"fn view_parse_cell(src:[]u8,start:i32,next:*i32,ok:*i32,max_field_bytes:i32)CsvViewCell {",
            "fn view_parse_cell(src:[]u8,start:i32,next:*i32,ok:*i32,max_field_bytes:i32,own:i32)CsvViewCell {")
    base=rep(base,'CsvViewCell{.bytes="",.owns=0}', 'CsvViewCell{.bytes="",.owns=0,.plain=0}')
    base=rep(base,'CsvViewCell{.bytes=decoded,.owns=1}', 'CsvViewCell{.bytes=decoded,.owns=1,.plain=0}')
    base=rep(base,"    return CsvViewCell{.bytes=span,.owns=0};",
            """    if(ok.*==0){return CsvViewCell{.bytes=span,.owns=0,.plain=0};}
    if(own==1){
        return CsvViewCell{.bytes=csv_copy_slice(src,start,next.*),.owns=1,.plain=1};
    }
    return CsvViewCell{.bytes=span,.owns=0,.plain=1};""")
    base=rep(base,"max_cells: i32, max_field_bytes: i32) CsvViewTable {",
            "max_cells: i32, max_field_bytes: i32, own:i32) CsvViewTable {")
    base=rep(base,"next_start, &table.ok,\n                                                max_field_bytes);",
            "next_start, &table.ok,\n                                                max_field_bytes,own);")
    base=rep(base,"let empty:CsvViewCell=CsvViewCell{.bytes=src[n..n],.owns=0};",
            """let empty:CsvViewCell=CsvViewCell{.bytes=src[n..n],.owns=0,.plain=1};
                    if(own==1){empty=CsvViewCell{.bytes=csv_copy_slice(src,n,n),.owns=1,.plain=1};}""")
    encoder=get("csv_encode_field","csv_encode_bounded")
    encoder=rep(encoder,"fn csv_encode_field(out: *ArrayList[u8], field: []u8, max_bytes: i32) i32 {",
            """fn fact_encode_field(out: *ArrayList[u8], cell:CsvViewCell, max_bytes:i32, reuse:i32,
                     scanned:*i64,skipped:*i64) i32 {
    let field:[]u8=cell.bytes;""")
    scan="""    while (i < field.len) {
        if (field[i] == 44 || field[i] == 34 || field[i] == 10 || field[i] == 13) { quoted = 1; }
        i = i + 1;
    }"""
    encoder=rep(encoder,scan,
            """    if(reuse==1&&cell.plain==1){
        skipped.*=skipped.*+(field.len as i64);
    }else{
        scanned.*=scanned.*+(field.len as i64);
"""+scan+"""
    }""")
    bounded=get("csv_encode_bounded","csv_encode")
    bounded=rep(bounded,"fn csv_encode_bounded(table: @borrows CsvTable, max_bytes: i32, crlf: i32) CsvEncodeResult {",
            """fn fact_encode(table: CsvViewTable, max_bytes:i32, crlf:i32,reuse:i32,
               scanned:*i64,skipped:*i64) CsvEncodeResult {""")
    bounded=rep(bounded,"let row: CsvRow","let row: CsvViewRow")
    bounded=rep(bounded,"csv_encode_field(&out, row.cells.data[ci], max_bytes)",
            "fact_encode_field(&out, row.cells.data[ci], max_bytes,reuse,scanned,skipped)")
    return (base+"\n"+encoder+bounded).encode()
