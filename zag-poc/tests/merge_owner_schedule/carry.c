static void merge_carry(const int64_t *a, int64_t *b, int lo, int mid, int hi, int *comparisons) {
    int i=lo,j=mid,k=lo;
    if(i>=mid || j>=hi){
        for(;k<hi;++k) b[k]=a[k];
        return;
    }
    int64_t left=a[i],right=a[j];
    while(i<mid && j<hi){
        ++*comparisons;
        if(left<=right){
            b[k]=left;
            if(++i<mid) left=a[i];
        }else{
            b[k]=right;
            if(++j<hi) right=a[j];
        }
        ++k;
    }
    if(i<mid){
        b[k++]=left;++i;
        while(i<mid) b[k++]=a[i++];
    }
    if(j<hi){
        b[k++]=right;++j;
        while(j<hi) b[k++]=a[j++];
    }
}
