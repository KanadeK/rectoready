"""Plan artifact renderers and output boundary handling."""

from __future__ import annotations

import csv
import json
from html import escape
from io import StringIO
from pathlib import Path

from rectoready.model import InputError, Manifest
from rectoready.planner import Shot, compile_shots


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
    paths = (
        output_dir / "plan.json",
        output_dir / "shot-list.csv",
        output_dir / "report.html",
    )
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
        contents = (
            render_plan_json(manifest, shots),
            render_plan_csv(shots),
            render_plan_html(manifest, shots),
        )
        for path, content in zip(paths, contents, strict=True):
            path.write_text(content, encoding="utf-8", newline="\n")
    except OSError as error:
        raise InputError(
            f"cannot write plan artifacts: {error.strerror or error}",
            "Choose a writable directory path for --out.",
        ) from error
    return paths
