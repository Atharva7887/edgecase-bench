#include <cstdint>
#include <vector>

uint64_t count_inversions(const std::vector<int32_t>& input) {
    const size_t n = input.size();
    if (n < 2) return 0;
    std::vector<int32_t> a(input), buf(n);
    uint64_t inversions = 0;
    // Bottom-up merge sort; on ties take from the left run so equal values are not counted.
    for (size_t width = 1; width < n; width *= 2) {
        for (size_t lo = 0; lo < n; lo += 2 * width) {
            const size_t mid = lo + width < n ? lo + width : n;
            const size_t hi = lo + 2 * width < n ? lo + 2 * width : n;
            size_t i = lo, j = mid, k = lo;
            while (i < mid && j < hi) {
                if (a[j] < a[i]) {
                    inversions += mid - i;
                    buf[k++] = a[j++];
                } else {
                    buf[k++] = a[i++];
                }
            }
            while (i < mid) buf[k++] = a[i++];
            while (j < hi) buf[k++] = a[j++];
        }
        a.swap(buf);
    }
    return inversions;
}
