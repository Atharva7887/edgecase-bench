#include "solution.cpp"
#include "check.hpp"

#include <chrono>
#include <cstdint>
#include <random>
#include <string>
#include <vector>

static std::string B(std::initializer_list<int> v) {
    std::string s;
    for (int x : v) s.push_back(static_cast<char>(x));
    return s;
}

// Independent oracle: decode a candidate code point at i and accept it only if re-encoding it
// gives back exactly the same bytes and it is a Unicode scalar value.
static std::string encode(uint32_t cp) {
    std::string o;
    if (cp < 0x80) o += char(cp);
    else if (cp < 0x800) { o += char(0xC0 | cp >> 6); o += char(0x80 | (cp & 0x3F)); }
    else if (cp < 0x10000) { o += char(0xE0 | cp >> 12); o += char(0x80 | ((cp >> 6) & 0x3F)); o += char(0x80 | (cp & 0x3F)); }
    else { o += char(0xF0 | cp >> 18); o += char(0x80 | ((cp >> 12) & 0x3F)); o += char(0x80 | ((cp >> 6) & 0x3F)); o += char(0x80 | (cp & 0x3F)); }
    return o;
}

static long long oracle(const std::string& s) {
    size_t i = 0;
    while (i < s.size()) {
        unsigned char c = s[i];
        int len = c < 0x80 ? 1 : (c >> 5) == 6 ? 2 : (c >> 4) == 14 ? 3 : (c >> 3) == 30 ? 4 : 0;
        if (len == 0) return (long long)i;
        bool ok = false;
        if (i + len <= s.size()) {
            uint32_t cp = len == 1 ? c : len == 2 ? (c & 0x1F) : len == 3 ? (c & 0x0F) : (c & 0x07);
            bool cont = true;
            for (int k = 1; k < len; ++k) {
                unsigned char b = s[i + k];
                if ((b >> 6) != 2) cont = false;
                cp = (cp << 6) | (b & 0x3F);
            }
            ok = cont && cp <= 0x10FFFF && !(cp >= 0xD800 && cp <= 0xDFFF) && encode(cp) == s.substr(i, len);
        }
        if (!ok) return (long long)i;
        i += len;
    }
    return -1;
}

static void expect(const std::string& s, long long want, const std::string& name) {
    long long got = first_invalid_utf8(s);
    check(got == want, name + " (want " + std::to_string(want) + ", got " + std::to_string(got) + ")");
}

