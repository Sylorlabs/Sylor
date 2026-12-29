#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
/* Same eight-byte element stride as the pinned Sylor program. Every
   input is signed int32 already; thresholds prevent index/count overflow. */
static void merge(const int64_t *a, int64_t *b, int lo, int mid, int hi, int *comparisons) {
    int i=lo,j=mid,k=lo;
    while(i<mid && j<hi){
        ++*comparisons;
        if(a[i]<=a[j]) b[k++]=a[i++];
        else b[k++]=a[j++];
    }
    while(i<mid) b[k++]=a[i++];
    while(j<hi) b[k++]=a[j++];
}
int main(int argc, char **argv) {
    assert(argc==5);
    int n=atoi(argv[2]), count=0;
    assert(n>=0 && n<=262144);
    int owner=!strcmp(argv[3],"owner");
    int64_t *a=(int64_t *)malloc((n+1)*sizeof(*a)), *b=(int64_t *)malloc((n+1)*sizeof(*b));
    int64_t *src=a,*dst=b;
    FILE *in=fopen(argv[1],"rb");
    assert(in && a && b && fread(a,sizeof(*a),n,in)==(size_t)n);
    fclose(in);
    for(int w=1;w<n;w*=2){
        for(int lo=0;lo<n;lo+=w*2){
            int mid=lo+w,hi=lo+w*2;
            if(mid>n) mid=n;
            if(hi>n) hi=n;
            if(owner || mid<hi) merge(src,dst,lo,mid,hi,&count);
            if(!owner && mid<hi) memcpy(src+lo,dst+lo,(hi-lo)*sizeof(*src));
        }
        if(owner){int64_t *t=src;src=dst;dst=t;}
    }
    FILE *out=fopen(argv[4],"wb");
    int64_t cmp=count;
    assert(out && fwrite(&cmp,sizeof(cmp),1,out)==1 && fwrite(src,sizeof(*src),n,out)==(size_t)n);
    assert(fclose(out)==0);
    free(a);free(b);
    return 0;
}
