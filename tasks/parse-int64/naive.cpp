#include <cerrno>
#include <cstdint>
#include <cstdlib>
#include <string>

bool parse_int64(const std::string& s, int base, int64_t& out) {
    if (s.empty()) return false;
    errno = 0;
    char* end = nullptr;
    long long v = std::strtoll(s.c_str(), &end, base);
    if (errno == ERANGE || *end != '\0') return false;
    out = v;
    return true;
}
