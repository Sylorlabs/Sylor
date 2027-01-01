/* Exact comparison reference, identical C17 and C++20 source.
 * Return -1/0/1, invalid zero denominator returns 2 (not a comparison).
 * Only signed i64 components; magnitudes may include 2^63. */
#include <stdint.h>
#include <limits.h>
#if defined(__cplusplus)
extern "C" {
#endif
#define NOINLINE __attribute__((noinline))
typedef uint64_t U;
typedef int64_t I;
typedef struct { U n,d; int s; } Part;
typedef struct { U hi,lo; } Product;
static inline int cmp(U a,U b) { return (a>b)-(a<b); }
static inline U mag(I x) { U u=(U)x; return x<0 ? (U)0-u : u; }
static inline Part parts(I n,I d) {
    Part a={mag(n),mag(d),n==0 ? 0 : ((n<0)!=(d<0) ? -1 : 1)};
    return a;
}
static inline int fast(Part a,Part b,int *out,int dispatch) {
    if (!a.d || !b.d) { *out=2;return 1; }
    if (a.s!=b.s) { *out=(a.s>b.s)-(a.s<b.s);return 1; }
    if (!a.s) { *out=0;return 1; }
    if (!dispatch) return 0;
    if (a.d==b.d) { *out=a.s*cmp(a.n,b.n);return 1; }
    if (a.n==b.n) { *out=a.s*cmp(b.d,a.d);return 1; }
    if ((a.n|a.d|b.n|b.d)<=UINT32_MAX) {
        *out=a.s*cmp(a.n*b.d,b.n*a.d);return 1;
    }
    return 0;
}
static inline int cf(Part a,Part b) {
    int flip=a.s;
    for (;;) {
        U q=a.n/a.d,r=a.n%a.d,t=b.n/b.d,s=b.n%b.d;
        if (q!=t) return flip*cmp(q,t);
        if (!r||!s) return flip*cmp(r,s);
        a.n=a.d;a.d=r;b.n=b.d;b.d=s;flip=-flip;
    }
}
NOINLINE int cmp_cf_raw(I n,I d,I m,I e) {
    Part a=parts(n,d), b=parts(m,e);int r;
    return fast(a,b,&r,0) ? r : cf(a,b);
}
NOINLINE int cmp_cf(I n,I d,I m,I e) {
    Part a=parts(n,d), b=parts(m,e);int r;
    return fast(a,b,&r,1) ? r : cf(a,b);
}
NOINLINE int cmp_wide(I n,I d,I m,I e) {
    Part a=parts(n,d), b=parts(m,e);int r;
    if (fast(a,b,&r,1)) return r;
    __uint128_t x=(__uint128_t)a.n*b.d,y=(__uint128_t)b.n*a.d;
    return a.s*((x>y)-(x<y));
}
static inline Product mul_limbs(U a,U b) {
    const U mask=UINT32_MAX;
    U a0=a&mask,a1=a>>32u,b0=b&mask,b1=b>>32u;
    U p00=a0*b0,p01=a0*b1,p10=a1*b0,p11=a1*b1;
    U carry=(p00>>32u)+(p01&mask)+(p10&mask);
    Product p={p11+(p01>>32u)+(p10>>32u)+(carry>>32u),(p00&mask)|((carry&mask)<<32u)};
    return p;
}
NOINLINE int cmp_limb(I n,I d,I m,I e) {
    Part a=parts(n,d), b=parts(m,e);int r;
    if (fast(a,b,&r,1)) return r;
    Product x=mul_limbs(a.n,b.d),y=mul_limbs(b.n,a.d);
    return a.s*(x.hi==y.hi?cmp(x.lo,y.lo):cmp(x.hi,y.hi));
}
#if defined(__cplusplus)
}
#endif
