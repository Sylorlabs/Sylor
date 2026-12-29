/* In-memory timing wrapper for the exact verified GCC CSV control source. */
#ifndef _POSIX_C_SOURCE
#define _POSIX_C_SOURCE 200809L
#endif
#include <time.h>
#define main csv_verified_wire_main
#include "csv_common.c"
#undef main

typedef struct { uint64_t parse_ok, encode_ok, bytes, digest; } Summary;
static volatile uint64_t warmup_sink;

static uint64_t step(uint64_t h, uint64_t v) {
    /* Between steps h is <= 2^30-1; v <= INT32_MAX, or byte/status.
       Exactly the same expression is safely representable as signed i64. */
    return (h * UINT64_C(33) + v + UINT64_C(1)) & UINT64_C(1073741823);
}
static inline void observe(Summary *s, const Result *r) {
    s->parse_ok += (uint64_t)r->parse_ok;
    s->encode_ok += (uint64_t)r->encode_ok;
    s->bytes += (uint64_t)r->output.len;
    uint64_t h = step(s->digest, (uint64_t)r->parse_ok);
    h = step(h, (uint64_t)r->encode_ok);
    h = step(h, (uint64_t)r->output.len);
    for (size_t i = 0; i < r->output.len; ++i) h = step(h, r->output.data[i]);
    s->digest = h;
}
static int phase(const Byte *input, size_t size, const int32_t caps[6],
                 int mat, int32_t count, const Result *digest_only, Summary *s) {
    if (digest_only) {
        for (int32_t i = 0; i < count; ++i) observe(s, digest_only);
    } else {
        for (int32_t i = 0; i < count; ++i) {
            Result r = transform(input, size, caps, mat, NULL);
            if (r.internal_error) return 0;
            observe(s, &r);
            free(r.output.data);
        }
    }
    return 1;
}
static int now_ns(clockid_t id, uint64_t *out) {
    struct timespec t;
    if (clock_gettime(id, &t) || t.tv_sec < 0 || t.tv_nsec < 0 ||
        t.tv_nsec >= 1000000000L)
        return 0;
    const uint64_t sec = (uint64_t)t.tv_sec;
    const uint64_t nsec = (uint64_t)t.tv_nsec;
    if (sec > (UINT64_MAX - nsec) / UINT64_C(1000000000)) return 0;
    *out = sec * UINT64_C(1000000000) + nsec;
    return 1;
}
int main(int argc, char **argv) {
    if (argc != 11) return 2;
    int32_t caps[6], reps, warmups;
    for (int i = 0; i < 6; ++i) if (!integer(argv[i + 2], &caps[i])) return 2;
    if (!integer(argv[9], &reps) || !integer(argv[10], &warmups) || reps < 1 || warmups < 0)
        return 2;
    const char *mode = argv[8];
    const int wire_mat = strcmp(mode, "wm0") == 0;
    const int wire_fwd = strcmp(mode, "wf0") == 0;
    const int wire = wire_mat || wire_fwd;
    const int fwd = wire_fwd || strcmp(mode, "fwd") == 0;
    const int dig = strcmp(mode, "dig") == 0;
    if (!wire && !fwd && !dig && strcmp(mode, "mat") && strcmp(mode, "aa0") && strcmp(mode, "aa1"))
        return 2;
    if (wire && (reps != 1 || warmups != 0)) return 2;
    Byte *input = NULL;size_t len = 0;
    if (!file_input(argv[1], &input, &len)) return 2;
    if (wire) {
        Result r = transform(input, len, caps, !fwd, NULL);
        free(input);
        if (r.internal_error) return 2;
        int ok = printf("%d|%d|%zu|", r.parse_ok, r.encode_ok, r.output.len) > 0;
        if (r.output.len && fwrite(r.output.data, 1, r.output.len, stdout) != r.output.len)
            ok = 0;
        free(r.output.data);
        return ok && fflush(stdout) == 0 ? 0 : 2;
    }
    Result held = {0,0,0,{NULL,0,0}};
    const Result *precomputed = NULL;
    if (dig) {
        held = transform(input, len, caps, 1, NULL);
        if (held.internal_error) { free(input);return 2; }
        precomputed = &held;
    }
    Summary warm = {0,0,0,UINT64_C(17)};
    Summary measured = {0,0,0,UINT64_C(17)};
    uint64_t wall_start = 0, wall_end = 0, cpu_start = 0, cpu_end = 0;
    int ok = phase(input, len, caps, !fwd, warmups, precomputed, &warm);
    if (ok) warmup_sink = warm.digest;
    ok = ok && now_ns(CLOCK_MONOTONIC, &wall_start) &&
               now_ns(CLOCK_THREAD_CPUTIME_ID, &cpu_start) &&
               phase(input, len, caps, !fwd, reps, precomputed, &measured) &&
               now_ns(CLOCK_THREAD_CPUTIME_ID, &cpu_end) &&
               now_ns(CLOCK_MONOTONIC, &wall_end);
    free(held.output.data);free(input);
    if (!ok || wall_end < wall_start || cpu_end < cpu_start) return 2;
    return printf("%" PRIu64 "|%" PRIu64 "|%" PRId32 "|%" PRIu64 "|%" PRIu64
                  "|%" PRIu64 "|%" PRIu64 "\n",
                  wall_end - wall_start, cpu_end - cpu_start, reps,
                  measured.parse_ok, measured.encode_ok, measured.bytes,
                  measured.digest) > 0 && fflush(stdout) == 0 ? 0 : 2;
}
