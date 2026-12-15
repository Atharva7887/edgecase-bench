"""Turn result records into a Markdown report and a single-file static HTML site."""

from __future__ import annotations

import html
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from .scoring import Cell, model_score, summarize
from .tasks import Task

OUTCOME_LABELS = {
    "pass": "pass", "fail": "wrong answer", "compile_error": "compile error",
    "runtime_error": "crash / error", "timeout": "timeout", "no_code": "no code",
}


def _model_label(spec: str) -> str:
    return spec.split(":", 1)[1] if ":" in spec else spec


def _first_failures(records: list[dict], limit: int = 3) -> list[str]:
    """Names of the first failing checks across a cell's failed samples (from runner logs)."""
    names: Counter = Counter()
    for r in records:
        if r["outcome"] == "pass":
            continue
        log = r.get("log", "")
        found = re.findall(r"^FAIL (.+)$", log, re.M)            # C++ harness
        found += re.findall(r"^FAILED \S+::(\S+)", log, re.M)     # pytest summary
        if not found and r["outcome"] != "fail":
            found = [OUTCOME_LABELS[r["outcome"]]]
        for name in dict.fromkeys(found):
            names[name.split(" - ")[0][:90]] += 1
    return [n for n, _ in names.most_common(limit)]


def _pct(x: float | None) -> str:
    return "n/a" if x is None else f"{100 * x:.0f}%"


def build_markdown(records: list[dict], tasks: list[Task]) -> str:
    table = summarize(records)
    models = sorted(table, key=lambda m: -(model_score(table[m], 1) or 0))
    task_ids = [t.id for t in tasks if any(t.id in table[m] for m in models)]
    by_id = {t.id: t for t in tasks}
    n_samples = max((c.n for m in models for c in table[m].values()), default=0)

    lines = ["# Results", ""]
    lines.append(f"{len(task_ids)} tasks, {len(models)} models, up to {n_samples} samples per task. "
                 "A sample passes only if it passes **every** hidden test.")
    lines += ["", "| Model | pass@1 | pass@3 | tasks never solved | mean share of tests passed |",
              "|---|---|---|---|---|"]
    for m in models:
        cells = table[m]
        never = sum(1 for c in cells.values() if c.c == 0)
        frac = sum(c.mean_test_fraction for c in cells.values()) / len(cells)
        lines.append(f"| {_model_label(m)} | {_pct(model_score(cells, 1))} | {_pct(model_score(cells, 3))} "
                     f"| {never}/{len(cells)} | {_pct(frac)} |")
    lines += ["", "## Per task (samples passed / samples run)", "",
              "| Task | Lang | " + " | ".join(_model_label(m) for m in models) + " |",
              "|---|---|" + "---|" * len(models)]
    for tid in task_ids:
        row = [f"[{tid}](../tasks/{tid}/prompt.md)", by_id[tid].language]
        for m in models:
            c = table[m].get(tid)
            row.append(f"{c.c}/{c.n}" if c else "")
        lines.append("| " + " | ".join(row) + " |")
    lines += ["", "## What went wrong", ""]
    for tid in task_ids:
        lines.append(f"### {tid}")
        lines.append("")
        lines.append(by_id[tid].why_hard.replace("\n", " "))
        lines.append("")
        for m in models:
            recs = [r for r in records if r["model"] == m and r["task"] == tid]
            if not recs:
                continue
            outcomes = Counter(r["outcome"] for r in recs)
            summary = ", ".join(f"{n} {OUTCOME_LABELS[o]}" for o, n in outcomes.most_common())
            fails = _first_failures(recs)
            extra = f"; most common failing checks: {', '.join(f'`{f}`' for f in fails)}" if fails else ""
            lines.append(f"- **{_model_label(m)}**: {summary}{extra}")
        lines.append("")
    return "\n".join(lines)


def _cell_class(cell: Cell | None) -> str:
    if cell is None:
        return "na"
    if cell.c == cell.n:
        return "all"
    return "some" if cell.c else "none"


