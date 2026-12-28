#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <variant>

struct Wide { std::array<int64_t,28> w; };
struct Value { int64_t v; };
struct Sample { int64_t v; };
using Event = std::variant<Wide,Value,Sample>;
static int64_t run_switch(int32_t n,int32_t shape,int64_t seed) {
    Event event=Sample{0};
    int64_t total=0;
    for(int32_t i=0;i<n;++i) {
        if((i&127)==0) {
            const int32_t block=i/128;
            const int64_t v=seed+int64_t(block)*17;
            if(shape==2||(shape==1&&(block&3)==3))event=Wide{{v+0, v+1, v+2, v+3, v+4, v+5, v+6, v+7, v+8, v+9, v+10, v+11, v+12, v+13, v+14, v+15, v+16, v+17, v+18, v+19, v+20, v+21, v+22, v+23, v+24, v+25, v+26, v+27}};
            else if(shape==1&&(block&3)==2)event=Value{v};
            else event=Sample{v};
        }
#ifdef WHOLE
        const Event snap=event;
        const Event &x=snap;
#else
        const Event &x=event;
#endif
        switch(x.index()) {
            case 0: { const Wide saved=std::get<Wide>(x);
                      total=total+(saved.w[0] + saved.w[1] + saved.w[2] + saved.w[3] + saved.w[4] + saved.w[5] + saved.w[6] + saved.w[7] + saved.w[8] + saved.w[9] + saved.w[10] + saved.w[11] + saved.w[12] + saved.w[13] + saved.w[14] + saved.w[15] + saved.w[16] + saved.w[17] + saved.w[18] + saved.w[19] + saved.w[20] + saved.w[21] + saved.w[22] + saved.w[23] + saved.w[24] + saved.w[25] + saved.w[26] + saved.w[27])+i; break; }
            case 1: { const int64_t saved=std::get<Value>(x).v; total=total+saved+i; break; }
            case 2: total=total+3+i; break;
            default: return -1;
        }
    }
    return total;
}
int main(int argc,char **argv) {
    if(argc!=4)return 2;
    auto n=std::strtoll(argv[1],nullptr,10);
    auto shape=std::strtoll(argv[2],nullptr,10);
    auto seed=std::strtoll(argv[3],nullptr,10);
    if(n<1||n>8000000||shape<0||shape>2||seed<1||seed>60000)return 3;
    std::printf("%lld\n",static_cast<long long>(run_switch(n,shape,seed)));
}
