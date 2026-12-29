"""Stage a candidate beside the exact earlier peek-window prototype."""
from hashlib import sha256
from pathlib import Path
import sys

std=Path(sys.argv[1])
here=Path(__file__).resolve().parent
s=(std/'zlib_inflate.syl').read_text()
assert sha256(s.encode()).hexdigest()=='6d22e3a9275884d8f3497f1e5d5ab549170810326b40c9856c4b1dd7c04c43c0'
first=s.index('fn inflate_peek_bits(')
s=s[:first]+(here/'peek_window.syl').read_text()+'\n'+s[first:].replace('fn inflate_peek_bits(', 'fn inflate_peek_bits_stock(',1)
(std/'match_stock.syl').write_text(s)
old="""            let i: i32 = 0;
            while (i < length) {
                push[u8](output, output.*.data[output.*.len - distance]);
                i = i + 1;
            }"""
assert s.count(old)==1
s=s.replace(old,'            inflate_append_match_window(output,distance,length);')
i=s.index('fn inflate_compressed_block(')
s=s[:i]+(here/'match_window.syl').read_text()+'\n'+s[i:]
(std/'match_candidate.syl').write_text(s)
