#include "solution.cpp"
#include "check.hpp"

#include <cstdint>
#include <random>
#include <string>

// Oracle using a 128-bit accumulator, capped to avoid overflowing it.
static bool oracle(const std::string& s, int base, int64_t& out) {
    if (base < 2 || base > 36) return false;
    size_t i = 0;
    bool neg = false;
    if (i < s.size() && (s[i] == '+' || s[i] == '-')) { neg = s[i] == '-'; ++i; }
    if (i == s.size()) return false;
    __int128 v = 0;
    bool big = false;
    for (; i < s.size(); ++i) {
        char c = s[i];
        int d = (c >= '0' && c <= '9') ? c - '0' : (c >= 'a' && c <= 'z') ? c - 'a' + 10
              : (c >= 'A' && c <= 'Z') ? c - 'A' + 10 : 99;
        if (d >= base) return false;
        if (!big) {
            v = v * base + d;
            if (v > ((__int128)1 << 64)) big = true;
        }
    }
    if (neg) v = -v;
    if (big || v < (__int128)INT64_MIN || v > (__int128)INT64_MAX) return false;
    out = (int64_t)v;
    return true;
}

static void expect(const std::string& s, int base, bool ok, int64_t want, const std::string& name) {
    const int64_t sentinel = 0x5A5A5A5A5A5A5A5ALL;
    int64_t got = sentinel;
    bool r = parse_int64(s, base, got);
    bool good = (r == ok) && (ok ? got == want : got == sentinel);
    check(good, name + " [" + s + "] base " + std::to_string(base));
}

int main() {
    expect("0", 10, true, 0, "zero");
    expect("-0", 10, true, 0, "negative zero");
    expect("+0", 10, true, 0, "plus zero");
    expect("42", 10, true, 42, "simple");
    expect("-42", 10, true, -42, "negative");
    expect("+42", 10, true, 42, "explicit plus");
    expect("9223372036854775807", 10, true, INT64_MAX, "max");
    expect("-9223372036854775808", 10, true, INT64_MIN, "min");
    expect("9223372036854775808", 10, false, 0, "max+1");
    expect("-9223372036854775809", 10, false, 0, "min-1");
    expect("18446744073709551616", 10, false, 0, "2^64");
    expect("99999999999999999999999999999", 10, false, 0, "way too big");
    expect("-99999999999999999999999999999", 10, false, 0, "way too small");
    expect("7fffffffffffffff", 16, true, INT64_MAX, "hex max");
    expect("-8000000000000000", 16, true, INT64_MIN, "hex min");
    expect("8000000000000000", 16, false, 0, "hex max+1");
    expect("7FFFFFFFFFFFFFFF", 16, true, INT64_MAX, "hex uppercase");
    expect("ffffffffffffffff", 16, false, 0, "hex 2^64-1");
    expect("-1y2p0ij32e8e8", 36, true, INT64_MIN, "base 36 min");
    expect("1y2p0ij32e8e7", 36, true, INT64_MAX, "base 36 max");
    expect("1y2p0ij32e8e8", 36, false, 0, "base 36 max+1");
    expect("-" + std::string(63, '1'), 2, true, -INT64_MAX, "binary 63 ones negative");
    expect("-1" + std::string(63, '0'), 2, true, INT64_MIN, "binary min");
    expect("1" + std::string(63, '0'), 2, false, 0, "binary 2^63");
    expect(std::string(500, '0') + "17", 10, true, 17, "many leading zeros");
    expect("-" + std::string(500, '0'), 10, true, 0, "negative many zeros");
    expect("0x10", 16, false, 0, "hex prefix");
    expect("0b1", 2, false, 0, "binary prefix");
    expect(" 1", 10, false, 0, "leading space");
    expect("1 ", 10, false, 0, "trailing space");
    expect("\t1", 10, false, 0, "leading tab");
    expect("", 10, false, 0, "empty");
    expect("-", 10, false, 0, "sign only");
    expect("+", 10, false, 0, "plus only");
    expect("+-1", 10, false, 0, "two signs");
    expect("--1", 10, false, 0, "double minus");
    expect("1_000", 10, false, 0, "separator");
    expect("12a", 10, false, 0, "digit too big for base");
    expect("2", 2, false, 0, "2 in binary");
    expect("z", 36, true, 35, "z base 36");
    expect("Z", 36, true, 35, "Z base 36");
    expect("10", 1, false, 0, "base 1");
    expect("10", 37, false, 0, "base 37");
    expect("10", 0, false, 0, "base 0");
    expect("1.0", 10, false, 0, "decimal point");
    expect(std::string("1\0", 2), 10, false, 0, "embedded NUL");
    expect("99999999999999999999x", 10, false, 0, "overflow then garbage");
    expect("\xEF\xBC\x91", 10, false, 0, "fullwidth digit one");

    std::mt19937_64 rng(31337);
    const char* alphabet = "0123456789abcdefghijklmnopqrstuvwxyzABCZ+- x";
    int bad = 0;
    for (int t = 0; t < 200000; ++t) {
        int base = 2 + rng() % 35;
        std::string s;
        int len = rng() % 30;
        if (rng() % 3 == 0) s += "-";
        for (int k = 0; k < len; ++k) {
            if (rng() % 10 == 0) s += alphabet[rng() % 43];
            else {
                int d = rng() % base;
                s += char(d < 10 ? '0' + d : 'a' + d - 10);
            }
        }
        int64_t a = 123, b = 123;
        bool ra = parse_int64(s, base, a);
        bool rb = oracle(s, base, b);
        if (ra != rb || a != b) ++bad;
    }
    check(bad == 0, "random strings vs oracle (" + std::to_string(bad) + " mismatches)");

    // Every int64 boundary in every base round-trips.
    bad = 0;
    for (int base = 2; base <= 36; ++base) {
        for (int64_t v : {INT64_MIN, INT64_MIN + 1, (int64_t)-1, (int64_t)0, (int64_t)1, INT64_MAX - 1, INT64_MAX}) {
            unsigned __int128 mag = v < 0 ? (unsigned __int128)(-(__int128)v) : (unsigned __int128)v;
            std::string digits;
            do { int d = (int)(mag % base); digits.insert(digits.begin(), char(d < 10 ? '0' + d : 'a' + d - 10)); mag /= base; } while (mag);
            std::string s = (v < 0 ? "-" : "") + digits;
            int64_t got = 7;
            if (!parse_int64(s, base, got) || got != v) ++bad;
        }
    }
    check(bad == 0, "boundaries in every base");
    return finish();
}
