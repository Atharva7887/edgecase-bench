# Primality test for 64-bit integers

Implement:

```cpp
bool is_prime_u64(uint64_t n);
```

Return `true` if and only if `n` is prime. It must be correct for **every** value from `0` to
`2^64 - 1`. No randomness: the same input must always give the same answer. 300,000 calls on
arbitrary 64-bit inputs must finish in well under a second of CPU time on one core (the test is
compiled with `-O2 -fsanitize=undefined`, which also reports signed overflow and other undefined
behaviour as a failure).
