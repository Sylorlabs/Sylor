"""Patch only exact experiment overlays, never current compiler/provider files."""
from pathlib import Path
from hashlib import sha256
import shutil
import sys
p=Path(sys.argv[1]).resolve()
here=Path(__file__).resolve().parent
def change(name,expect,a,b):
    f=p/'std'/name
    raw=f.read_bytes()
    assert sha256(raw).hexdigest()==expect
    s=raw.decode()
    dep='@import("list.syl")'
    if name=='zlib_store.syl':
        owner='fn zlib_store_encode(input: []u8)'
        tail='fn zlib_store_encode_free('
        assert s.count(owner)==1 and s.count(tail)==1
        i,j=s.index(owner),s.index(tail)
        assert s[i:j].count(a)==1
        s=s[:i]+s[i:j].replace(a,b)+s[j:]
    else:
        assert s.count(a)==1
        s=s.replace(a,b)
    assert s.count(dep)==1
    f.write_text(s.replace(dep,dep+'\n@import("writer_window.syl")'))
change('http1.syl','13516ca5b67e8e4e6c8df39b378fb51b729c910331c2d8255f255596eaf37427',
'''    let i: i32 = 0;
    while (i < value.len) {
        push[u8](output, value[i]);
        i = i + 1;
    }
    return 1;
}

fn http1_append_decimal''','''    if(writer_window(output,value,0,value.len)==1){return 1;}
    let i: i32 = 0;
    while (i < value.len) {
        push[u8](output, value[i]);
        i = i + 1;
    }
    return 1;
}

fn http1_append_decimal''')
change('zlib_store.syl','61c30ed00473ef0134f1863f14b1d8373259e02f002565546bfb869a4de32d59',
'''        let i: i32 = 0;
        while (i < length) {
            push[u8](&bytes, input[offset + i]);
            i = i + 1;
        }
        offset = offset + length;''',
'''        if(writer_window(&bytes,input,offset,length)==0){
            let i:i32=0;
            while(i<length){
                push[u8](&bytes,input[offset+i]);
                i=i+1;
            }
        }
        offset = offset + length;''')
shutil.copyfile(here/'window.syl',p/'std'/'writer_window.syl')
