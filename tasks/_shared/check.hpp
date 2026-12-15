// Tiny test harness shared by the C++ tasks (copied into each task's tests/ folder).
#pragma once
#include <cstdio>
#include <string>

static int g_passed = 0, g_total = 0;

static void check(bool ok, const std::string& name) {
    ++g_total;
    if (ok) ++g_passed;
    std::printf("%s %s\n", ok ? "PASS" : "FAIL", name.c_str());
    std::fflush(stdout);
}

static int finish() {
    std::printf("RESULT %d %d\n", g_passed, g_total);
    return 0;
}
