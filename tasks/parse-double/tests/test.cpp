// Standard headers first, then poison the library parsers, then include the candidate.
#include <bits/stdc++.h>
#include "check.hpp"

#pragma GCC poison strtod strtof strtold atof atoi atol stod stof stold from_chars sscanf scanf fscanf istringstream stringstream istream cin

#include "solution.cpp"

static uint64_t bits_of(double x) {
    uint64_t b;
    std::memcpy(&b, &x, sizeof b);
    return b;
}

static uint64_t hex_to_u64(const std::string& h) {
    uint64_t v = 0;
    for (char c : h) v = v * 16 + static_cast<uint64_t>(c <= '9' ? c - '0' : c - 'a' + 10);
    return v;
}

int main() {
    std::FILE* f = std::fopen("tests/cases.txt", "rb");
    if (!f) f = std::fopen("cases.txt", "rb");
    if (!f) { std::printf("FAIL cannot open cases.txt\n"); return finish(); }
    std::string data;
    char buf[1 << 16];
    size_t got;
    while ((got = std::fread(buf, 1, sizeof buf, f)) > 0) data.append(buf, got);
    std::fclose(f);

    std::map<std::string, std::pair<int, int>> per_cat;  // category -> (passed, total)
    std::map<std::string, std::string> first_bad;
    size_t pos = 0;
    auto t0 = std::chrono::steady_clock::now();
    while (pos < data.size()) {
        size_t end = data.find('\n', pos);
        if (end == std::string::npos) end = data.size();
        std::string line = data.substr(pos, end - pos);
        if (!line.empty() && line.back() == '\r') line.pop_back();
        pos = end + 1;
        if (line.empty()) continue;
        const size_t a = line.find(' '), b = line.rfind(' ');
        const std::string cat = line.substr(0, a), input = line.substr(a + 1, b - a - 1);
        const uint64_t want = hex_to_u64(line.substr(b + 1));
        bool ok;
        try {
            ok = bits_of(parse_double(input)) == want;
        } catch (...) {
            ok = false;
        }
        auto& pc = per_cat[cat];
        pc.second++;
        if (ok) pc.first++;
        else if (!first_bad.count(cat)) first_bad[cat] = input.size() > 60 ? input.substr(0, 60) + "..." : input;
    }
    double secs = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
    for (auto& [cat, pc] : per_cat) {
        std::string name = cat + " " + std::to_string(pc.first) + "/" + std::to_string(pc.second);
        if (first_bad.count(cat)) name += " (first wrong: " + first_bad[cat] + ")";
        check(pc.first == pc.second, name);
    }

    const char* invalid[] = {"", "-", "+", ".", "-.", "e5", ".e5", "1e", "1e+", "1e-", "inf", "-inf", "nan",
                             "NaN", "infinity", "0x1p3", " 1", "1 ", "1.2.3", "--1", "+-1", "1_0", "1e5.5",
                             "1e1e1", "1,5", "\xd9\xa1", "1d5", "1f", "0x10", "1e 5", "\t1"};
    int ok_invalid = 0, n_invalid = 0;
    std::string bad_invalid;
    for (const char* s : invalid) {
        ++n_invalid;
        try {
            parse_double(s);
            if (bad_invalid.empty()) bad_invalid = std::string("[") + s + "]";
        } catch (const std::invalid_argument&) {
            ++ok_invalid;
        } catch (...) {
            if (bad_invalid.empty()) bad_invalid = std::string("[") + s + "] wrong exception type";
        }
    }
    check(ok_invalid == n_invalid, "invalid inputs throw std::invalid_argument " + bad_invalid);
    check(secs < 20.0, "speed (" + std::to_string(secs) + "s for all cases)");
    return finish();
}
