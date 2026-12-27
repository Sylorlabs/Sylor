#pragma once
#include <array>
#include <bit>
#include <cstdint>

struct EventBits {
    using Mask = std::uint64_t;
    std::array<Mask,16> presence{}, high{};
    Mask occupied{};
    std::int64_t edges{};
    static int class_of(std::int64_t x) {return x>=70 ? 1 : (x<=30 ? 0 : -1);}
    static int edge(int a,int b) {return a>=0 && b>=0 && a!=b;}
    static int lsb(Mask x) {return std::countr_zero(x);}
    static int msb(Mask x) {return 63-std::countl_zero(x);}
    int at(int w,int b) const {return (high[w]>>b)&1;}
    void edit(unsigned idx,int next) {
        unsigned w=idx/64,b=idx%64;
        Mask prior=presence[w], bit=Mask{1}<<b, wb=Mask{1}<<w;
        int old=prior&bit ? at(w,b) : -1;
        if(old==next) return;
        int p=-1,s=-1;
        Mask left=prior&(bit-1), right=prior&((~Mask{0}<<b)<<1);
        if(left) p=at(w,msb(left));
        else if(Mask m=occupied&(wb-1)) {
            const int word=msb(m);
            p=at(word,msb(presence[word]));
        }
        if(right) s=at(w,lsb(right));
        else if(Mask m=occupied&((~Mask{0}<<w)<<1)) {
            const int word=lsb(m);
            s=at(word,lsb(presence[word]));
        }
        const int bridge=edge(p,s);
        auto contribution=[&](int v){return v>=0 ? edge(p,v)+edge(v,s) : bridge;};
        edges+=contribution(next)-contribution(old);
        presence[w]=next<0 ? prior&~bit : prior|bit;
        high[w]=next==1 ? high[w]|bit : high[w]&~bit;
        occupied=presence[w] ? occupied|wb : occupied&~wb;
    }
    std::int64_t query(int initial) const {
        if(!occupied) return initial;
        const int first=lsb(occupied), last=msb(occupied);
        return 2*(edges+edge(initial,at(first,lsb(presence[first]))))
               +at(last,msb(presence[last]));
    }
};
static_assert(sizeof(EventBits)==272);
