// Correctly rounded decimal -> double.
//
// 1. Parse into a digit string D (no leading/trailing zeros) and a decimal exponent e, so the
//    value is v = D * 10^e.
// 2. Get a close guess x with long double arithmetic.
// 3. Fix the guess exactly: compare v against the midpoints between x and its neighbours using
//    big-integer arithmetic (only multiply, shift and compare are needed), and step to the
//    neighbour while v is beyond a midpoint. Ties go to the even mantissa.

#include <algorithm>
#include <cfloat>
#include <cmath>
#include <cstdint>
#include <stdexcept>
#include <string>
#include <vector>

namespace parse_double_detail {

struct Big {
    std::vector<uint32_t> limb;  // little-endian, no leading zero limbs; empty means 0

    void trim() {
        while (!limb.empty() && limb.back() == 0) limb.pop_back();
    }
    void mul_small(uint32_t m) {
        uint64_t carry = 0;
        for (auto& x : limb) {
            uint64_t t = static_cast<uint64_t>(x) * m + carry;
            x = static_cast<uint32_t>(t);
            carry = t >> 32;
        }
        if (carry) limb.push_back(static_cast<uint32_t>(carry));
        trim();
    }
    void add_small(uint32_t a) {
        uint64_t carry = a;
        for (size_t i = 0; i < limb.size() && carry; ++i) {
            uint64_t t = static_cast<uint64_t>(limb[i]) + carry;
            limb[i] = static_cast<uint32_t>(t);
            carry = t >> 32;
        }
        if (carry) limb.push_back(static_cast<uint32_t>(carry));
    }
    void add(const Big& o) {
        if (limb.size() < o.limb.size()) limb.resize(o.limb.size(), 0);
        uint64_t carry = 0;
        for (size_t i = 0; i < limb.size(); ++i) {
            uint64_t t = static_cast<uint64_t>(limb[i]) + (i < o.limb.size() ? o.limb[i] : 0) + carry;
            limb[i] = static_cast<uint32_t>(t);
            carry = t >> 32;
        }
        if (carry) limb.push_back(static_cast<uint32_t>(carry));
    }
    void shl(uint64_t bits) {
        if (limb.empty() || bits == 0) return;
        const unsigned r = static_cast<unsigned>(bits % 32);
        if (r) {
            uint32_t carry = 0;
            for (auto& x : limb) {
                uint32_t nx = (x << r) | carry;
                carry = x >> (32 - r);
                x = nx;
            }
            if (carry) limb.push_back(carry);
        }
        limb.insert(limb.begin(), static_cast<size_t>(bits / 32), 0u);
    }
    void mul_u64(uint64_t m) {
        Big hi = *this;
        mul_small(static_cast<uint32_t>(m));
        hi.mul_small(static_cast<uint32_t>(m >> 32));
        hi.shl(32);
        add(hi);
    }
    void mul_pow10(uint64_t k) {
        static const uint32_t small[] = {1, 10, 100, 1000, 10000, 100000, 1000000, 10000000, 100000000};
        while (k >= 9) {
            mul_small(1000000000u);
            k -= 9;
        }
        if (k) mul_small(small[k]);
    }
};

inline int compare(const Big& a, const Big& b) {
    if (a.limb.size() != b.limb.size()) return a.limb.size() < b.limb.size() ? -1 : 1;
    for (size_t i = a.limb.size(); i-- > 0;)
        if (a.limb[i] != b.limb[i]) return a.limb[i] < b.limb[i] ? -1 : 1;
    return 0;
}

// y = m * 2^q exactly, for finite y >= 0. Zero uses q = -1074 so it lines up with the subnormals.
inline void decompose(double y, uint64_t& m, long long& q) {
    if (y == 0) {
        m = 0;
        q = -1074;
        return;
    }
    int k = 0;
    double f = std::frexp(y, &k);
    m = static_cast<uint64_t>(std::ldexp(f, 53));
    q = static_cast<long long>(k) - 53;
    while (q < -1074) {  // subnormals: m has trailing zero bits, shift them into q
        m >>= 1;
        ++q;
    }
}

}  // namespace parse_double_detail

