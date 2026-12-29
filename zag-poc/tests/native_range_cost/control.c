#include <stdint.h>
#include <string.h>
typedef struct RangeResult{int64_t status,value,index;} Result;
static Result ret(int64_t s,int64_t v,int32_t i){
    Result r={s,v,i};return r;
}
static int64_t signed_bits(uint64_t bits){
    int64_t v;memcpy(&v,&bits,sizeof v);return v;
}
#ifndef WIDE
typedef struct {int64_t hi,lo;} Limbs;
static int64_t low(int64_t x){return (int64_t)((uint64_t)x&UINT64_C(4294967295));}
static int64_t high(int64_t x){return (int64_t)((uint64_t)x>>32);}
static int64_t bits(int64_t hi,int64_t lo){return signed_bits(((uint64_t)hi<<32)|(uint64_t)lo);}
static Limbs distance(int64_t a,int64_t b){
    int64_t l=low(a)-low(b),h=high(a)-high(b);
    if(l<0){l+=INT64_C(4294967296);--h;}
    Limbs r={low(h),l};return r;
}
static Limbs product(Limbs m,int32_t k){
    int64_t l=m.lo*k;
    Limbs r={m.hi*k+(l>>32),low(l)};return r;
}
static int64_t value(int64_t base,Limbs p,int asc){
    int64_t l=low(base),h=high(base);
    if(asc){l+=p.lo;h+=p.hi+(l>>32);}
    else{l-=p.lo;h-=p.hi;if(l<0){l+=INT64_C(4294967296);--h;}}
    return bits(low(h),low(l));
}
static int32_t first_excluded(Limbs d,Limbs m){
    int64_t l=d.lo-1,h=d.hi;
    if(l<0){l+=INT64_C(4294967296);--h;}
    if(m.hi==INT64_C(2147483648))return 1+(h>=INT64_C(2147483648));
    int64_t n=bits(h,l),den=bits(m.hi,m.lo);
    if(n>=0)return (int32_t)(n/den+1);
    int64_t half=(int64_t)((uint64_t)n>>1);
    int64_t q=half/den,rem=half-q*den;
    int64_t threshold=(den>>1)+(den&1)*(1-((uint64_t)n&1));
    return (int32_t)(q*2+(rem>=threshold)+1);
}
#endif
#ifdef __cplusplus
extern "C"
#endif
Result range_control(int64_t a,int64_t b,int64_t s,int32_t c,int32_t k){
    if(k<0)return ret(4,0,k);
    if(s==0||c<0)return ret(4,0,0);
    int asc=s>0;
    if((asc&&a>=b)||(!asc&&a<=b))return ret(2,0,0);
    if(k==0)return c==0?ret(3,0,0):ret(1,a,0);
    int32_t probe=k<c?k:c;
#ifdef WIDE
    uint64_t d=asc?(uint64_t)b-(uint64_t)a:(uint64_t)a-(uint64_t)b;
    uint64_t m=asc?(uint64_t)s:UINT64_C(0)-(uint64_t)s;
    __uint128_t p=(__uint128_t)m*(uint32_t)probe;
    if(p<d){
        if(k>=c)return ret(3,0,c);
        return ret(1,signed_bits(asc?(uint64_t)a+(uint64_t)p:(uint64_t)a-(uint64_t)p),k);
    }
    return ret(2,0,(int32_t)((d-1)/m+1));
#else
    Limbs d=distance(b,a),m=distance(s,0);
    if(!asc){d=distance(a,b);m=distance(0,s);}
    Limbs p=product(m,probe);
    if(p.hi<d.hi||(p.hi==d.hi&&p.lo<d.lo)){
        if(k>=c)return ret(3,0,c);
#ifndef REUSE
        p=product(m,k);
#endif
        return ret(1,value(a,p,asc),k);
    }
    return ret(2,0,first_excluded(d,m));
#endif
}
