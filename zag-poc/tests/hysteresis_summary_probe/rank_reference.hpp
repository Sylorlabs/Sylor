#pragma once
#include <bit>
using Mask = std::uint64_t;

// Equivalent single representation, with the same 160-word layout as Zag.
struct Blocks {
    std::array<Mask,64> input{};
    std::array<Mask,32> events{};
    std::array<Summary,32> tree{};
    Blocks() {
        for (int i=0;i<16;++i) input[4*i+1]=~Mask{};
        for (int i=1;i<32;++i) tree[i]={0,1};
    }
    void edit(Word idx, Word a, Word b) {
        const Word block=idx/64, p=4*block;
        const Mask bit=Mask{1}<<(idx%64);
        const auto set=[bit](Mask x, Word s){return s ? x|bit : x&~bit;};
        auto A=set(input[p], a&1), B=set(input[p+1], b&1);
        const auto E0=set(input[p+2], a/2), E1=set(input[p+3], b/2);
        if (A==input[p] && B==input[p+1] && E0==input[p+2] && E1==input[p+3]) return;
        input[p]=A; input[p+1]=B; input[p+2]=E0; input[p+3]=E1;
        for (int d=1;d<64;d*=2) {
            const Mask x=A^B, earlier0=A<<d, earlier1=(B<<d)|((Mask{1}<<d)-1);
            const Mask next0=A^(x&earlier0);
            B=A^(x&earlier1);
            A=next0;
        }
        const Mask ev0=E0^((E0^E1)&(A<<1)), ev1=E0^((E0^E1)&((B<<1)|1));
        events[2*block]=ev0; events[2*block+1]=ev1;
        Word n=16+block;
        tree[n]={2*std::popcount(ev0)+static_cast<Word>(A>>63),
                 2*std::popcount(ev1)+static_cast<Word>(B>>63)};
        for (n/=2;n>0;n/=2) tree[n]=compose(tree[2*n],tree[2*n+1]);
    }
    Word rank(Word state, Word k, Word root) const {
        if (k<1||k>root/2) return -1;
        Word n=1;
        while (n<16) {
            const auto left=tree[2*n][state], count=left/2;
            if (k<=count) n*=2;
            else {k-=count;state=left&1;n=2*n+1;}
        }
        Mask word=events[2*(n-16)+state];
        Word offset=64*(n-16);
        for (int half=32;half;half/=2) {
            const Mask mask=(Mask{1}<<half)-1, low=word&mask;
            const auto count=std::popcount(low);
            if (k<=count) word=low;
            else {word=(word>>half)&mask;k-=count;offset+=half;}
        }
        return offset;
    }
};
static_assert(sizeof(Blocks)==1280);

static Word rank_tree(const std::array<Summary,2048>& tree, Word state, Word k, Word root) {
    if(k<1||k>root/2) return -1;
    Word n=1;
    while(n<1024){
        const auto left=tree[2*n][state], count=left/2;
        if(k<=count) n*=2;
        else{k-=count;state=left&1;n=2*n+1;}
    }
    return n-1024;
}
