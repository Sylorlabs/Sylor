"""Install the verified bulk span arm in both plain/timed wire routes."""
from pathlib import Path
import re
import sys
orig,bulk,dst=map(Path,sys.argv[1:])
s=orig.read_text()
def change(a,b,count=1):
    global s
    assert s.count(a)==count,(a,s.count(a))
    s=s.replace(a,b)
change('in_row:i32, parse_ok:i32 }','in_row:i32, parse_ok:i32, bulk:i32 }')
b=re.sub(r'^.*if\(s\.\*\.track!=0\).*\n','',bulk.read_text(),flags=re.M)
assert 'track' not in b
change('fn q_byte(',b+'\nfn q_byte(')
change('    q_piece(s,input,a,b);\n}', '    if(s.*.bulk==1){q_piece_bulk(s,input,a,b);}\n    else{q_piece(s,input,a,b);}\n}')
change('fn csv_phase(p:*CsvPhase,use_fwd:i32,','fn csv_phase(p:*CsvPhase,use_fwd:i32,')
change('.rows=0,.cells=0,.in_row=0,.parse_ok=1};',
       '.rows=0,.cells=0,.in_row=0,.parse_ok=1,.bulk=(use_fwd==2) as i32};',2)
wire=s.index('fn wire_main()')
s=s[:wire]+s[wire:].replace('.bulk=(use_fwd==2) as i32','.bulk=@strEq(mode,"bulk") as i32',1)
change('let fwd:i32=@strEq(mode,"fwd") as i32;','let fwd:i32=(@strEq(mode,"fwd") as i32)+2*(@strEq(mode,"bulk") as i32);')
dst.write_text(s)