def build_html(records: list[dict], tasks: list[Task]) -> str:
    table = summarize(records)
    models = sorted(table, key=lambda m: -(model_score(table[m], 1) or 0))
    by_id = {t.id: t for t in tasks}
    task_ids = [t.id for t in tasks if any(t.id in table[m] for m in models)]
    esc = html.escape

    score_rows = []
    for m in models:
        cells = table[m]
        never = sum(1 for c in cells.values() if c.c == 0)
        score_rows.append(
            f"<tr><th scope='row'>{esc(_model_label(m))}</th><td class='num'>{_pct(model_score(cells, 1))}</td>"
            f"<td class='num'>{_pct(model_score(cells, 3))}</td><td class='num'>{never}/{len(cells)}</td></tr>")

    grid_rows = []
    for tid in task_ids:
        t = by_id[tid]
        tds = []
        for m in models:
            c = table[m].get(tid)
            label = f"{c.c}/{c.n}" if c else "–"
            tip = ", ".join(f"{n} {OUTCOME_LABELS[o]}" for o, n in c.outcomes.most_common()) if c else ""
            tds.append(f"<td class='cell {_cell_class(c)}' title='{esc(tip)}'>{label}</td>")
        grid_rows.append(f"<tr><th scope='row'><a href='#{tid}'>{esc(tid)}</a></th>"
                         f"<td class='lang'>{t.language}</td>{''.join(tds)}</tr>")

    details = []
    for tid in task_ids:
        t = by_id[tid]
        items = []
        for m in models:
            recs = [r for r in records if r["model"] == m and r["task"] == tid]
            if not recs:
                continue
            outcomes = Counter(r["outcome"] for r in recs)
            summary = ", ".join(f"{n} {OUTCOME_LABELS[o]}" for o, n in outcomes.most_common())
            fails = _first_failures(recs)
            fail_html = (" <span class='muted'>failing checks:</span> "
                         + ", ".join(f"<code>{esc(f)}</code>" for f in fails)) if fails else ""
            items.append(f"<li><strong>{esc(_model_label(m))}</strong>: {esc(summary)}{fail_html}</li>")
        details.append(
            f"<section class='task' id='{tid}'><h3>{esc(t.title)}</h3>"
            f"<p class='meta'>{esc(tid)} · {t.language} · {esc(t.category)} · {esc(t.difficulty)} · "
            f"<a href='https://github.com/Atharva7887/edgecase-bench/tree/main/tasks/{tid}'>spec, tests and reference</a></p>"
            f"<p>{esc(t.why_hard)}</p><ul>{''.join(items)}</ul></section>")

    n_samples = max((c.n for m in models for c in table[m].values()), default=0)
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    head = "".join(f"<th scope='col'>{esc(_model_label(m))}</th>" for m in models)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>edgecase-bench: coding tasks frontier models get wrong</title>
<style>
:root {{ --fg:#1d1d1f; --muted:#6e6e73; --line:#e5e5ea; --bg:#fbfbfd; --all:#1f7a4d; --some:#b7791f; --none:#b42318; }}
@media (prefers-color-scheme: dark) {{ :root {{ --fg:#f2f2f7; --muted:#a1a1a6; --line:#2c2c2e; --bg:#111113; --all:#4ade80; --some:#fbbf24; --none:#f87171; }} }}
* {{ box-sizing:border-box; }}
body {{ margin:0; font:16px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif; color:var(--fg); background:var(--bg); }}
main {{ max-width:920px; margin:0 auto; padding:48px 20px 80px; }}
h1 {{ font-size:2rem; line-height:1.2; margin:0 0 8px; }}
h2 {{ font-size:1.25rem; margin:48px 0 12px; }}
h3 {{ font-size:1.05rem; margin:0 0 4px; }}
p.lede {{ color:var(--muted); font-size:1.1rem; margin:0 0 24px; max-width:62ch; }}
a {{ color:inherit; text-underline-offset:3px; }}
table {{ border-collapse:collapse; width:100%; font-variant-numeric:tabular-nums; }}
th, td {{ padding:8px 10px; border-bottom:1px solid var(--line); text-align:left; }}
td.num, td.cell {{ text-align:center; }}
thead th {{ font-weight:600; color:var(--muted); font-size:.85rem; }}
td.cell.all {{ color:var(--all); font-weight:600; }}
td.cell.some {{ color:var(--some); font-weight:600; }}
td.cell.none {{ color:var(--none); font-weight:600; }}
td.lang {{ color:var(--muted); font-size:.85rem; }}
.task {{ padding:20px 0; border-bottom:1px solid var(--line); }}
.meta, .muted {{ color:var(--muted); font-size:.85rem; }}
code {{ font-family:ui-monospace,SFMono-Regular,Consolas,monospace; font-size:.85em; }}
ul {{ padding-left:20px; margin:8px 0 0; }}
.scroll {{ overflow-x:auto; }}
footer {{ margin-top:48px; color:var(--muted); font-size:.85rem; }}
</style>
</head>
<body>
<main>
<h1>edgecase-bench</h1>
<p class="lede">{len(task_ids)} hand-written Python and C++ tasks, each built around a specific trap.
Model solutions run in a locked-down Docker sandbox against hidden tests; a sample counts only if it
passes every test. {n_samples} samples per model per task.</p>

<h2>Scores</h2>
<div class="scroll"><table>
<thead><tr><th scope="col">Model</th><th scope="col">pass@1</th><th scope="col">pass@3</th><th scope="col">tasks never solved</th></tr></thead>
<tbody>{''.join(score_rows)}</tbody>
</table></div>

<h2>Per task</h2>
<p class="muted">Samples passed out of samples run. Hover a cell for the breakdown.</p>
<div class="scroll"><table>
<thead><tr><th scope="col">Task</th><th scope="col">Lang</th>{head}</tr></thead>
<tbody>{''.join(grid_rows)}</tbody>
</table></div>

<h2>The traps, and what went wrong</h2>
{''.join(details)}

<footer>Generated {generated} from {len(records)} graded samples.
Source, tasks and raw results: <a href="https://github.com/Atharva7887/edgecase-bench">github.com/Atharva7887/edgecase-bench</a>.</footer>
</main>
</body>
</html>
"""


def write_reports(records: list[dict], tasks: list[Task], md_path: Path, html_path: Path) -> tuple[Path, Path]:
    md_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(build_markdown(records, tasks), encoding="utf-8")
    html_path.write_text(build_html(records, tasks), encoding="utf-8")
    slim = [{k: v for k, v in r.items() if k not in ("code", "log")} for r in records]
    (html_path.parent / "results.json").write_text(json.dumps(slim, indent=1), encoding="utf-8")
    return md_path, html_path
