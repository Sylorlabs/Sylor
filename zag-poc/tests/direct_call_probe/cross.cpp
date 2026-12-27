#include <cstdint>
#include <cstdio>
#include <initializer_list>
using W = std::int64_t;

#if defined(HELPER)
extern "C" W mix(W a, W b, W c, W d, W e, W f) {
    return (a*3+b*5+c*7+d*11+e*13+f*17) & 1048575;
}
#elif defined(CALLER)
extern "C" W mix(W,W,W,W,W,W);
extern "C" W run(W n, W seed) {
    W a=seed,b=71;
    for (W i=0;i<n;i++){ W y=mix(b,i,a,23,109,b);b=a;a=y; }
    return a+17*b;
}
#else
extern "C" W run(W,W);
extern "C" W mix(W,W,W,W,W,W);
int main(int argc, char**) {
    if (argc==5) {
        for(W a : {-131071L, 0L, 131071L})
          for(W b : {-1000L,0L,1000L})
            for(W c : {-31L,0L,31L})
              for(W d : {-23L,0L,23L})
                for(W e : {-109L,0L,109L})
                  for(W f : {-71L,0L,71L})
                    if(mix(a,b,c,d,e,f)!=((3*a+5*b+7*c+11*d+13*e+17*f)&1048575)) return 2;
        for(W seed=-7;seed<12;seed++) {
            W a=seed,b=71;
            if(run(0,seed)!=a+17*b) return 3;
            for(W i=0;i<300;i++){ W y=(20*b+5*i+7*a+1670)&1048575;b=a;a=y;if(run(i+1,seed)!=a+17*b)return 4; }
        }
        return 0;
    }
    std::printf("%lld\n",static_cast<long long>(run(10000000, argc)));
}
#endif
