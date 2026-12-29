from pathlib import Path
import sys
d=Path(__file__).resolve().parent
s=(d.parent/'native_stored_checksum_fusion/reference.c').read_text()
i=s.index('    if (dst) {'); j=s.index('    return ((b %',i)
assert s[i:j].count('for (size_t i=0;')==2
s=s[:i]+'''    size_t i=0;
    for (; n-i>=4; i+=4) {
        const uint8_t x0=src[i], x1=src[i+1], x2=src[i+2], x3=src[i+3];
        if (dst) { dst[i]=x0;dst[i+1]=x1;dst[i+2]=x2;dst[i+3]=x3; }
        const uint64_t s0=x0,s1=s0+x1,s2=s1+x2,s3=s2+x3;
        b += 4*a+s0+s1+s2+s3; a += s3;
    }
    for (; i<n; ++i) {
        const uint8_t x=src[i]; if (dst) dst[i]=x;
        a+=x; b+=a;
    }
'''+s[j:]
Path(sys.argv[1]).write_text(s)
