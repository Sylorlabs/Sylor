#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

struct HeaderCounts { int32_t len; int32_t cap; };
extern "C" uint64_t collect(const HeaderCounts*);

int main(int argc, char** argv) {
    if (argc != 4) return 2;
    const long count = strtol(argv[1], nullptr, 10);
    const uint64_t seed = strtoull(argv[2], nullptr, 10);
    const long mode = strtol(argv[3], nullptr, 10);
    if (count < 1 || count > 128 || mode < 0 || mode > 2) return 2;
    HeaderCounts inputs[128]{};
    uint64_t state = seed;
    for (long i = 0; i < count; ++i) {
        state = state * UINT64_C(6364136223846793005) + UINT64_C(1442695040888963407);
        const uint32_t u = static_cast<uint32_t>(state >> 32);
        int64_t value;
        if (mode == 0) {
            value = u % 65536;
        } else if (mode == 1) {
            value = static_cast<int64_t>(u) - INT64_C(2147483648);
        } else {
            const int32_t edges[] = { INT32_MIN, -1, 0, 1, INT32_MAX };
            value = edges[(static_cast<uint64_t>(i) + seed) % 5];
        }
        inputs[i] = {static_cast<int32_t>(value), 65535};
    }
    printf("%" PRIu64 "\n", collect(inputs));
}
