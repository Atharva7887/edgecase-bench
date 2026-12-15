#include <cstdint>
#include <string>

bool parse_int64(const std::string& s, int base, int64_t& out) {
    if (base < 2 || base > 36) return false;
    size_t i = 0;
    bool neg = false;
    if (i < s.size() && (s[i] == '+' || s[i] == '-')) {
        neg = s[i] == '-';
        ++i;
    }
    if (i == s.size()) return false;
    // Accumulate the magnitude as unsigned, bounded by 2^63 (for negatives) or 2^63 - 1.
    const uint64_t limit = neg ? (uint64_t{1} << 63) : (uint64_t{1} << 63) - 1;
    uint64_t value = 0;
    for (; i < s.size(); ++i) {
        const char c = s[i];
        int d;
        if (c >= '0' && c <= '9') d = c - '0';
        else if (c >= 'a' && c <= 'z') d = c - 'a' + 10;
        else if (c >= 'A' && c <= 'Z') d = c - 'A' + 10;
        else return false;
        if (d >= base) return false;
        if (value > (limit - static_cast<uint64_t>(d)) / static_cast<uint64_t>(base)) {
            // Out of range, but keep scanning so that invalid syntax later still reports false
            // (both cases return false, so we can stop here).
            return false;
        }
        value = value * static_cast<uint64_t>(base) + static_cast<uint64_t>(d);
    }
    if (neg) {
        out = value == (uint64_t{1} << 63) ? INT64_MIN : -static_cast<int64_t>(value);
    } else {
        out = static_cast<int64_t>(value);
    }
    return true;
}
