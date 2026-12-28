#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

int32_t c_reference(int32_t, int32_t, int32_t);
int32_t c_decision(int32_t, int32_t, int32_t);
int32_t cpp_reference(int32_t, int32_t, int32_t);
int32_t cpp_decision(int32_t, int32_t, int32_t);

static void check(int32_t x, int32_t lo, int32_t hi) {
    int32_t expected;
    if (hi <= lo || x <= lo) expected = lo;
    else if (x >= hi) expected = hi;
    else expected = x;
    if (c_reference(x,lo,hi) != expected || c_decision(x,lo,hi) != expected ||
        cpp_reference(x,lo,hi) != expected || cpp_decision(x,lo,hi) != expected) {
        fprintf(stderr, "clamp mismatch: %d %d %d\n", x, lo, hi);
        exit(1);
    }
}

static int32_t next_sample(uint32_t *state) {
    // Fixed deterministic sample stream. Conversion to signed is in range.
    *state = 1664525u * *state + 1013904223u;
    return (int32_t)((int64_t)*state + INT32_MIN);
}

int main(void) {
    const int32_t edge[] = {INT32_MIN, INT32_MIN+1, -7, -1, 0, 1, 5, INT32_MAX-1, INT32_MAX};
    for (size_t i=0;i<9;i++) for (size_t j=0;j<9;j++) for (size_t k=0;k<9;k++)
        check(edge[i],edge[j],edge[k]);
    uint32_t state=313u;
    for (size_t i=0;i<65536;i++) {
        int32_t x=next_sample(&state);
        int32_t lo=next_sample(&state);
        int32_t hi=next_sample(&state);
        check(x,lo,hi);
    }
    puts("66265 triples, four equivalent implementations per triple");
}
