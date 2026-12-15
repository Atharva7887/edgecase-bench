#include "solution.cpp"
#include "check.hpp"

#include <cstdint>
#include <random>
#include <string>
#include <vector>

typedef __int128 i128;

static bool oracle(int64_t a, int64_t b, int64_t& q, int64_t& r) {
    if (b == 0) return false;
    i128 A = a, B = b;
    i128 Q = A / B;
    if ((A % B != 0) && ((A < 0) != (B < 0))) Q -= 1;
    if (Q < (i128)INT64_MIN || Q > (i128)INT64_MAX) return false;
    q = (int64_t)Q;
    r = (int64_t)(A - Q * B);
    return true;
}

static bool same(int64_t a, int64_t b) {
    const int64_t S = 0x1234567890ABCDEFLL;
    int64_t q1 = S, r1 = S, q2 = S, r2 = S;
    bool o1 = floor_divmod(a, b, q1, r1);
    bool o2 = oracle(a, b, q2, r2);
    return o1 == o2 && q1 == q2 && r1 == r2;
}

static void expect(int64_t a, int64_t b, bool ok, int64_t wq, int64_t wr) {
    const int64_t S = 77;
    int64_t q = S, r = S;
    bool got = floor_divmod(a, b, q, r);
    bool good = got == ok && (ok ? (q == wq && r == wr) : (q == S && r == S));
    check(good, "floor_divmod(" + std::to_string(a) + ", " + std::to_string(b) + ")");
}

int main() {
    expect(7, 2, true, 3, 1);
    expect(-7, 2, true, -4, 1);
    expect(7, -2, true, -4, -1);
    expect(-7, -2, true, 3, -1);
    expect(6, 3, true, 2, 0);
    expect(-6, 3, true, -2, 0);
    expect(0, -5, true, 0, 0);
    expect(5, 0, false, 0, 0);
    expect(0, 0, false, 0, 0);
    expect(INT64_MIN, -1, false, 0, 0);
    expect(INT64_MIN, 1, true, INT64_MIN, 0);
    expect(INT64_MIN, 3, true, -3074457345618258603LL, 1);
    expect(INT64_MIN, 2, true, -4611686018427387904LL, 0);
    expect(INT64_MAX, -1, true, -INT64_MAX, 0);
    expect(INT64_MAX, -2, true, -4611686018427387904LL, -1);
    expect(INT64_MIN, INT64_MAX, true, -2, INT64_MAX - 1);
    expect(INT64_MAX, INT64_MIN, true, -1, -1);
    expect(-1, INT64_MIN, true, 0, -1);
    expect(1, INT64_MIN, true, -1, INT64_MIN + 1);
    expect(INT64_MIN, INT64_MIN, true, 1, 0);

    std::vector<int64_t> edges = {INT64_MIN, INT64_MIN + 1, INT64_MIN + 2, -4611686018427387905LL,
                                  -3, -2, -1, 0, 1, 2, 3, 7, 4611686018427387904LL, INT64_MAX - 1, INT64_MAX};
    int bad = 0;
    for (int64_t a : edges)
        for (int64_t b : edges)
            if (!same(a, b)) ++bad;
    check(bad == 0, "all pairs of edge values (" + std::to_string(bad) + " mismatches)");

    std::mt19937_64 rng(99);
    bad = 0;
    for (int t = 0; t < 1000000; ++t) {
        int64_t a = (int64_t)rng(), b = (int64_t)rng();
        if (t % 3 == 0) b >>= (rng() % 63);
        if (t % 5 == 0) a = edges[rng() % edges.size()];
        if (!same(a, b)) ++bad;
    }
    check(bad == 0, "1M random pairs");
    return finish();
}