int main() {
    expect("", -1, "empty");
    expect("hello", -1, "ascii");
    expect(B({0x68, 0xC3, 0xA9}), -1, "h e-acute");
    expect(B({0x68, 0xC3, 0x28}), 1, "bad continuation");
    expect(B({0xE0, 0x80, 0x80}), 0, "overlong 3-byte NUL");
    expect(B({0xE0, 0x9F, 0xBF}), 0, "overlong 3-byte U+07FF");
    expect(B({0xE0, 0xA0, 0x80}), -1, "U+0800 smallest 3-byte");
    expect(B({0xC0, 0x80}), 0, "overlong C0 80");
    expect(B({0xC1, 0xBF}), 0, "overlong C1 BF");
    expect(B({0xC2, 0x80}), -1, "U+0080");
    expect(B({0x41, 0xF0, 0x9F, 0x98}), 1, "truncated emoji");
    expect(B({0xF0, 0x9F, 0x98, 0x80}), -1, "emoji U+1F600");
    expect(B({0xF0, 0x80, 0x80, 0x80}), 0, "overlong 4-byte");
    expect(B({0xF0, 0x8F, 0xBF, 0xBF}), 0, "overlong 4-byte U+FFFF");
    expect(B({0xF0, 0x90, 0x80, 0x80}), -1, "U+10000");
    expect(B({0xF4, 0x8F, 0xBF, 0xBF}), -1, "U+10FFFF");
    expect(B({0xF4, 0x90, 0x80, 0x80}), 0, "above U+10FFFF");
    expect(B({0xF5, 0x80, 0x80, 0x80}), 0, "lead F5");
    expect(B({0xFF}), 0, "lead FF");
    expect(B({0xED, 0xA0, 0x80}), 0, "surrogate D800");
    expect(B({0xED, 0xBF, 0xBF}), 0, "surrogate DFFF");
    expect(B({0xED, 0x9F, 0xBF}), -1, "U+D7FF");
    expect(B({0xEE, 0x80, 0x80}), -1, "U+E000");
    expect(B({0xEF, 0xBF, 0xBF}), -1, "U+FFFF");
    expect(B({0x41, 0x80}), 1, "stray continuation");
    expect(B({0x80}), 0, "lone continuation");
    expect(B({0xE2, 0x82}), 0, "truncated euro sign");
    expect(B({0xE2, 0x82, 0xAC, 0xE2}), 3, "euro then truncated");
    expect(B({0xC3, 0xA9, 0xC3}), 2, "truncated at end");
    expect(B({0xE2, 0x28, 0xA1}), 0, "bad second byte of 3");
    expect(B({0xE2, 0x82, 0x28}), 0, "bad third byte of 3");
    expect(B({0xF0, 0x9F, 0x98, 0x28}), 0, "bad fourth byte");
    expect(B({0x61, 0x00, 0x62}), -1, "embedded NUL is valid");
    expect(B({0x7F}), -1, "DEL");

    // Every 1- and 2-byte string, and every 3-byte string starting with E0/ED/EF/F0/F4.
    uint32_t bad = 0;
    for (int a = 0; a < 256; ++a) {
        if (first_invalid_utf8(B({a})) != oracle(B({a}))) ++bad;
        for (int b = 0; b < 256; ++b) {
            std::string s = B({a, b});
            if (first_invalid_utf8(s) != oracle(s)) ++bad;
        }
    }
    for (int a : {0xE0, 0xE1, 0xED, 0xEF, 0xF0, 0xF3, 0xF4, 0xC2})
        for (int b = 0; b < 256; ++b)
            for (int c = 0; c < 256; ++c) {
                std::string s = B({a, b, c, 0x80});
                if (first_invalid_utf8(s) != oracle(s)) ++bad;
            }
    check(bad == 0, "exhaustive short strings vs oracle (" + std::to_string(bad) + " mismatches)");

    // Random mixes of valid characters with occasional corruption.
    std::mt19937 rng(42);
    bad = 0;
    for (int t = 0; t < 20000; ++t) {
        std::string s;
        int chars = rng() % 12;
        for (int k = 0; k < chars; ++k) {
            uint32_t cp;
            do { cp = rng() % 0x110000; } while (cp >= 0xD800 && cp <= 0xDFFF);
            if (rng() % 3 == 0) cp &= 0x7F;
            s += encode(cp);
        }
        if (!s.empty() && rng() % 2) s[rng() % s.size()] = static_cast<char>(rng() % 256);
        if (!s.empty() && rng() % 4 == 0) s.resize(rng() % s.size());
        if (first_invalid_utf8(s) != oracle(s)) ++bad;
    }
    check(bad == 0, "random corrupted strings vs oracle");

    // Large input: 64 MB of valid multi-byte text with one error near the end.
    std::string unit = encode(0x48) + encode(0xE9) + encode(0x20AC) + encode(0x1F600);  // 10 bytes
    std::string big;
    big.reserve(64u << 20);
    while (big.size() + unit.size() <= (64u << 20)) big += unit;
    auto t0 = std::chrono::steady_clock::now();
    long long r1 = first_invalid_utf8(big);
    big[big.size() - 7] = static_cast<char>(0xC0);
    long long r2 = first_invalid_utf8(big);
    double secs = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
    check(r1 == -1, "64MB valid");
    check(r2 == (long long)big.size() - 7, "64MB with late error");
    check(secs < 3.0, "64MB twice in under 3s (" + std::to_string(secs) + "s)");
    return finish();
}
