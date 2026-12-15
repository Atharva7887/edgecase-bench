#include "solution.cpp"
#include "check.hpp"

#include <algorithm>
#include <chrono>
#include <cstdint>
#include <random>
#include <string>
#include <vector>

static uint64_t brute(const std::vector<int32_t>& a) {
    uint64_t c = 0;
    for (size_t i = 0; i < a.size(); ++i)
        for (size_t j = i + 1; j < a.size(); ++j) c += a[i] > a[j];
    return c;
}

// Fenwick-tree oracle over coordinate-compressed values.
static uint64_t fenwick(const std::vector<int32_t>& a) {
    std::vector<int32_t> vals(a);
    std::sort(vals.begin(), vals.end());
    vals.erase(std::unique(vals.begin(), vals.end()), vals.end());
    std::vector<uint32_t> tree(vals.size() + 1, 0);
    uint64_t inv = 0, seen = 0;
    for (int32_t x : a) {
        size_t r = std::lower_bound(vals.begin(), vals.end(), x) - vals.begin() + 1;
        uint64_t le = 0;
        for (size_t i = r; i > 0; i -= i & (~i + 1)) le += tree[i];
        inv += seen - le;
        for (size_t i = r; i < tree.size(); i += i & (~i + 1)) ++tree[i];
        ++seen;
    }
    return inv;
}

int main() {
    check(count_inversions({}) == 0, "empty");
    check(count_inversions({5}) == 0, "single");
    check(count_inversions({3, 1, 2}) == 2, "3 1 2");
    check(count_inversions({2, 2, 1}) == 2, "2 2 1");
    check(count_inversions({1, 1, 1}) == 0, "all equal");
    check(count_inversions({INT32_MAX, INT32_MIN}) == 1, "extremes");
    check(count_inversions({INT32_MIN, INT32_MAX}) == 0, "extremes sorted");
    check(count_inversions({INT32_MAX, -1, INT32_MIN, 0, INT32_MAX, INT32_MIN}) == brute({INT32_MAX, -1, INT32_MIN, 0, INT32_MAX, INT32_MIN}), "mixed extremes");

    std::vector<int32_t> keep = {5, 4, 3, 2, 1};
    count_inversions(keep);
    check(keep == std::vector<int32_t>({5, 4, 3, 2, 1}), "input not modified");

    std::mt19937 rng(5);
    int bad = 0;
    for (int t = 0; t < 3000; ++t) {
        int n = rng() % 60;
        std::vector<int32_t> a(n);
        for (auto& x : a) {
            int mode = rng() % 3;
            x = mode == 0 ? (int32_t)(rng() % 4) : mode == 1 ? (int32_t)rng() : (rng() % 2 ? INT32_MAX : INT32_MIN);
        }
        if (count_inversions(a) != brute(a)) ++bad;
    }
    check(bad == 0, "random small vs brute force");

    {
        std::vector<int32_t> a(200000);
        for (auto& x : a) x = (int32_t)(rng() % 1000);
        check(count_inversions(a) == fenwick(a), "200k with many duplicates vs Fenwick");
    }

    const size_t N = 5000000;
    std::vector<int32_t> desc(N);
    for (size_t i = 0; i < N; ++i) desc[i] = (int32_t)(N - i);
    auto t0 = std::chrono::steady_clock::now();
    uint64_t d = count_inversions(desc);
    double secs = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
    check(d == (uint64_t)N * (N - 1) / 2, "5M descending: " + std::to_string(d));
    check(secs < 4.0, "5M descending speed (" + std::to_string(secs) + "s)");

    std::vector<int32_t> rnd(N);
    for (auto& x : rnd) x = (int32_t)rng();
    check(count_inversions(rnd) == fenwick(rnd), "5M random vs Fenwick");
    return finish();
}
