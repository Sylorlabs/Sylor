#include <stdint.h>
#if defined(__cplusplus)
extern "C" {
#endif
// Canonical signed lower/upper pair. Inverted bounds must return lo.
int32_t clamp_reference(int32_t x, int32_t lo, int32_t hi) {
    int32_t m = x < hi ? x : hi;
    return lo < m ? m : lo;
}
int32_t clamp_decision_tree(int32_t x, int32_t lo, int32_t hi) {
    if (x < hi) return x < lo ? lo : x;
    return lo < hi ? hi : lo;
}
#if defined(__cplusplus)
}
#endif
