/* Source-only, same implementation is valid C17 and C++20. No timing code.
 * Read deterministic generator text: rate PPQ horizon segments events,
 * then (start,bpm_num,bpm_den), then preordered (event_id,tick).
 * Explicit nonnegative i64 semantics carried in uint64_t to avoid signed UB.
 * Strictly refuse if bounded representation cannot honor complete map horizon.
 * Native BigInt basis fallback intentionally absent; never approximate exact. */
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#define MAX_I UINT64_C(9223372036854775807)
#define MAX_SEGS 1024
#define MAX_EVENTS 2000000
typedef uint64_t U;
typedef struct { U q,r; } Pair;
typedef struct { U pair_comp,one_step,integer_step,direct_divrem,doubling,duplicates,advances; } Stats;
typedef struct { U start,bpm_n,bpm_d,D; Pair prefix,step; double sec_prefix; } Seg;
typedef struct { U idx,tick; Pair val; int ready; Stats stats; } Cursor;
static int mul(U a,U b,U *z){if(a>MAX_I||b>MAX_I||(a&&b>MAX_I/a))return 0;*z=a*b;return 1;}
static int add_u(U a,U b,U *z){if(a>MAX_I||b>MAX_I||a>MAX_I-b)return 0;*z=a+b;return 1;}
static U gcd_u(U a,U b){while(b){U r=a%b;a=b;b=r;}return a;}
static int pair_add(Pair a,Pair b,U D,Pair *z,Stats *s){
    if(!D||D>MAX_I||a.q>MAX_I||b.q>MAX_I||a.r>=D||b.r>=D)return 0;
    U gap=D-b.r,carry=a.r>=gap,q;
    z->r=carry?a.r-gap:a.r+b.r;
    if(!add_u(a.q,b.q,&q)||!add_u(q,carry,&z->q))return 0;
    s->pair_comp++;return 1;
}
static int advance(Pair a,Pair step,U D,U delta,Pair *z,Stats *s){
    if(!D||D>MAX_I||a.q>MAX_I||step.q>MAX_I||a.r>=D||step.r>=D||delta>MAX_I)return 0;
    if(!delta){*z=a;return 1;}
    if(delta==1){s->one_step++;return pair_add(a,step,D,z,s);}
    U qpart;
    if(!mul(step.q,delta,&qpart)||!add_u(a.q,qpart,&a.q))return 0;
    if(!step.r){s->integer_step++;*z=a;return 1;}
    U part,res;
    if(mul(step.r,delta,&part)&&add_u(a.r,part,&res)){
        U carry=res/D;
        s->direct_divrem++;
        if(!add_u(a.q,carry,&a.q))return 0;
        a.r=res%D;*z=a;return 1;
    }
    /* Residual product doesn't fit; no full numerator or wider type. */
    s->doubling++;
    Pair term={0,step.r},tmp;
    while(delta){
        if(delta&1){if(!pair_add(a,term,D,&tmp,s))return 0;a=tmp;}
        delta/=2;
        if(delta){if(!pair_add(term,term,D,&tmp,s))return 0;term=tmp;}
    }
    *z=a;return 1;
}
/* Reduce numerator factors against all denominator factors before checked
 * multiplication. This conservatively refuses slope numerator/denominator
 * products that still need a wider initial factor representation. */
