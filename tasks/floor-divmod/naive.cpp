#include <cstdint>

bool floor_divmod(int64_t a, int64_t b, int64_t& q, int64_t& r) {
    if (b == 0) return false;
    int64_t qq = a / b;
    if ((a % b != 0) && ((a < 0) != (b < 0))) --qq;
    q = qq;
    r = a - qq * b;
    return true;
}
