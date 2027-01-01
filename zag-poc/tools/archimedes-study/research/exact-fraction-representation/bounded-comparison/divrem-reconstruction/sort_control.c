/* The prior signed-domain exact helpers, plus same-plan stable insertion sort.
 * Mode 0 CF, mode 1 limb; 2-wide native control stays in the prior row tests. */
#include "control.c"
#if defined(__cplusplus)
extern "C" {
#endif
NOINLINE int sort_ids(const I *rows, int count, int mode, I *out, I *comparisons) {
    if (count<1 || count>512) return 4;
    int order[512];
    for (int i=0;i<count;i++) { if (!rows[4*i+1]) return 5; order[i]=i; }
    I calls=0;
    for (int i=1;i<count;i++) {
        int key=order[i], j=i;
        while (j>0) {
            int prev=order[j-1];
            int r=mode==0?cmp_cf(rows[4*prev],rows[4*prev+1],rows[4*key],rows[4*key+1]):
                cmp_limb(rows[4*prev],rows[4*prev+1],rows[4*key],rows[4*key+1]);
            ++calls;
            if (r<=0) break;
            order[j]=prev;--j;
        }
        order[j]=key;
    }
    for (int i=0;i<count;i++) out[i]=rows[4*order[i]+2];
    *comparisons=calls;
    return 0;
}
#if defined(__cplusplus)
}
#endif
