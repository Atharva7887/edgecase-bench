// Plausible but wrong (naive): treats '\\' inside brackets as an escape, as Perl does.
// Otherwise the same as the reference: parse to an AST, compile a Thompson NFA, and run one
// left-to-right pass where every thread carries the start position of its match. A state only
// keeps the thread with the smallest start (same state, same future), threads are kept in
// increasing start order, and once a match is seen no thread with a later start survives.
// O(|text| * |NFA|) time.
#include <array>
#include <bitset>
#include <memory>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace ere_ref {

struct Node {
    enum Kind { Set, Bol, Eol, Cat, Alt, Rep } kind;
    std::bitset<256> set;
    std::vector<std::unique_ptr<Node>> kids;
    int lo = 0, hi = -1;  // Rep: hi == -1 means unbounded
};
using NodeP = std::unique_ptr<Node>;

struct Parser {
    const std::string& p;
    size_t i = 0;
    explicit Parser(const std::string& s) : p(s) {}

    [[noreturn]] void bad(const char* why) { throw std::invalid_argument(why); }
    bool at(char c) const { return i < p.size() && p[i] == c; }
    unsigned char cur() const { return static_cast<unsigned char>(p[i]); }

    NodeP alt() {
        auto first = cat();
        if (!at('|')) return first;
        auto n = std::make_unique<Node>();
        n->kind = Node::Alt;
        n->kids.push_back(std::move(first));
        while (at('|')) {
            ++i;
            n->kids.push_back(cat());
        }
        return n;
    }

    NodeP cat() {
        auto n = std::make_unique<Node>();
        n->kind = Node::Cat;
        while (i < p.size() && p[i] != '|' && p[i] != ')') {
            auto a = atom();
            while (i < p.size() && (p[i] == '*' || p[i] == '+' || p[i] == '?' || p[i] == '{')) {
                if (a->kind == Node::Bol || a->kind == Node::Eol) bad("quantifier after anchor");
                auto r = std::make_unique<Node>();
                r->kind = Node::Rep;
                char q = p[i];
                if (q == '*') { r->lo = 0; r->hi = -1; ++i; }
                else if (q == '+') { r->lo = 1; r->hi = -1; ++i; }
                else if (q == '?') { r->lo = 0; r->hi = 1; ++i; }
                else bound(*r);
                r->kids.push_back(std::move(a));
                a = std::move(r);
            }
            n->kids.push_back(std::move(a));
        }
        return n;
    }

    int number() {
        size_t s = i;
        while (i < p.size() && p[i] >= '0' && p[i] <= '9') ++i;
        if (i == s || i - s > 3) bad("bad bound");
        return std::stoi(p.substr(s, i - s));
    }

    void bound(Node& r) {
        ++i;  // '{'
        int lo = number(), hi = lo;
        if (at(',')) {
            ++i;
            hi = at('}') ? -1 : number();
        }
        if (!at('}')) bad("bad bound");
        ++i;
        if (lo > 255 || hi > 255 || (hi != -1 && hi < lo)) bad("bad bound");
        r.lo = lo;
        r.hi = hi;
    }

    NodeP leaf(Node::Kind k) {
        auto n = std::make_unique<Node>();
        n->kind = k;
        return n;
    }

    NodeP atom() {
        char c = p[i];
        if (c == '*' || c == '+' || c == '?' || c == '{') bad("nothing to repeat");
        if (c == '(') {
            ++i;
            auto inner = alt();
            if (!at(')')) bad("unbalanced (");
            ++i;
            return inner;
        }
        if (c == '^') { ++i; return leaf(Node::Bol); }
        if (c == '$') { ++i; return leaf(Node::Eol); }
        auto n = leaf(Node::Set);
        if (c == '.') {
            n->set.set();
            ++i;
        } else if (c == '\\') {
            if (i + 1 >= p.size()) bad("trailing backslash");
            n->set.set(static_cast<unsigned char>(p[i + 1]));
            i += 2;
        } else if (c == '[') {
            bracket(n->set);
        } else {
            n->set.set(cur());
            ++i;
        }
        return n;
    }

    static bool in_class(const std::string& name, int b) {
        if (b >= 128) return false;
        bool up = b >= 'A' && b <= 'Z', lo = b >= 'a' && b <= 'z', dg = b >= '0' && b <= '9';
        if (name == "alpha") return up || lo;
        if (name == "digit") return dg;
        if (name == "alnum") return up || lo || dg;
        if (name == "upper") return up;
        if (name == "lower") return lo;
        if (name == "space") return b == ' ' || (b >= '\t' && b <= '\r');
        if (name == "xdigit") return dg || (b >= 'a' && b <= 'f') || (b >= 'A' && b <= 'F');
        if (name == "punct") return b >= 33 && b <= 126 && !(up || lo || dg);
        throw std::invalid_argument("unknown class");
    }

    bool starts_class(size_t k) const { return k + 1 < p.size() && p[k] == '[' && p[k + 1] == ':'; }

