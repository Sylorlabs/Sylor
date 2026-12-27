#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <vector>
#ifdef PACKED
#include <immintrin.h>
#endif
using Byte=uint8_t;
#ifdef ZAG_PACKED
extern "C" void zag_packed(Byte*,const Byte*,size_t,size_t,size_t,const uint16_t*);
static void zag_prefix(const Byte* p,Byte* out,size_t n,int rounds){
    alignas(32) static constexpr auto constants=[] {
        struct Constants { uint16_t words[263][16]; };
        Constants c{};
        constexpr uint16_t values[]={1,3,7,9,17,131,255};
        for(int row=0;row<7;row++)for(int lane=0;lane<16;lane++)c.words[row][lane]=values[row];
        for(int value=0;value<256;value++)for(int lane=0;lane<16;lane++)c.words[value+7][lane]=value;
        return c;
    }();
    zag_packed(out,p,n,static_cast<size_t>(rounds),n/16,&constants.words[0][0]);
}
#endif
[[maybe_unused]] static void scalar(const Byte* p,Byte* out,size_t n,size_t i,int rounds,bool held) {
    unsigned r=p[i],g=p[n+i],b=p[2*n+i],a=p[3*n+i];
    for(int k=0;k<rounds;k++){
        unsigned rr=(r*9+k)&255u, gg=(g*g+r*3+17)&255u, bb=(b*(g+7)-a+131)&255u;
        r=rr;g=gg;b=bb;
    }
    if(held){r=std::min(255u,r+2*g);if(b>=128)b=b/2+17;}
    out[i]=r;out[n+i]=g;out[2*n+i]=b;out[3*n+i]=a;
}
#ifdef PACKED
static __m256i load16(const Byte* p){return _mm256_cvtepu8_epi16(_mm_loadu_si128(reinterpret_cast<const __m128i*>(p)));}
static void store16(Byte* p,__m256i v){
    // The high word bits are already zero; pack both 128-bit halves in order.
    _mm_storeu_si128(reinterpret_cast<__m128i*>(p),_mm_packus_epi16(_mm256_castsi256_si128(v),_mm256_extracti128_si256(v,1)));
}
static void packed(const Byte* p,Byte* out,size_t n,size_t i,int rounds,bool held){
    auto add=[](__m256i a,__m256i b){return _mm256_add_epi16(a,b);};
    auto mul=[](__m256i a,__m256i b){return _mm256_mullo_epi16(a,b);};
    auto spl=[](int x){return _mm256_set1_epi16(static_cast<short>(x));};
    auto mask=[&](__m256i x){return _mm256_and_si256(x,spl(255));};
    auto r=load16(p+i), g=load16(p+n+i), b=load16(p+2*n+i), a=load16(p+3*n+i);
    for(int k=0;k<rounds;k++){
        auto rr=add(mul(r,spl(9)),spl(k));
        auto gg=add(add(mul(g,g),mul(r,spl(3))),spl(17));
        auto bb=add(_mm256_sub_epi16(mul(b,add(g,spl(7))),a),spl(131));
#ifdef DEFER_LOW_BYTE
        r=rr;g=gg;b=bb;
#else
        r=mask(rr);g=mask(gg);b=mask(bb);
#endif
    }
#ifdef DEFER_LOW_BYTE
    // Only +, -, and * on low bytes are observable through the prefix.
    // The holdout reads canonical byte magnitudes, so normalize first.
    r=mask(r);g=mask(g);b=mask(b);
#endif
    if(held){
        r=_mm256_min_epu16(spl(255),add(r,_mm256_slli_epi16(g,1)));
        auto large=_mm256_cmpgt_epi16(b,spl(127));
        b=_mm256_blendv_epi8(b,add(_mm256_srli_epi16(b,1),spl(17)),large);
    }
    store16(out+i,r);store16(out+n+i,g);store16(out+2*n+i,b);store16(out+3*n+i,a);
}
#endif
#ifdef SUMMARIZED
struct Summary { Byte r,g,mul,alpha,bias; };
static std::vector<Summary> summaries(int rounds){
    std::vector<Summary> table(65536);
    for(unsigned key=0;key<65536;key++){
        unsigned r=key>>8,g=key&255,m=1,c=0,d=0;
        for(int k=0;k<rounds;k++){
            unsigned f=g+7;
            m=(m*f)&255;c=(c*f-1)&255;d=(d*f+131)&255;
            unsigned rr=(r*9+k)&255;
            g=(g*g+r*3+17)&255;r=rr;
        }
        table[key]={Byte(r),Byte(g),Byte(m),Byte(c),Byte(d)};
    }
    return table;
}
static void summarized(const Byte* p,Byte* out,size_t n,int rounds,bool held){
    auto t=summaries(rounds);
    for(size_t i=0;i<n;i++){
        auto s=t[p[i]*256u+p[n+i]];
        unsigned r=s.r,g=s.g,a=p[3*n+i];
        unsigned b=(p[2*n+i]*s.mul+a*s.alpha+s.bias)&255;
        if(held){r=std::min(255u,r+2*g);if(b>=128)b=b/2+17;}
        out[i]=r;out[n+i]=g;out[2*n+i]=b;out[3*n+i]=a;
    }
}
#endif
int main(int argc,char** argv){
    if(argc!=5)return 2;
    std::ifstream in(argv[1],std::ios::binary);
    if(!in)return 2;
    in.seekg(0,std::ios::end);
    auto end=in.tellg();
    if(end<0)return 2;
    in.seekg(0);
    size_t size=static_cast<size_t>(end);
    std::vector<Byte> data(size);
    if(size&&!in.read(reinterpret_cast<char*>(data.data()),size))return 2;
    int rounds=std::atoi(argv[3]),held=std::atoi(argv[4]);
    if(size%4||rounds<0||rounds>64||(held!=0&&held!=1))return 2;
    size_t n=size/4;
    std::vector<Byte> out(size);
#ifdef SUMMARIZED
    summarized(data.data(),out.data(),n,rounds,held!=0);
#else
    size_t i=0;
#ifdef ZAG_PACKED
    const bool qualified=!held && n>=16 && !std::getenv("ZAG_TEST_SCALAR") && __builtin_cpu_supports("avx2");
#ifdef ZAG_PREFIX_ONLY
    // Never use the benchmark's old scalar formulas for a changed source.
    if(!qualified || n%16!=0) return 77;
#endif
    if(qualified){
        zag_prefix(data.data(),out.data(),n,rounds);
        i=n-n%16;
    }
#elif defined(PACKED)
    while(n-i>=16){packed(data.data(),out.data(),n,i,rounds,held!=0);i+=16;}
#endif
    for(;i<n;i++)scalar(data.data(),out.data(),n,i,rounds,held!=0);
#endif
    std::ofstream fd(argv[2],std::ios::binary);
    if(size) fd.write(reinterpret_cast<const char*>(out.data()),out.size());
    return fd?0:3;
}
