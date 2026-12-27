#include <array>
#include <cerrno>
#include <cstdint>
#include <unistd.h>
#include "event_bits.hpp"

using Word = std::int64_t;
using Summary = std::array<Word, 2>;
constexpr Word N = 1024;

static Word step(Word x, Word s) {
    if (x >= 70) return 1;
    if (x <= 30) return 0;
    return s;
}
static Summary compose(const Summary& left, const Summary& right) {
    const auto one = [&right](Word r) { return (r & -2) + right[r & 1]; };
    return {one(left[0]), one(left[1])};
}
static bool exact_io(int fd, Word* buf, std::size_t size) {
    auto* p = reinterpret_cast<char*>(buf);
    while (size) {
        const auto n = fd == 0 ? read(fd, p, size) : write(fd, p, size);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) return false;
        p += n;
        size -= static_cast<std::size_t>(n);
    }
    return true;
}
int main() {
    std::array<Summary, 2*N> tree;
    std::array<Word, N> samples;
    EventBits bits;
    samples.fill(50);
    for (Word i=N;i<2*N;++i) tree[i]={0,1};
    for (Word i=N-1;i>0;--i) tree[i]=compose(tree[2*i],tree[2*i+1]);
    for (;;) {
        std::array<Word, 4> w;
        if (!exact_io(0,w.data(),sizeof w)) return 2;
        if (w[0] == 0) return 0;
        if (w[0] == 1) {
            if (w[1] < 0 || w[1] >= N) return 3;
            samples[w[1]]=w[2];
            bits.edit(static_cast<unsigned>(w[1]),EventBits::class_of(w[2]));
            Word node=N+w[1];
            const Word a=step(w[2],0), b=step(w[2],1);
            tree[node]={a+2*(a!=0),b+2*(b!=1)};
            for (node/=2;node>0;node/=2) tree[node]=compose(tree[node*2],tree[node*2+1]);
        } else {
            Word s=w[3];
            if (s < 0 || s > 1) return 4;
            Word out;
            if (w[0] == 2) out=tree[1][s];
            else if (w[0] == 4) out=bits.query(static_cast<int>(s));
            else if (w[0] == 3) {
                Word count=0;
                for (Word x : samples) {
                    const Word next=step(x,s);
                    count+=(s!=next);
                    s=next;
                }
                out=2*count+s;
            } else return 5;
            if (!exact_io(1,&out,sizeof out)) return 6;
        }
    }
}