    void bracket(std::bitset<256>& out) {
        ++i;  // '['
        bool neg = false;
        if (at('^')) { neg = true; ++i; }
        std::bitset<256> m;
        bool first = true;
        for (;;) {
            if (i >= p.size()) bad("unterminated [");
            if (p[i] == ']' && !first) { ++i; break; }
            first = false;
            if (starts_class(i)) {
                size_t end = p.find(":]", i + 2);
                if (end == std::string::npos) bad("unterminated class");
                std::string name = p.substr(i + 2, end - i - 2);
                for (int b = 0; b < 256; ++b)
                    if (in_class(name, b)) m.set(b);
                in_class(name, 0);  // throws for unknown names even if nothing matched
                i = end + 2;
                if (i + 1 < p.size() && p[i] == '-' && p[i + 1] != ']') bad("class as range endpoint");
                continue;
            }
            if (p[i] == '\\' && i + 1 < p.size()) ++i;
            int lo = cur();
            ++i;
            if (i + 1 < p.size() && p[i] == '-' && p[i + 1] != ']') {
                if (starts_class(i + 1)) bad("class as range endpoint");
                int hi = static_cast<unsigned char>(p[i + 1]);
                i += 2;
                if (hi < lo) bad("reversed range");
                for (int b = lo; b <= hi; ++b) m.set(b);
                if (i + 1 < p.size() && p[i] == '-' && p[i + 1] != ']') bad("range followed by '-'");
            } else {
                m.set(lo);
            }
        }
        out = neg ? ~m : m;
    }
};

// NFA
struct State {
    enum Op { Char, Split, Jmp, Bol, Eol, Match } op;
    int set = -1;      // index into sets for Char
    int x = -1, y = -1;
};

struct Nfa {
    std::vector<State> st;
    std::vector<std::bitset<256>> sets;
    int add(State s) { st.push_back(s); return static_cast<int>(st.size()) - 1; }
};

// Compile node so that it starts at the returned state and all exits jump to `next`.
static int compile(Nfa& m, const Node& n, int next) {
    switch (n.kind) {
        case Node::Set: {
            m.sets.push_back(n.set);
            return m.add({State::Char, static_cast<int>(m.sets.size()) - 1, next, -1});
        }
        case Node::Bol: return m.add({State::Bol, -1, next, -1});
        case Node::Eol: return m.add({State::Eol, -1, next, -1});
        case Node::Cat: {
            int s = next;
            for (size_t k = n.kids.size(); k-- > 0;) s = compile(m, *n.kids[k], s);
            return s;
        }
        case Node::Alt: {
            int s = compile(m, *n.kids.back(), next);
            for (size_t k = n.kids.size() - 1; k-- > 0;) {
                int a = compile(m, *n.kids[k], next);
                s = m.add({State::Split, -1, a, s});
            }
            return s;
        }
        case Node::Rep: {
            const Node& sub = *n.kids[0];
            int s = next;
            if (n.hi == -1) {
                // star tail: loop = split(sub -> loop, next)
                int loop = m.add({State::Split, -1, -1, next});
                int body = compile(m, sub, loop);
                m.st[loop].x = body;
                s = loop;
            } else {
                // x{lo,hi} = x^lo (x(x(...)?)?)? with hi-lo optional copies, built inside out
                for (int k = n.lo; k < n.hi; ++k) {
                    int body = compile(m, sub, s);
                    s = m.add({State::Split, -1, body, next});
                }
            }
            for (int k = 0; k < n.lo; ++k) s = compile(m, sub, s);
            return s;
        }
    }
    return next;
}

}  // namespace ere_ref

std::pair<long, long> ere_search(const std::string& pattern, const std::string& text) {
    using namespace ere_ref;
    Parser ps(pattern);
    NodeP root = ps.alt();
    if (ps.i != pattern.size()) throw std::invalid_argument("unbalanced )");
    Nfa m;
    int match = m.add({State::Match, -1, -1, -1});
    int start = compile(m, *root, match);
    const int S = static_cast<int>(m.st.size());
    const long n = static_cast<long>(text.size());

    std::vector<int> mark(S, -1);  // generation stamp: state already in the list for this step
    std::vector<std::pair<int, long>> clist, nlist;  // (state, match start), increasing start
    std::vector<int> stack;
    long best_s = -1, best_e = -1;
    int gen = 0;

    // Add the epsilon closure of `s` at text position `pos` with match start `from`.
    auto add = [&](std::vector<std::pair<int, long>>& list, int s0, long from, long pos) {
        stack.clear();
        stack.push_back(s0);
        while (!stack.empty()) {
            int s = stack.back();
            stack.pop_back();
            if (s < 0 || mark[s] == gen) continue;
            mark[s] = gen;
            const State& q = m.st[s];
            switch (q.op) {
                case State::Char: list.push_back({s, from}); break;
                case State::Match:
                    if (best_s == -1 || from < best_s || (from == best_s && pos > best_e)) {
                        best_s = from;
                        best_e = pos;
                    }
                    break;
                case State::Jmp: stack.push_back(q.x); break;
                case State::Split: stack.push_back(q.y); stack.push_back(q.x); break;
                case State::Bol: if (pos == 0) stack.push_back(q.x); break;
                case State::Eol: if (pos == n) stack.push_back(q.x); break;
            }
        }
    };

    for (long pos = 0; pos <= n; ++pos) {
        ++gen;
        nlist.clear();
        // carry over threads (already filtered to Char states), then a new thread starting here
        for (auto& t : clist) {
            if (best_s != -1 && t.second > best_s) break;
            const State& q = m.st[t.first];
            if (pos > 0 && m.sets[q.set].test(static_cast<unsigned char>(text[pos - 1])))
                add(nlist, q.x, t.second, pos);
        }
        if (best_s == -1) add(nlist, start, pos, pos);
        std::swap(clist, nlist);
        if (clist.empty() && best_s != -1) break;
        // threads that start after the best match can never win
        if (best_s != -1) {
            size_t k = 0;
            while (k < clist.size() && clist[k].second <= best_s) ++k;
            clist.resize(k);
        }
    }
    return {best_s, best_e};
}
