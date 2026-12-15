#include <cstdint>

bool floor_divmod(int64_t a, int64_t b, int64_t& q, int64_t& r) {
    if (b == 0) return false;
    if (a == INT64_MIN && b == -1) return false;  // quotient 2^63 does not fit
    int64_t qq = a / b;  // truncates toward zero; cannot overflow now
    int64_t rr = a % b;  // same sign as a
    if (rr != 0 && ((rr < 0) != (b < 0))) {
        // rr and b have opposite signs, so rr + b cannot overflow, and qq <= 0 here, so qq - 1
        // cannot overflow (qq == INT64_MIN only when a == INT64_MIN and b == 1, where rr == 0).
        qq -= 1;
        rr += b;
    }
    q = qq;
    r = rr;
    return true;
}
