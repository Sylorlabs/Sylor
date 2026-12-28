// Standalone matched scalar reference. Use -O3 -march=native -ffp-contract=off
// -fno-fast-math -fno-tree-loop-vectorize -fno-tree-slp-vectorize.
#include <bit>
#include <cstdint>
#include <cstdio>
#include <limits>
#include <memory>
#include <string_view>

static_assert(sizeof(double) == 8 && std::numeric_limits<double>::is_iec559 && std::endian::native == std::endian::little);

static int parse(std::string_view s, std::int64_t limit) {
    if (s.empty() || s.size() > 10) return -1;
    std::int64_t x = 0;
    for (char c : s) {
        const int d = c - '0';
        if (d < 0 || d > 9) return -1;
        x = x * 10 + d;
        if (x > limit) return -1;
    }
    return static_cast<int>(x);
}

static void fill(double* src, std::int64_t n, std::int64_t seed) {
    std::int64_t p = seed;
    for (std::int64_t i = 0; i < n; ++i) {
        p = (p * 25173 + 13849) & 65535;
        const auto sample = (p & 2047) - 1024;
        src[i] = static_cast<double>(sample) * 0.0009765625;
    }
}

static void biquad_f64(const double* src, double* dst, std::int64_t n) {
    double s1 = 0.0, s2 = 0.0;
    for (std::int64_t i = 0; i < n; ++i) {
        const double x = src[i];
        const double y = (0.5 * x) + s1;
        const double next1 = ((0.375 * x) - (0.25 * y)) + s2;
        const double next2 = (0.125 * x) - (0.125 * y);
        dst[i] = y;
        s1 = next1;
        s2 = next2;
    }
    dst[n] = s1;
    dst[n + 1] = s2;
}

int main(int argc, char** argv) {
    if (argc != 3) return 2;
    const int n = parse(argv[1], 1048576), seed = parse(argv[2], 65535);
    if (n < 0 || seed < 0) return 2;
    const auto count = static_cast<std::size_t>(n) + 2;
    const auto src = std::make_unique_for_overwrite<double[]>(count);
    const auto dst = std::make_unique_for_overwrite<double[]>(count);
    fill(src.get(), n, seed);
    biquad_f64(src.get(), dst.get(), n);
    return std::fwrite(dst.get(), sizeof(double), count, stdout) == count ? 0 : 3;
}
