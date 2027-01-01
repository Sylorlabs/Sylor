#include <stdint.h>
#if defined(__cplusplus)
extern "C" {
#endif
typedef struct { uint64_t quotient, residue; } Pair;
__attribute__((noinline)) Pair pair_both(uint64_t a,uint64_t b) {
    Pair p={a/b,a%b};
    return p;
}
__attribute__((noinline)) Pair pair_reconstruct(uint64_t a,uint64_t b) {
    uint64_t q=a/b;
    Pair p={q,a-q*b};
    return p;
}
#if defined(__cplusplus)
}
#endif