double parse_double(const std::string& s) {
    using namespace parse_double_detail;
    const size_t n = s.size();
    size_t i = 0;
    bool negative = false;
    if (i < n && (s[i] == '+' || s[i] == '-')) {
        negative = s[i] == '-';
        ++i;
    }
    std::string digits;  // significant digits, leading zeros dropped
    long long frac_digits = 0;
    bool any_digit = false, seen_dot = false;
    for (; i < n; ++i) {
        const char c = s[i];
        if (c >= '0' && c <= '9') {
            any_digit = true;
            if (!(digits.empty() && c == '0')) digits.push_back(c);
            if (seen_dot) ++frac_digits;
        } else if (c == '.' && !seen_dot) {
            seen_dot = true;
        } else {
            break;
        }
    }
    if (!any_digit) throw std::invalid_argument("no digits");
    long long exp10 = 0;
    if (i < n && (s[i] == 'e' || s[i] == 'E')) {
        ++i;
        bool exp_negative = false;
        if (i < n && (s[i] == '+' || s[i] == '-')) {
            exp_negative = s[i] == '-';
            ++i;
        }
        bool exp_digit = false;
        for (; i < n && s[i] >= '0' && s[i] <= '9'; ++i) {
            exp_digit = true;
            if (exp10 < 1000000000000LL) exp10 = exp10 * 10 + (s[i] - '0');  // saturate
        }
        if (!exp_digit) throw std::invalid_argument("empty exponent");
        if (exp_negative) exp10 = -exp10;
    }
    if (i != n) throw std::invalid_argument("unexpected character");

    const double zero = negative ? -0.0 : 0.0;
    const double inf = negative ? -HUGE_VAL : HUGE_VAL;
    if (digits.empty()) return zero;
    long long e = exp10 - frac_digits;
    while (digits.back() == '0') {
        digits.pop_back();
        ++e;
    }
    const long long nd = static_cast<long long>(digits.size());
    const long long magnitude = nd + e;  // 10^(magnitude-1) <= v < 10^magnitude
    if (magnitude > 310) return inf;
    if (magnitude < -330) return zero;

    // Initial guess from the leading 19 digits.
    const long long head_len = std::min<long long>(nd, 19);
    uint64_t head = 0;
    for (long long k = 0; k < head_len; ++k) head = head * 10 + static_cast<uint64_t>(digits[k] - '0');
    const long double guess = static_cast<long double>(head) * std::pow(10.0L, static_cast<long double>(e + nd - head_len));
    double x = guess > static_cast<long double>(DBL_MAX) ? DBL_MAX : static_cast<double>(guess);

    // Exact v = D * 10^e as L0 / R0 (both integers).
    Big L0, R0;
    for (long long k = 0; k < nd; k += 9) {
        const long long len = std::min<long long>(9, nd - k);
        uint32_t chunk = 0, scale = 1;
        for (long long t = 0; t < len; ++t) {
            chunk = chunk * 10 + static_cast<uint32_t>(digits[k + t] - '0');
            scale *= 10;
        }
        L0.mul_small(scale);
        L0.add_small(chunk);
    }
    R0.limb = {1};
    if (e > 0) L0.mul_pow10(static_cast<uint64_t>(e));
    if (e < 0) R0.mul_pow10(static_cast<uint64_t>(-e));

    // sign of (v - M * 2^Q)
    auto compare_v = [&](uint64_t M, long long Q) {
        Big L = L0, R = R0;
        if (Q < 0) L.shl(static_cast<uint64_t>(-Q));
        R.mul_u64(M);
        if (Q > 0) R.shl(static_cast<uint64_t>(Q));
        return compare(L, R);
    };
    // midpoint of adjacent a < b, as M * 2^Q
    auto midpoint = [](uint64_t ma, long long qa, uint64_t mb, long long qb, uint64_t& M, long long& Q) {
        const long long q = std::min(qa, qb);
        M = (ma << (qa - q)) + (mb << (qb - q));
        Q = q - 1;
    };

    for (;;) {
        uint64_t mx;
        long long qx;
        decompose(x, mx, qx);
        uint64_t mb, M;
        long long qb, Q;
        const bool top = x == DBL_MAX;
        if (top) {
            mb = uint64_t{1} << 53;  // 2^1024, the "next" value past DBL_MAX
            qb = qx;
        } else {
            decompose(std::nextafter(x, HUGE_VAL), mb, qb);
        }
        midpoint(mx, qx, mb, qb, M, Q);
        int c = compare_v(M, Q);
        if (c > 0 || (c == 0 && (mx & 1))) {
            if (top) return inf;
            x = std::nextafter(x, HUGE_VAL);
            continue;
        }
        if (x > 0) {
            const double prev = std::nextafter(x, 0.0);
            uint64_t ma;
            long long qa;
            decompose(prev, ma, qa);
            midpoint(ma, qa, mx, qx, M, Q);
            c = compare_v(M, Q);
            if (c < 0 || (c == 0 && (mx & 1))) {
                x = prev;
                continue;
            }
        }
        break;
    }
    return negative ? -x : x;
}
