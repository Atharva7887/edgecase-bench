"""Command line: ``ecb list | validate | run | report``."""

from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

from . import sandbox
from .extract import extract_code
from .models import ModelError, make_model
from .tasks import REPO_ROOT, TaskError, load_tasks


def _backend(args) -> str:
    if args.backend == "docker":
        if not sandbox.docker_available():
            sys.exit("Docker is not running. Start it, or use --backend local for trusted code only.")
        sandbox.ensure_image()
    return args.backend


def cmd_list(args) -> int:
    tasks = load_tasks(only=args.tasks)
    width = max(len(t.id) for t in tasks)
    for t in tasks:
        print(f"{t.id:<{width}}  {t.language:<6}  {t.difficulty:<6}  {t.category}")
    print(f"\n{len(tasks)} tasks")
    return 0


def cmd_validate(args) -> int:
    """Each task's reference must pass every hidden test and its naive solution must fail one."""
    tasks = load_tasks(only=args.tasks)
    backend = _backend(args)

    def check(task):
        ref = sandbox.run_candidate(task, task.reference(), backend)
        naive = sandbox.run_candidate(task, task.naive(), backend)
        return task, ref, naive

    bad = 0
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for fut in as_completed([pool.submit(check, t) for t in tasks]):
            task, ref, naive = fut.result()
            ok_ref = ref.outcome == "pass"
            ok_naive = naive.outcome != "pass"
            status = "ok " if ok_ref and ok_naive else "BAD"
            bad += status == "BAD"
            print(f"{status} {task.id:<24} reference: {ref.outcome} {ref.passed}/{ref.total} ({ref.seconds:.1f}s)"
                  f"   naive: {naive.outcome} {naive.passed}/{naive.total}")
            if not ok_ref:
                print("    reference log:\n" + _indent(ref.log))
            if not ok_naive:
                print("    naive solution passed every test: the tests do not catch the task's trap")
    print(f"\n{len(tasks) - bad}/{len(tasks)} tasks valid")
    return 1 if bad else 0


def _indent(text: str) -> str:
    return "\n".join("      " + line for line in text.splitlines()[-40:])


def _done_keys(path: Path) -> set[tuple]:
    if not path.exists():
        return set()
    keys = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            keys.add((r["model"], r["task"], r["sample"]))
    return keys


def cmd_run(args) -> int:
    tasks = load_tasks(only=args.tasks)
    if args.backend == "local" and not args.unsafe_local:
        sys.exit("Refusing to run model-written code on the host. Use --backend docker "
                 "(or pass --unsafe-local if you really mean it).")
    backend = _backend(args)
    try:
        models = [make_model(spec) for spec in args.model]
    except ModelError as exc:
        sys.exit(str(exc))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = _done_keys(out)
    jobs = [(m, t, s) for m in models for t in tasks for s in range(args.samples)
            if (m.spec, t.id, s) not in done]
    print(f"{len(jobs)} samples to run ({len(done)} already in {out})")
    lock = threading.Lock()

    def one(model, task, sample):
        record = {"model": model.spec, "task": task.id, "language": task.language, "sample": sample}
        try:
            reply = model.complete(task.model_prompt())
        except (ModelError, OSError, TimeoutError) as exc:
            return None, f"{model.spec} {task.id}#{sample}: model call failed: {exc}"
        code = extract_code(reply.text, task.language)
        record["gen_seconds"] = round(reply.seconds, 2)
        record["reply_chars"] = len(reply.text)
        if code is None:
            record.update(outcome="no_code", passed=0, total=0, seconds=0.0, log=reply.text[-2000:], code="")
        else:
            res = sandbox.run_candidate(task, code, backend)
            record.update(res.to_dict(), code=code)
        record["timestamp"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        return record, None

    failures = 0
    start = time.monotonic()
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = [pool.submit(one, *job) for job in jobs]
        for i, fut in enumerate(as_completed(futures), 1):
            record, error = fut.result()
            if error:
                failures += 1
                print(f"[{i}/{len(jobs)}] {error}", flush=True)
                continue
            with lock, out.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record) + "\n")
            print(f"[{i}/{len(jobs)}] {record['model']:<22} {record['task']:<24} #{record['sample']} "
                  f"{record['outcome']:<13} {record['passed']}/{record['total']}", flush=True)
    print(f"done in {time.monotonic() - start:.0f}s; {failures} model calls failed (re-run to retry them)")
    return 1 if failures else 0


def cmd_report(args) -> int:
    from .report import write_reports

    records = []
    for path in args.results:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if line.strip():
                records.append(json.loads(line))
    if not records:
        sys.exit("no records found")
    md, html = write_reports(records, load_tasks(), Path(args.md), Path(args.site))
    print(f"wrote {md} and {html}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ecb", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("list", help="list tasks")
    p.add_argument("--tasks", nargs="*")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("validate", help="check reference passes and naive fails for every task")
    p.add_argument("--tasks", nargs="*")
    p.add_argument("--backend", choices=["docker", "local"], default="docker")
    p.add_argument("--jobs", type=int, default=4)
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("run", help="ask models to solve tasks and grade the answers")
    p.add_argument("--model", action="append", required=True, help="e.g. claude-cli:sonnet (repeatable)")
    p.add_argument("--samples", type=int, default=3)
    p.add_argument("--tasks", nargs="*")
    p.add_argument("--out", default=str(REPO_ROOT / "results" / "runs.jsonl"))
    p.add_argument("--backend", choices=["docker", "local"], default="docker")
    p.add_argument("--unsafe-local", action="store_true", help="allow --backend local for model code")
    p.add_argument("--jobs", type=int, default=4)
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("report", help="build results.md and the static results site")
    p.add_argument("results", nargs="+")
    p.add_argument("--md", default=str(REPO_ROOT / "results" / "RESULTS.md"))
    p.add_argument("--site", default=str(REPO_ROOT / "docs" / "index.html"))
    p.set_defaults(func=cmd_report)

    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except TaskError as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    sys.exit(main())
