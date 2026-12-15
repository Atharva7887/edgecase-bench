#include <cstdint>
#include <vector>

static int merge_count(std::vector<int32_t>& a, std::vector<int32_t>& tmp, int lo, int hi) {
    if (hi - lo < 2) return 0;
    int mid = (lo + hi) / 2;
    int inv = merge_count(a, tmp, lo, mid) + merge_count(a, tmp, mid, hi);
    int i = lo, j = mid, k = lo;
    while (i < mid && j < hi) {
        if (a[i] <= a[j]) tmp[k++] = a[i++];
        else { inv += mid - i; tmp[k++] = a[j++]; }
    }
    while (i < mid) tmp[k++] = a[i++];
    while (j < hi) tmp[k++] = a[j++];
    for (int t = lo; t < hi; ++t) a[t] = tmp[t];
    return inv;
}

uint64_t count_inversions(const std::vector<int32_t>& input) {
    std::vector<int32_t> a(input), tmp(input.size());
    return merge_count(a, tmp, 0, (int)a.size());
}
