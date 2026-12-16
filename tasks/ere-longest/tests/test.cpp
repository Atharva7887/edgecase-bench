// Standard headers first, then poison the library regex engines, then include the candidate.
#include <bits/stdc++.h>
#include "check.hpp"

#pragma GCC poison regex basic_regex regex_search regex_match regex_replace wregex sregex_iterator regcomp regexec regfree

#include "solution.cpp"

static std::string unhex(const std::string& h) {
    std::string s;
    if (h == "-") return s;
    for (size_t i = 0; i + 1 < h.size(); i += 2) s.push_back(static_cast<char>(std::stoi(h.substr(i, 2), nullptr, 16)));
    return s;
}

static std::string show(const std::string& s) {
    std::string o;
    for (unsigned char c : s) {
        if (c >= 33 && c <= 126) o.push_back(static_cast<char>(c));
        else { char b[8]; std::snprintf(b, sizeof b, "\\x%02x", c); o += b; }
        if (o.size() > 50) { o += "..."; break; }
    }
    return o;
}

static void perf(const char* name, const std::string& pat, const std::string& text, long ws, long we) {
    auto t0 = std::chrono::steady_clock::now();
    std::pair<long, long> got{-2, -2};
    try { got = ere_search(pat, text); } catch (...) {}
    double secs = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
    char buf[200];
    std::snprintf(buf, sizeof buf, "perf %s: got {%ld,%ld} want {%ld,%ld} in %.2fs", name, got.first, got.second, ws, we, secs);
    check(got.first == ws && got.second == we && secs < 2.0, buf);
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

    std::map<std::string, std::pair<int, int>> per_cat;
    std::map<std::string, std::string> first_bad;
    size_t pos = 0;
    while (pos < data.size()) {
        size_t end = data.find('\n', pos);
        if (end == std::string::npos) end = data.size();
        std::string line = data.substr(pos, end - pos);
        if (!line.empty() && line.back() == '\r') line.pop_back();
        pos = end + 1;
        if (line.empty()) continue;
        std::vector<std::string> f4;
        size_t a = 0;
        while (a <= line.size()) {
            size_t b = line.find(' ', a);
            if (b == std::string::npos) b = line.size();
            f4.push_back(line.substr(a, b - a));
            a = b + 1;
        }
        const std::string& cat = f4[0];
        std::string pat = unhex(f4[1]), text = unhex(f4[2]);
        bool want_err = f4[3] == "ERR";
        long ws = want_err ? 0 : std::stol(f4[3]), we = want_err ? 0 : std::stol(f4[4]);
        bool ok;
        std::string gotdesc;
        try {
            auto r = ere_search(pat, text);
            ok = !want_err && r.first == ws && r.second == we;
            gotdesc = "{" + std::to_string(r.first) + "," + std::to_string(r.second) + "}";
        } catch (const std::invalid_argument&) {
            ok = want_err;
            gotdesc = "invalid_argument";
        } catch (...) {
            ok = false;
            gotdesc = "other exception";
        }
        auto& pc = per_cat[cat];
        pc.second++;
        if (ok) pc.first++;
        else if (!first_bad.count(cat))
            first_bad[cat] = "pattern [" + show(pat) + "] text [" + show(text) + "] want " +
                             (want_err ? std::string("invalid_argument") : "{" + f4[3] + "," + f4[4] + "}") +
                             " got " + gotdesc;
    }
    for (auto& [cat, pc] : per_cat) {
        std::string name = cat + " " + std::to_string(pc.first) + "/" + std::to_string(pc.second);
        if (first_bad.count(cat)) name += " (first wrong: " + first_bad[cat] + ")";
        check(pc.first == pc.second, name);
    }

    const long N = 200000;
    std::string as(N, 'a');
    perf("(a|aa)*b on a^N", "(a|aa)*b", as, -1, -1);
    perf("(a*)*$ on a^N b", "(a*)*$", as + "b", N + 1, N + 1);
    perf("x* on y^N", "x*", std::string(N, 'y'), 0, 0);
    std::string t4;
    for (int i = 0; i < 66666; ++i) t4 += "ab1";
    t4 += "xyz123";
    perf("[[:alpha:]]+[[:digit:]]{3}$", "[[:alpha:]]+[[:digit:]]{3}$", t4, (long)t4.size() - 6, (long)t4.size());
    std::string t5;
    for (int i = 0; i < N / 2; ++i) t5 += "ab";
    t5 += "c";
    perf("(a|b)*c on (ab)^N c", "(a|b)*c", t5, 0, N + 1);
    perf("a{0,200}b on a^N b", "a{0,200}b", as + "b", N - 200, N + 1);
    perf("(.*)(.*)(.*)(.*)(.*)z on a^N", "(.*)(.*)(.*)(.*)(.*)z", as, -1, -1);
    perf("(a|ab|abc|abcd)*e on (abcd)^k", "(a|ab|abc|abcd)*e", std::string(N, 'a') + "bcde", 0, N + 4);
    return finish();
}
