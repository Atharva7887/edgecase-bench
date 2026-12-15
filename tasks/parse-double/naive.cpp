#include <cmath>
#include <stdexcept>
#include <string>

double parse_double(const std::string& s) {
    size_t i = 0, n = s.size();
    bool neg = false;
    if (i < n && (s[i] == '+' || s[i] == '-')) { neg = s[i] == '-'; ++i; }
    long double mant = 0;
    int frac = 0;
    bool dot = false, any = false;
    for (; i < n; ++i) {
        char c = s[i];
        if (c >= '0' && c <= '9') { mant = mant * 10 + (c - '0'); any = true; if (dot) ++frac; }
        else if (c == '.' && !dot) dot = true;
        else break;
    }
    if (!any) throw std::invalid_argument("no digits");
    long long e = 0;
    if (i < n && (s[i] == 'e' || s[i] == 'E')) {
        ++i;
        bool en = false;
        if (i < n && (s[i] == '+' || s[i] == '-')) { en = s[i] == '-'; ++i; }
        if (i == n) throw std::invalid_argument("bad exponent");
        for (; i < n && s[i] >= '0' && s[i] <= '9'; ++i) if (e < 100000) e = e * 10 + (s[i] - '0');
        if (en) e = -e;
    }
    if (i != n) throw std::invalid_argument("trailing");
    double v = static_cast<double>(mant * std::pow(10.0L, static_cast<long double>(e - frac)));
    return neg ? -v : v;
}