static int slope(U rate,U ppq,U bn,U bd,U *n,U *d){
    U ns[3]={rate,60,bd},ds[2]={ppq,bn},g;
    for(int i=0;i<3;i++)for(int j=0;j<2;j++){
        g=gcd_u(ns[i],ds[j]);ns[i]/=g;ds[j]/=g;
    }
    U a,b;
    if(!mul(ns[0],ns[1],&a)||!mul(a,ns[2],n)||!mul(ds[0],ds[1],&b))return 0;
    *d=b;return *d>0;
}
static int plan(Seg *m,U len,U rate,U ppq,U horizon){
    Pair p={0,0};U oldD=1;double sec=0;Stats planning={0,0,0,0,0,0,0};
    for(U i=0;i<len;i++){
        U n,d,lcm,scale0,scale1,g,end=i+1<len?m[i+1].start:horizon;
        if(!slope(rate,ppq,m[i].bpm_n,m[i].bpm_d,&n,&d))return 0;
        g=gcd_u(oldD,d);
        if(!mul(oldD/g,d,&lcm)||!lcm)return 0;
        scale0=lcm/oldD;scale1=lcm/d;
        m[i].D=lcm;m[i].prefix.q=p.q;
        if(!mul(p.r,scale0,&m[i].prefix.r))return 0;
        m[i].step.q=n/d;
        if(!mul(n%d,scale1,&m[i].step.r))return 0;
        m[i].sec_prefix=sec;
        if(!advance(m[i].prefix,m[i].step,lcm,end-m[i].start,&p,&planning))return 0;
        if(p.q==MAX_I&&p.r)return 0; /* ceiling observer bound across horizon */
        g=gcd_u(p.r,lcm);p.r/=g;oldD=lcm/g;
        sec+=((double)(end-m[i].start)/(double)ppq*60.0)/
             ((double)m[i].bpm_n/(double)m[i].bpm_d);
    }
    return 1;
}
static int query(Cursor *c,const Seg *m,U len,U t,int phase,Pair *z){
    Cursor trial=*c;U j=trial.idx,origin;
    if(trial.ready&&t<trial.tick)return 0;
    if(trial.ready&&t==trial.tick){c->stats.duplicates++;*z=c->val;return 1;}
    while(j+1<len&&m[j+1].start<=t){j++;trial.stats.advances++;}
    Pair a;
    if(!phase||!trial.ready||j!=trial.idx){a=m[j].prefix;origin=m[j].start;}
    else{a=trial.val;origin=trial.tick;}
    if(t<origin||!advance(a,m[j].step,m[j].D,t-origin,z,&trial.stats))return 0;
    if(z->q==MAX_I&&z->r)return 0;
    trial.idx=j;trial.tick=t;trial.ready=1;trial.val=*z;*c=trial;
    return 1;
}
int main(void){
    U rate,ppq,horizon,len,events;
    if(scanf("%" SCNu64 " %" SCNu64 " %" SCNu64 " %" SCNu64 " %" SCNu64,
             &rate,&ppq,&horizon,&len,&events)!=5||!rate||rate>MAX_I||!ppq||ppq>MAX_I||
       horizon>MAX_I||!len||len>MAX_SEGS||events>MAX_EVENTS)return 2;
    Seg *m=(Seg*)calloc((size_t)len,sizeof(*m));if(!m)return 3;
    int result=0;
    for(U i=0;i<len;i++)if(scanf("%" SCNu64 " %" SCNu64 " %" SCNu64,&m[i].start,&m[i].bpm_n,&m[i].bpm_d)!=3||
            m[i].start>horizon||(!i&&m[i].start)||(i&&m[i].start<=m[i-1].start)||
            !m[i].bpm_n||!m[i].bpm_d||m[i].bpm_n>MAX_I||m[i].bpm_d>MAX_I){result=2;goto done;}
    if(!plan(m,len,rate,ppq,horizon)){fprintf(stderr,"exact bounded pair plan refused; no approximate fallback\n");result=4;goto done;}
    {
        Cursor direct={0,0,{0,0},0,{0,0,0,0,0,0,0}},phase=direct;
        U prev_id=0,prev_tick=0,wrong_ceil=0,wrong_floor=0;
        for(U i=0;i<events;i++){
            U id,t;Pair a,b;
            if(scanf("%" SCNu64 " %" SCNu64,&id,&t)!=2||id>MAX_I||t>horizon||
               (i&&t<prev_tick)||(i&&t==prev_tick&&id<=prev_id)){result=2;goto done;}
            if(!query(&direct,m,len,t,0,&a)||!query(&phase,m,len,t,1,&b)||a.q!=b.q||a.r!=b.r){result=5;goto done;}
            U w=a.q+(a.r!=0);
            /* Matching per-tick semantic controls; explicit IEEE binary64,
             * not a replacement for either exact observer. Never cast double
             * outside representable signed i64. */
            const Seg *s=&m[phase.idx];
            double approx=(s->sec_prefix+((double)(t-s->start)/(double)ppq*60.0)/
                          ((double)s->bpm_n/(double)s->bpm_d))*(double)rate;
            double f=floor(approx),c=ceil(approx);
            if(!isfinite(approx)||f<0||f>=9223372036854775808.0||c>=9223372036854775808.0){
                /* Distinct approximate control fails to represent whole value. */
                wrong_floor++;wrong_ceil++;
            }else{wrong_floor+=(U)f!=a.q;wrong_ceil+=(U)c!=w;}
            printf("%" PRIu64 ",%" PRIu64 ",%" PRIu64 ",%" PRIu64 ",%" PRIu64 ",%" PRIu64 "\n",id,t,a.q,w,w/127,w%127);
            prev_id=id;prev_tick=t;
        }
        fprintf(stderr,"direct_divrem=%" PRIu64 " phase_divrem=%" PRIu64 " phase_pair_comp=%" PRIu64
                " phase_doubling=%" PRIu64 " approx_floor_wrong=%" PRIu64 " approx_ceil_wrong=%" PRIu64 "\n",
                direct.stats.direct_divrem,phase.stats.direct_divrem,phase.stats.pair_comp,
                phase.stats.doubling,wrong_floor,wrong_ceil);
    }
done:
    free(m);return result;
}
