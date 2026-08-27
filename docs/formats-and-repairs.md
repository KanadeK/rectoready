# Formats and repairs

This document is the v0.1.0 user-facing data contract. The stricter engineering
contract is [spec.md](spec.md).

## Manifest JSON

The root object requires `schema_version`, `volume_id`, `title`, and `leaves`.
`extra_captures` is optional. Unknown keys are rejected so a misspelling cannot
silently change the plan. See the complete
[`field-notes` manifest](../examples/field-notes/manifest.json).

Identifiers use lowercase ASCII letters, digits, and single hyphens. Every
physical leaf contains a recto and verso surface with a unique ID and a
non-empty label. An extra capture has its own ID, label, and an `after_surface`
that refers to a declared surface.

```json
{
  "schema_version": 1,
  "volume_id": "field-notes",
  "title": "Field Notes",
  "leaves": [
    {
      "id": "leaf-001",
      "recto": {"id": "leaf-001-r", "label": "page 1"},
      "verso": {"id": "leaf-001-v", "label": "page 2"}
    }
  ],
  "extra_captures": []
}
```

`rectoready init` produces this repetitive structure and refuses to overwrite
its `--output` file.

## Shot-plan artifacts

`rectoready plan MANIFEST --out DIR` assigns stable sequential shot IDs. It
writes all content only after the manifest validates and refuses existing
artifact files.

- `plan.json` contains the volume identity and ordered shots. Each item has an
  ID, label, and `left`, `right`, or `center` position.
- `shot-list.csv` has columns `shot_id,kind,item_id,label,position`. A spread
  has two rows with the same shot ID.
- `report.html` contains the same plan in a self-contained page.

## Capture-log CSV

The UTF-8 CSV header must be exactly:

```csv
filename,shot_id
```

Each filename must be non-empty and relative to `--capture-root`. Drive paths,
absolute paths, and `..` segments are invalid input. RectoReady resolves the
path and rejects a symlink or other route that leaves the capture root.

An empty data section is valid and reports every expected shot as missing. A
well-formed log can still have findings; that is exit `1`, not invalid input.

## Reconciliation artifacts

`rectoready reconcile MANIFEST LOG --capture-root DIR --out DIR` writes:

- `reconcile.json` with `complete`, expected shots, observed rows, findings,
  and canonical rename entries;
- `rename.csv` with `source,target,shot_id`;
- `report.html` with the same status, findings, repairs, and mapping.

When `complete` is false, the rename list is empty and `rename.csv` contains
only its header. Canonical targets use
`<volume_id>__<shot_id><lowercase-original-extension>`. Sources remain relative
paths, and no artifact contains the absolute capture root.

## Findings

| Code | Trigger | Repair |
| --- | --- | --- |
| `RR101 MISSING_SHOT` | Expected shot count is zero. | Capture it or add its existing filename. |
| `RR102 DUPLICATE_SHOT` | Expected shot count exceeds one. | Keep the one intended row. |
| `RR103 UNEXPECTED_SHOT` | Shot ID is not in this plan. | Use a planned ID or remove the row. |
| `RR104 DUPLICATE_FILE` | Filename occurs more than once. | Map each source once. |
| `RR105 OUT_OF_ORDER` | Known shot order moves backward. | Match `shot-list.csv` order. |
| `RR106 MISSING_FILE` | Path is absent or not a regular file. | Restore it or correct the filename. |
| `RR107 EMPTY_FILE` | Regular file size is zero. | Replace it with the intended capture. |

## Exit codes

- `0`: plan completed, or reconciliation is complete.
- `1`: reconciliation completed and wrote a trustworthy findings report.
- `2`: arguments, JSON, CSV, paths, I/O, or output conflicts prevented a
  trustworthy run.

Every exit-`2` RectoReady diagnostic includes an input error and a `Fix:` line.
Standard `argparse` syntax errors also exit `2` with command usage.
