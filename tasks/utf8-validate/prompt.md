# Validate UTF-8

Implement:

```cpp
long long first_invalid_utf8(const std::string& bytes);
```

Treat `bytes` as raw bytes. Return `-1` if it is well-formed UTF-8 as defined by the Unicode
Standard (Table 3-7, "Well-Formed UTF-8 Byte Sequences"; equivalently RFC 3629): no overlong
encodings, no surrogate code points U+D800 to U+DFFF, nothing above U+10FFFF.

Otherwise return the index of the **first byte of the first ill-formed sequence**, decoding left to
right:

- At a position where a character should start, if the byte cannot start any well-formed sequence
  (a continuation byte `80`-`BF`, or `C0`, `C1`, `F5`-`FF`), return that position.
- If the byte is a valid lead byte but the bytes that follow do not complete a well-formed sequence
  (a following byte is outside its allowed range, or the input ends too early), return the position
  of that **lead byte**.

Examples (bytes written in hex):

```
"h" "é" = 68 C3 A9           -> -1
68 C3 28                     -> 1      (C3 must be followed by 80..BF)
E0 80 80                     -> 0      (overlong)
41 F0 9F 98                  -> 1      (truncated 4-byte sequence)
ED A0 80                     -> 0      (surrogate)
41 80                        -> 1      (stray continuation byte)
```

Inputs can be up to 64 MB and must be processed in well under a second.
