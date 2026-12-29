#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>

int clip_axis(int64_t,int64_t,int64_t,int64_t,int64_t*);

int main(int argc,char **argv) {
    if (argc!=2) return 2;
    FILE *f=fopen(argv[1],"rb");
    if (!f) return 2;
    int64_t row[5],out[2];
    size_t n;
    while ((n=fread(row,sizeof(*row),5,f))==5) {
        out[0]=112358;out[1]=-271828;
        int found=clip_axis(row[0],row[1],row[2],row[3],row[4]?NULL:out);
        printf("%d\n%" PRId64 "\n%" PRId64 "\n",found,out[0],out[1]);
    }
    int err=ferror(f) || n!=0;
    fclose(f);
    return err?2:0;
}
