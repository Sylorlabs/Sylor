#include <stddef.h>
#include <stdint.h>
#include <string.h>
struct Result { int status, count, offset; };
#ifdef __cplusplus
extern "C"
#endif
struct Result validate(const unsigned char *p,int n,int cap,int role) {
    struct Result r = {-8101,0,0};
    if (cap < 0) return r;
    int i=0,k=0;
    for (;;) {
        if (i==n) { r.status=2; break; }
        if (k==cap) { r.status=3; break; }
        if (role==2 && n-i>=8 && cap-k>=8) {
            uint64_t x;
            memcpy(&x,p+i,8);
            if (!(x & UINT64_C(0x8080808080808080))) { i+=8; k+=8; continue; }
        }
        unsigned b=p[i];
        unsigned w;
        if (b<128) w=1;
        else if (b>=194 && b<=223) w=2;
        else if (b>=224 && b<=239) w=3;
        else if (b>=240 && b<=244) w=4;
        else { r.status=-8102; break; }
        if (w>(unsigned)(n-i)) { r.status=-8103; break; }
        unsigned t=1;
        while(t<w && (p[i+t]&192)==128) ++t;
        if (t!=w || (w>1 && ((b==224 && p[i+1]<160) || (b==237 && p[i+1]>159) ||
           (b==240 && p[i+1]<144) || (b==244 && p[i+1]>143)))) { r.status=-8102; break; }
        i+=(int)w; ++k;
    }
    r.count=k; r.offset=i; return r;
}
