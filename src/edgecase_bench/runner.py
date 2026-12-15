"""Run one candidate solution against one task's hidden tests and print one JSON line.

This file is copied into the sandbox image and must only use the standard library
(plus pytest, which the image provides). It is also used directly by the ``local``
backend for trusted code.

Usage: python runner.py '<json config>'
config: {"work": dir, "language": "python"|"cpp", "time_limit": seconds, "cxxflags": [..]}
``work`` holds ``solution.py`` or ``solution.cpp`` and a ``tests/`` folder. It may be read-only;
everything is copied to a scratch directory first.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

LOG_LIMIT = 4000
DEFAULT_CXXFLAGS = ["-std=c++17", "-O2", "-fsanitize=undefined", "-fno-sanitize-recover=undefined"]


def _text(data) -> str:
    if data is None:
        return ""
    if isinstance(data, bytes):
        return data.decode("utf-8", "replace")
    return data


def _tail(data, limit: int = LOG_LIMIT) -> str:
    s = _text(data)
    return s if len(s) <= limit else "...\n" + s[-limit:]


def _result(outcome: str, passed: int = 0, total: int = 0, log: str = "", seconds: float = 0.0) -> dict:
    return {"outcome": outcome, "passed": passed, "total": total, "log": log, "seconds": round(seconds, 3)}


def run_python(work: str, time_limit: float) -> dict:
    junit = os.path.join(work, ".junit.xml")
    cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short",
           f"--junitxml={junit}", "tests"]
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0", "PYTHONPATH": work}
    start = time.monotonic()
    try:
        proc = subprocess.run(cmd, cwd=work, capture_output=True, timeout=time_limit, env=env)
    except subprocess.TimeoutExpired as exc:
        return _result("timeout", log=_tail(exc.stdout), seconds=time.monotonic() - start)
    seconds = time.monotonic() - start
    log = _tail(_text(proc.stdout) + _text(proc.stderr))
    if not os.path.exists(junit):
        return _result("runtime_error", log=log, seconds=seconds)
    root = ET.parse(junit).getroot()
    suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
    total = sum(int(s.get("tests", 0)) for s in suites)
    bad = sum(int(s.get("failures", 0)) + int(s.get("errors", 0)) for s in suites)
    skipped = sum(int(s.get("skipped", 0)) for s in suites)
    passed = max(total - bad - skipped, 0)
    if proc.returncode == 0 and total > 0 and passed == total:
        return _result("pass", passed, total, log, seconds)
    if proc.returncode == 1:
        return _result("fail", passed, total, log, seconds)
    # 2 = interrupted (e.g. the solution failed to import), 3/4/5 = internal/usage/no tests.
    return _result("runtime_error", passed, total, log, seconds)


_LINE = re.compile(r"^(PASS|FAIL) ", re.M)
_RESULT = re.compile(r"^RESULT (\d+) (\d+)\s*$", re.M)


def run_cpp(work: str, time_limit: float, cxxflags: list[str]) -> dict:
    exe = os.path.join(work, "test_bin")
    compile_cmd = ["g++", *cxxflags, "-I", work, "-o", exe, os.path.join(work, "tests", "test.cpp")]
    start = time.monotonic()
    try:
        comp = subprocess.run(compile_cmd, cwd=work, capture_output=True, timeout=120)
    except subprocess.TimeoutExpired:
        return _result("compile_error", log="compiler timed out", seconds=time.monotonic() - start)
    if comp.returncode != 0:
        return _result("compile_error", log=_tail(comp.stderr), seconds=time.monotonic() - start)
    start = time.monotonic()
    try:
        proc = subprocess.run([exe], cwd=work, capture_output=True, timeout=time_limit)
    except subprocess.TimeoutExpired as exc:
        out = _text(exc.stdout)
        passed = len(re.findall(r"^PASS ", out, re.M))
        return _result("timeout", passed, len(_LINE.findall(out)), _tail(out), time.monotonic() - start)
    seconds = time.monotonic() - start
    out = _text(proc.stdout)
    log = _tail(out + _text(proc.stderr))
    passed = len(re.findall(r"^PASS ", out, re.M))
    final = _RESULT.search(out)
    if proc.returncode != 0 or not final:
        return _result("runtime_error", passed, len(_LINE.findall(out)), log, seconds)
    p, t = int(final.group(1)), int(final.group(2))
    return _result("pass" if p == t and t > 0 else "fail", p, t, log, seconds)


def main(argv: list[str]) -> int:
    cfg = json.loads(argv[1])
    scratch = tempfile.mkdtemp(prefix="ecb-")
    try:
        work = os.path.join(scratch, "work")
        shutil.copytree(cfg["work"], work)
        lang = cfg["language"]
        limit = float(cfg["time_limit"])
        if lang == "python":
            res = run_python(work, limit)
        elif lang == "cpp":
            res = run_cpp(work, limit, cfg.get("cxxflags") or DEFAULT_CXXFLAGS)
        else:
            res = _result("runtime_error", log=f"unknown language {lang!r}")
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    print(json.dumps(res))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
