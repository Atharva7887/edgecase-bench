"""Run a candidate solution against a task's hidden tests.

Two backends:

* ``docker`` (default): the candidate runs in a throwaway container with no network,
  a read-only root filesystem, all capabilities dropped, an unprivileged user and
  CPU / memory / pid limits. Use this for anything a model wrote.
* ``local``: runs on the host with the current Python and g++. Only for trusted code,
  such as the repository's own reference and naive solutions (CI uses it).
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path

from .tasks import REPO_ROOT, Task

IMAGE = "edgecase-bench-sandbox:1"
RUNNER = Path(__file__).with_name("runner.py")
OUTCOMES = ("pass", "fail", "compile_error", "runtime_error", "timeout", "no_code")


@dataclass
class RunResult:
    outcome: str
    passed: int
    total: int
    seconds: float
    log: str

    def to_dict(self) -> dict:
        return asdict(self)


class SandboxError(RuntimeError):
    pass


def docker_available() -> bool:
    if not shutil.which("docker"):
        return False
    proc = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}}"], capture_output=True)
    return proc.returncode == 0


def ensure_image(rebuild: bool = False) -> None:
    """Build the sandbox image if it is missing (or if ``rebuild``)."""
    if not rebuild:
        found = subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True)
        if found.returncode == 0:
            return
    proc = subprocess.run(
        ["docker", "build", "-t", IMAGE, "-f", str(REPO_ROOT / "sandbox" / "Dockerfile"), str(REPO_ROOT)],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        raise SandboxError(f"docker build failed:\n{proc.stderr[-3000:]}")


def _docker_cmd(work: Path, cfg: dict, name: str) -> list[str]:
    cfg = {**cfg, "work": "/work"}
    return [
        "docker", "run", "--rm", "--name", name,
        "--network", "none",
        "--memory", "1g", "--memory-swap", "1g",
        "--cpus", "1", "--pids-limit", "256",
        "--read-only", "--tmpfs", "/tmp:rw,exec,size=512m",
        "--user", "65534:65534",
        "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
        "--mount", f"type=bind,src={work},dst=/work,readonly",
        IMAGE, "python", "/opt/runner.py", json.dumps(cfg),
    ]


def run_candidate(task: Task, code: str, backend: str = "docker") -> RunResult:
    if backend not in ("docker", "local"):
        raise ValueError(f"unknown backend {backend!r}")
    cfg = {"language": task.language, "time_limit": task.time_limit, "cxxflags": task.cxxflags or None}
    with tempfile.TemporaryDirectory(prefix="ecb-") as tmp:
        work = Path(tmp)
        shutil.copytree(task.tests_dir, work / "tests", ignore=shutil.ignore_patterns("__pycache__"))
        (work / task.solution_name).write_text(code, encoding="utf-8", newline="\n")
        # The container runs as nobody and mounts this read-only; TemporaryDirectory is 0700 on POSIX.
        for p in [work, *work.rglob("*")]:
            p.chmod(0o755 if p.is_dir() else 0o644)
        name = f"ecb-{uuid.uuid4().hex[:12]}"
        if backend == "docker":
            cmd = _docker_cmd(work, cfg, name)
        else:
            cmd = [sys.executable, str(RUNNER), json.dumps({**cfg, "work": str(work)})]
        # The runner enforces the task's time limit itself; this outer limit only catches a stuck runner.
        outer = task.time_limit + 180
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                                  timeout=outer)
        except subprocess.TimeoutExpired:
            if backend == "docker":
                subprocess.run(["docker", "kill", name], capture_output=True)
            return RunResult("timeout", 0, 0, outer, "sandbox did not finish")
    lines = [ln for ln in proc.stdout.splitlines() if ln.startswith("{")]
    if not lines:
        if backend == "docker" and proc.returncode == 137:
            return RunResult("runtime_error", 0, 0, 0.0, "killed (out of memory?)")
        raise SandboxError(f"runner produced no result (exit {proc.returncode}):\n{proc.stderr[-3000:]}")
    data = json.loads(lines[-1])
    return RunResult(data["outcome"], data["passed"], data["total"], data["seconds"], data["log"])
