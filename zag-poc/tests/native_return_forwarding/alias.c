#include <stdint.h>
#include <assert.h>
struct Pair { int64_t first, second; };
static void produce(struct Pair *out, const struct Pair *read){
    out->first = 17;
    out->second = read->first;
}
int main(void){
    struct Pair staged={5,0}, direct=staged,temp;
    produce(&temp,&staged);
    staged=temp;
    produce(&direct,&direct);
    assert(staged.first==17 && staged.second==5);
    assert(direct.first==17 && direct.second==17);
}
