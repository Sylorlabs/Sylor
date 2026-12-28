#include <stddef.h>
#include <stdint.h>

struct HeaderCounts {
    int32_t len;
    int32_t cap;
};

template<class T> struct ListHeader {
    const T* data;
    HeaderCounts counts;
};

static_assert(sizeof(HeaderCounts) == 8);
static_assert(offsetof(ListHeader<uint8_t>, counts) == sizeof(void*));
static_assert(sizeof(ListHeader<uint8_t>) == sizeof(void*) + 8);

#if READER_KIND == 0
template<class T> static inline int32_t read_len(ListHeader<T> xs) {
    return xs.counts.len;
}
#define READ_LEN(header) read_len(header)
#elif READER_KIND == 1
static inline int32_t read_len(const HeaderCounts& counts) {
    return counts.len;
}
#define READ_LEN(header) read_len((header).counts)
#else
#error Choose template (0) or explicitly shared (1).
#endif

#include "types.inc"

// Same link-visible test boundary; neither actual reader is forced out of line.
extern "C" uint64_t collect(const HeaderCounts* input) {
    uint64_t acc = 0;
#include "calls.inc"
    return acc;
}
