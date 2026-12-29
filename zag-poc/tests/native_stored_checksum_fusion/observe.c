#include <stddef.h>
#include <stdint.h>

// Compile outside LTO: the producer cannot know which bytes are observed.
uint64_t consume_wire(const uint8_t *bytes, size_t n, size_t at) {
    return n + bytes[at] + bytes[n-1];
}
