/* C17 and C++20 common source. Same contract and typed algorithms. */
#include <stdint.h>
#include <inttypes.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>

typedef int64_t I;
typedef struct { I num, den; } Pair;
typedef struct { I status, reason, row, done, read_x, read_b, has_mean, num, den; } Result;
enum { OK=0, E_EMPTY=1, E_RANGE=2 };

static Pair canonical(I n, I d) {
    if (!n) { Pair p={0,1}; return p; }
    if (d==1) { Pair p={n,1}; return p; }
    I a=n<0?-n:n, z=d;
    while(z) { I t=a%z; a=z; z=t; }
    Pair p={n/a,d/a}; return p;
}
static bool wants(I k,I n,I w) {
    return w==2 || (w==1 && (k==1 || k==3 || k==7 || k==n));
}
static Result run(I n,const I *x,I nx,const I *b,I nb,I *bits,I *wn,I *wd,I cap,I w,bool direct) {
    Result r={E_RANGE,0,0,0,0,0,0,0,0};
    if(n<0||n>65536) {r.reason=1;return r;}
    if(nx!=n) {r.reason=2;return r;}
    if(nb!=n) {r.reason=3;return r;}
    if(cap!=n) {r.reason=4;return r;}
    if(w<0||w>2) {r.reason=5;return r;}
    if(!n) {r.status=E_EMPTY;return r;}
    Pair mean={0,1}; I sum=0;
    for(I i=0;i<n;++i) {
        I k=i+1,xv=x[i]; ++r.read_x;
        if(xv < -1000000 || xv > 1000000) {r.reason=6;r.row=k;return r;}
        I bv=b[i]; ++r.read_b;
        if(bv < -7000000 || bv > 7000000) {r.reason=7;r.row=k;return r;}
        bool witness=wants(k,n,w), pass=false;
        Pair obs={0,0};
        if(direct) {
            sum+=xv; pass=7*sum<=bv*k;
            if(witness||k==n) obs=canonical(sum,k);
        } else {
            I prior=((k-1)/mean.den)*mean.num;
            mean=canonical(prior+xv,k);
            pass=7*mean.num<=bv*mean.den;
            if(witness||k==n) obs=mean;
        }
        bits[i]=pass?1:0;
        if(witness) {wn[i]=obs.num;wd[i]=obs.den;}
        if(k==n) {r.has_mean=1;r.num=obs.num;r.den=obs.den;}
        r.done=k;
    }
    r.status=OK;return r;
}
static I reading(I i,I p) {
    if(p==0) {static const I a[]={1,0,0,-2,6,0};return a[i%6];}
    if(p==1)return 1000000;
    if(p==2)return -1000000;
    if(p==3)return i%2==0?1000000:-1000000;
    if(p==4)return (i*7919+i*i*17)%2000001-1000000;
    return p==6&&i==0?1:0;
}
static I threshold(I i,I p) {
    if(p==0) {static const I a[]={7,3,2,-2,7,6};return a[i%6];}
    if(p==1)return 7000000-i%2;
    if(p==2)return -7000000+i%2;
    if(p==3)return 0;
    if(p==4)return (i*104729+i*i*31)%14000001-7000000;
    if(p==6)return 2;
    return i%3-1;
}
static I invalid(I bound,I kind) {
    if(kind==1)return bound+1;
    if(kind==2)return -bound-1;
    if(kind==3)return INT64_MIN;
    return INT64_MAX;
}
static I *buffer(I n) {return (I*)malloc((size_t)(n?n:1)*sizeof(I));}
static void line(I v) {printf("%" PRId64 "\n",v);}
int main(int argc,char **argv) {
    if(argc!=12)return 2;
    I mode=(I)strtoll(argv[1],0,10),n=(I)strtoll(argv[2],0,10),
      nx=(I)strtoll(argv[3],0,10),nb=(I)strtoll(argv[4],0,10),
      cap=(I)strtoll(argv[5],0,10),w=(I)strtoll(argv[6],0,10),
      p=(I)strtoll(argv[7],0,10),xr=(I)strtoll(argv[8],0,10),
      xk=(I)strtoll(argv[9],0,10),br=(I)strtoll(argv[10],0,10),
      bk=(I)strtoll(argv[11],0,10);
    if(mode<0||mode>1||nx<0||nx>65536||nb<0||nb>65536||cap<0||cap>65536||
       p<0||p>6||xr<0||xr>nx||br<0||br>nb||xk<1||xk>4||bk<1||bk>4)return 2;
    I *x=buffer(nx),*b=buffer(nb),*bits=buffer(cap),*wn=buffer(cap),*wd=buffer(cap);
    if(!x||!b||!bits||!wn||!wd) {free(wd);free(wn);free(bits);free(b);free(x);return 3;}
    for(I i=0;i<nx;++i)x[i]=i+1==xr?invalid(1000000,xk):reading(i,p);
    for(I i=0;i<nb;++i)b[i]=i+1==br?invalid(7000000,bk):threshold(i,p);
    for(I i=0;i<cap;++i){bits[i]=-1;wn[i]=0;wd[i]=0;}
    Result r=run(n,x,nx,b,nb,bits,wn,wd,cap,w,mode==1);
    line(r.status);line(r.reason);line(r.row);line(r.done);line(r.read_x);line(r.read_b);
    line(r.has_mean);line(r.num);line(r.den);line(cap);
    for(I i=0;i<cap;++i){line(bits[i]);line(wn[i]);line(wd[i]);}
    free(wd);free(wn);free(bits);free(b);free(x);return 0;
}
