#include "solution.cpp"
#include "check.hpp"

#include <cstdint>
#include <random>
#include <string>
#include <vector>

int main() {
    // 1. Exhaustive small range against a sieve.
    const uint32_t LIMIT = 2000000;
    std::vector<bool> composite(LIMIT + 1, false);
    composite[0] = composite[1] = true;
    for (uint32_t i = 2; (uint64_t)i * i <= LIMIT; ++i)
        if (!composite[i]) for (uint32_t j = i * i; j <= LIMIT; j += i) composite[j] = true;
    uint32_t bad = 0, first_bad = 0;
    for (uint32_t n = 0; n <= LIMIT; ++n)
        if (is_prime_u64(n) != !composite[n]) { if (!bad) first_bad = n; ++bad; }
    check(bad == 0, "sieve agreement 0..2e6 (first mismatch " + std::to_string(first_bad) + ")");

    // 2. Known primes.
    const uint64_t primes[] = {
        2, 3, 5, 37, 41, 1000000007ull, 998244353ull, 4294967291ull, 4294967311ull,
        2305843009213693951ull,            // 2^61 - 1
        9223372036854775783ull,            // largest prime below 2^63
        18446744073709551557ull,           // largest prime below 2^64
        18446744073709551533ull, 18446744073709551521ull,
        1000000000000000003ull, 999999999999999989ull,
    };
    for (uint64_t p : primes) check(is_prime_u64(p), "prime " + std::to_string(p));

    // 3. Composites that fool weak tests: strong pseudoprimes, Carmichael numbers, prime squares.
    const uint64_t composites[] = {
        0, 1, 4, 9, 561, 1105, 1729, 2047, 3277, 4033, 4681, 8321,
        1373653ull, 25326001ull, 3215031751ull, 2152302898747ull, 3474749660383ull,
        341550071728321ull, 3825123056546413051ull,
        4294967297ull,                      // 641 * 6700417
        18446744073709551615ull,            // 2^64 - 1
        18446744073709551614ull,
        4611686014132420609ull,             // (2^31 - 1)^2
        18446744030759878681ull,            // 4294967291^2
        1000000016000000063ull,             // 1000000007 * 1000000009
    };
    for (uint64_t c : composites) check(!is_prime_u64(c), "composite " + std::to_string(c));

    // 4. Products of two random 32-bit primes are composite.
    std::mt19937_64 rng(2026);
    auto next_prime32 = [](uint64_t x) {
        auto slow = [](uint64_t v) {
            if (v < 2) return false;
            for (uint64_t d = 2; d * d <= v; ++d) if (v % d == 0) return false;
            return true;
        };
        while (!slow(x)) ++x;
        return x;
    };
    uint32_t wrong = 0;
    for (int i = 0; i < 200; ++i) {
        uint64_t p = next_prime32((rng() >> 33) | 0x80000000ull);
        uint64_t q = next_prime32((rng() >> 33) | 0x80000000ull);
        if (is_prime_u64(p * q) || !is_prime_u64(p)) ++wrong;
    }
    check(wrong == 0, "random 32-bit semiprimes and their factors");

    // 5. Speed: 300k arbitrary 64-bit values (the count is checked for determinism).
    uint64_t count = 0, count2 = 0;
    std::mt19937_64 r1(7), r2(7);
    for (int i = 0; i < 300000; ++i) count += is_prime_u64(r1() | 1);
    for (int i = 0; i < 300000; ++i) count2 += is_prime_u64(r2() | 1);
    check(count == count2 && count > 9000 && count < 16000,
          "300k random odd values, deterministic, plausible prime density (" + std::to_string(count) + ")");
    return finish();
}
