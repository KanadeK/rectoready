"""Plan artifact renderers and output boundary handling."""

from __future__ import annotations

import csv
import json
from html import escape
from io import StringIO
from pathlib import Path

from rectoready.model import InputError, Manifest
from rectoready.planner import Shot, compile_shots
from rectoready.reconcile import ReconcileResult


def render_plan_json(manifest: Manifest, shots: tuple[Shot, ...]) -> str:
    document = {
        "schema_version": 1,
        "volume_id": manifest.volume_id,
        "title": manifest.title,
        "shots": [
            {
                "shot_id": shot.id,
                "kind": shot.kind,
                "items": [
                    {"id": item.id, "label": item.label, "position": item.position}
                    for item in shot.items
                ],
            }
            for shot in shots
        ],
    }
    return json.dumps(document, ensure_ascii=False, indent=2) + "\n"


def render_plan_csv(shots: tuple[Shot, ...]) -> str:
    output = StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(("shot_id", "kind", "item_id", "label", "position"))
    for shot in shots:
        for item in shot.items:
            writer.writerow((shot.id, shot.kind, item.id, item.label, item.position))
    return output.getvalue()


def render_plan_html(manifest: Manifest, shots: tuple[Shot, ...]) -> str:
    rows = "\n".join(
        "<tr>"
        f"<td>{escape(shot.id)}</td>"
        f"<td>{escape(shot.kind)}</td>"
        f"<td>{escape(item.position)}</td>"
        f"<td><code>{escape(item.id)}</code></td>"
        f"<td>{escape(item.label)}</td>"
        "</tr>"
        for shot in shots
        for item in shot.items
    )
    title = escape(manifest.title)
    volume_id = escape(manifest.volume_id)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Capture plan: {title}</title>
<style>
body {{
  color: #24221f;
  background: #f7f3ea;
  font: 16px/1.5 system-ui, sans-serif;
  margin: 2rem auto;
  max-width: 70rem;
  padding: 0 1rem;
}}
table {{ border-collapse: collapse; width: 100%; background: #fff; }}
th, td {{ border: 1px solid #c9c1b4; padding: .55rem; text-align: left; }}
th {{ background: #e9e1d3; }}
code {{ font-family: ui-monospace, monospace; }}
</style>
</head>
<body>
<main>
<h1>{title}</h1>
<p>Volume <code>{volume_id}</code> · {len(shots)} shots</p>
<table>
<thead><tr><th>Shot</th><th>Kind</th><th>Position</th><th>Item</th><th>Label</th></tr></thead>
<tbody>
{rows}
</tbody>
</table>
</main>
</body>
</html>
"""


def write_plan_artifacts(manifest: Manifest, output_dir: Path) -> tuple[Path, ...]:
    shots = compile_shots(manifest)
    return _write_artifacts(
        output_dir,
        (
            ("plan.json", render_plan_json(manifest, shots)),
            ("shot-list.csv", render_plan_csv(shots)),
            ("report.html", render_plan_html(manifest, shots)),
        ),
        kind="plan",
    )


def render_reconcile_json(result: ReconcileResult) -> str:
    document = {
        "schema_version": 1,
        "volume_id": result.volume_id,
        "title": result.title,
        "complete": result.complete,
        "expected_shots": [shot.id for shot in result.shots],
        "observed_rows": [
            {"filename": row.filename, "shot_id": row.shot_id} for row in result.rows
        ],
        "findings": [
            {
                "code": finding.code,
                "name": finding.name,
                "subject": finding.subject,
                "message": finding.message,
                "repair": finding.repair,
            }
            for finding in result.findings
        ],
        "renames": [
            {"source": entry.source, "target": entry.target, "shot_id": entry.shot_id}
            for entry in result.renames
        ],
    }
    return json.dumps(document, ensure_ascii=False, indent=2) + "\n"


def render_rename_csv(result: ReconcileResult) -> str:
    output = StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(("source", "target", "shot_id"))
    for entry in result.renames:
        writer.writerow((entry.source, entry.target, entry.shot_id))
    return output.getvalue()


def render_reconcile_html(result: ReconcileResult) -> str:
    status = "Complete" if result.complete else "Needs repair"
    if result.findings:
        findings = "\n".join(
            "<li>"
            f"<strong>{escape(finding.code)} {escape(finding.name)}</strong> "
            f"<code>{escape(finding.subject)}</code>: {escape(finding.message)} "
            f"<em>Fix: {escape(finding.repair)}</em>"
            "</li>"
            for finding in result.findings
        )
        findings_section = f"<ul>{findings}</ul>"
    else:
        findings_section = "<p>No findings.</p>"
    rename_rows = "\n".join(
        "<tr>"
        f"<td><code>{escape(entry.source)}</code></td>"
        f"<td><code>{escape(entry.target)}</code></td>"
        f"<td>{escape(entry.shot_id)}</td>"
        "</tr>"
        for entry in result.renames
    )
    title = escape(result.title)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Reconciliation: {title}</title>
<style>
body {{
  color: #24221f;
  background: #f7f3ea;
  font: 16px/1.5 system-ui, sans-serif;
  margin: 2rem auto;
  max-width: 70rem;
  padding: 0 1rem;
}}
table {{ border-collapse: collapse; width: 100%; background: #fff; }}
th, td {{ border: 1px solid #c9c1b4; padding: .55rem; text-align: left; }}
th {{ background: #e9e1d3; }}
code {{ font-family: ui-monospace, monospace; }}
</style>
</head>
<body>
<main>
<h1>{title}</h1>
<p><strong>{status}</strong> · {len(result.rows)} rows · {len(result.shots)} expected shots</p>
<h2>Findings</h2>
{findings_section}
<h2>Canonical rename manifest</h2>
<table>
<thead><tr><th>Source</th><th>Target</th><th>Shot</th></tr></thead>
<tbody>
{rename_rows}
</tbody>
</table>
</main>
</body>
</html>
"""


def write_reconcile_artifacts(result: ReconcileResult, output_dir: Path) -> tuple[Path, ...]:
    return _write_artifacts(
        output_dir,
        (
            ("reconcile.json", render_reconcile_json(result)),
            ("rename.csv", render_rename_csv(result)),
            ("report.html", render_reconcile_html(result)),
        ),
        kind="reconciliation",
    )


def _write_artifacts(
    output_dir: Path, artifacts: tuple[tuple[str, str], ...], *, kind: str
) -> tuple[Path, ...]:
    paths = tuple(output_dir / name for name, _ in artifacts)
    if output_dir.exists() and not output_dir.is_dir():
        raise InputError(
            f"cannot create output directory '{output_dir.name}'",
            "Choose a writable directory path for --out.",
        )
    existing = next((path for path in paths if path.exists()), None)
    if existing is not None:
        raise InputError(
            f"output file '{existing.name}' already exists",
            "Choose a new --out directory or move the existing artifacts.",
        )
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        for path, (_, content) in zip(paths, artifacts, strict=True):
            path.write_text(content, encoding="utf-8", newline="\n")
    except OSError as error:
        raise InputError(
            f"cannot write {kind} artifacts: {error.strerror or error}",
            "Choose a writable directory path for --out.",
        ) from error
    return paths
