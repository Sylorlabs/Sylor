#include <cstdint>
#include <cstdio>
using W = std::int64_t;
#ifdef KEEP_CALL
#define KEEP [[gnu::noinline,gnu::noclone]]
#else
#define KEEP
#endif
KEEP W tone(W v,W bias){return (v*9+bias)&255;}
KEEP W contrast(W v,W base){return (v*v+base*3+17)&255;}
KEEP W custom(W v,W r,W seed){return (v*(r+7)-seed+131)&255;}
int main(int argc,char**){
    W seed=argc,s=seed,total=0;
    for(W i=0;i<250000;i++){
        s=(s*25173+13849)&65535;
        W r=s&255,g=(s/256)&255,b=(r*g+seed)&255;
        for(W k=0;k<12;k++){
            W rr=tone(r,k),gg=contrast(g,r),bb=custom(b,g,seed);
            r=rr;g=gg;b=bb;
        }
        total+=r*65536+g*256+b;
    }
    std::printf("%lld\n",static_cast<long long>(total));
}
