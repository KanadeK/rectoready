# Spec: RectoReady v0.1.0

## Objective

RectoReady is an offline CLI for people digitizing LTR bound volumes. It turns
a physical-leaf manifest into an expected shot sequence, reconciles that
sequence with a two-column capture log and real files, and emits either a
complete canonical rename manifest or actionable diagnostics.

User story: when I finish photographing/scanning a bound volume, I want to know
which physical surface is missing, duplicated, unexpected, or out of order
before I start image cleanup or OCR.

## Observable contract

### Manifest

```json
{
  "schema_version": 1,
  "volume_id": "field-notes-1912",
  "title": "Field Notes, 1912",
  "leaves": [
    {
      "id": "cover",
      "recto": {"id": "cover-r", "label": "front cover"},
      "verso": {"id": "cover-v", "label": "inside front cover"}
    },
    {
      "id": "leaf-001",
      "recto": {"id": "leaf-001-r", "label": "page 1"},
      "verso": {"id": "leaf-001-v", "label": "page 2"}
    }
  ],
  "extra_captures": [
    {
      "id": "map-open",
      "after_surface": "leaf-001-v",
      "label": "foldout map fully opened"
    }
  ]
}
```

Required invariants at the user-input boundary:

- `schema_version` is exactly `1`.
- `volume_id`, leaf IDs, surface IDs, and extra-capture IDs are non-empty,
  unique strings using lowercase ASCII letters, digits, and hyphens.
- At least one leaf exists; every leaf has recto and verso surface objects.
- Surface labels and the title are non-empty human-readable strings.
- Every `after_surface` names a declared surface.
- Unknown keys are rejected so misspellings fail fast.

`rectoready init --volume-id NAME --leaves N --output FILE` creates the
repetitive valid structure. It refuses to overwrite an existing file.

### Planning

For leaves `[L1, L2, ... Ln]`, planning emits:

1. `L1.recto` as a single shot;
2. for each adjacent pair, `Li.verso` on the left and `Li+1.recto` on the
   right as an interior spread;
3. `Ln.verso` as a final single shot;
4. each extra capture as its own shot immediately after the shot containing
   its referenced surface.

Shots receive stable sequential IDs (`shot-0001`, ...). The command writes
`plan.json`, `shot-list.csv`, and self-contained `report.html` only after the
manifest validates.

### Reconciliation

The capture log is UTF-8 CSV with exactly these columns:

```csv
filename,shot_id
IMG_1001.pgm,shot-0001
IMG_1002.pgm,shot-0002
```

`rectoready reconcile MANIFEST LOG --capture-root DIR --out DIR` checks:

- every expected shot is represented exactly once;
- no unexpected shot ID or reused filename exists;
- rows are in expected shot order;
- every filename is a relative path contained by `DIR`;
- every referenced path is an existing, non-empty regular file.

It always writes `reconcile.json`, `rename.csv`, and `report.html` for a
well-formed reconciliation, even when findings block completion. Source files
are never modified. Canonical targets are
`<volume_id>__<shot_id><lowercase-original-extension>`.

### Diagnostics and exits

- Exit `0`: command completed; reconciliation is complete.
- Exit `1`: reconciliation ran but capture findings require repair.
- Exit `2`: invalid arguments/input or I/O prevented a trustworthy run.

Finding codes are stable public output:

- `RR101 MISSING_SHOT`
- `RR102 DUPLICATE_SHOT`
- `RR103 UNEXPECTED_SHOT`
- `RR104 DUPLICATE_FILE`
- `RR105 OUT_OF_ORDER`
- `RR106 MISSING_FILE`
- `RR107 EMPTY_FILE`

Each console/report finding names the affected shot/file and one repair.

## Tech stack

- Python 3.11+ and standard-library runtime only.
- `argparse`, `dataclasses`, `json`, `csv`, `pathlib`, and `html` for the
  implementation.
- Hatchling build backend; wheel and sdist distribution.
- Pytest/coverage, Ruff, and strict mypy as development gates.
- `uv` for locked development and reproducible validation.
- GitHub Actions on Ubuntu/Python 3.11 and Windows/current Python.

No runtime dependency, network call, subprocess, database, or browser is part
of the product.

## Commands

```text
Setup:        uv sync --extra dev --locked
Focused test: uv run --no-sync pytest tests/test_planner.py -q
Tests:        uv run --no-sync pytest
Format:       uv run --no-sync ruff format --check .
Lint:         uv run --no-sync ruff check .
Types:        uv run --no-sync mypy src tests scripts
Build:        uv build --no-sources
Full gate:    uv run --no-sync python scripts/check.py
```

## Project structure

```text
src/rectoready/     package, CLI, parsing, planning, reconciliation, rendering
tests/              unit, integration, CLI, and installed-entry tests
examples/           valid manifest/log/files plus boundary and failure inputs
docs/               research, specification, formats, and repair guidance
scripts/check.py    one complete local/CI/release acceptance command
scripts/release.py  deterministic wheel/sdist-adjacent release assets
tasks/              implementation plan and live task checklist
.github/workflows/  CI and tagged-release automation
```

## Code style

Use small typed functions and immutable domain records. Validate untrusted
files at parsing boundaries; internal functions receive valid models and do
not repeat impossible-state checks.

```python
@dataclass(frozen=True)
class Surface:
    id: str
    label: str


def compile_shots(manifest: Manifest) -> tuple[Shot, ...]:
    """Return the deterministic physical capture order for a valid manifest."""
```

Use `snake_case`, explicit return types, `pathlib.Path`, stable ordering, and
specific exceptions. Do not catch `Exception`, silently default malformed
input, or create abstractions for a single use.

## Testing strategy

- Unit tests: exact physical sequence, extra-capture insertion, IDs, canonical
  names, and every validation/diagnostic rule.
- Integration tests: real temporary files and CSV/JSON/HTML artifacts; no mocks.
- CLI tests: exit `0`, `1`, and `2`, stderr repair messages, and no output on
  invalid manifests.
- Gate examples: valid six-leaf volume, one-leaf boundary, missing-shot and
  duplicate-shot failures.
- Release gate: >=90% branch coverage, package build, clean virtual environment
  wheel install, installed console entry on real examples, standalone zipapp,
  and README primary commands.

Tests assert behavior and output, not internal call order. No test may be
skipped to make the gate green.

## Boundaries

Always:

- keep outputs deterministic and source captures read-only;
- return documented exit codes and actionable errors;
- run the single full gate before commits that claim a complete slice;
- update this spec before changing a public input/output contract.

Ask first (outside the v0.1.0 authorization):

- mutating/renaming user capture files;
- adding network services, accounts, telemetry, or paid dependencies;
- adding a new binding/capture model with different physical semantics.

Never:

- infer missing pages from OCR or fabricate a successful mapping;
- overwrite source inputs or existing `init`/output targets;
- swallow malformed input, path escape, or file-system errors;
- claim image quality, archival compliance, or OCR correctness.

## Success criteria

1. The valid example compiles to the exact physical shot order and reconciles
   against real non-empty files with exit `0`.
2. Boundary and failure examples produce their documented outputs/exits and
   concrete repairs.
3. JSON, CSV, and HTML outputs are deterministic and contain no absolute paths.
4. Format, lint, strict types, tests/coverage, examples, build, clean install,
   installed entry, zipapp, and README commands pass through `scripts/check.py`.
5. Public GitHub default branch CI, annotated `v0.1.0`, formal Release/assets,
   public unauthenticated access, remote re-download/install/run, contributor
   hygiene, clean local worktree, and Gmail delivery are all separately proven.

## Known limitations

- Only LTR bound-volume sequencing is modeled.
- RectoReady trusts the declared physical leaf structure; it does not recognize
  printed page numbers automatically.
- It proves structural mapping and file presence/non-emptiness, not image
  decodability, resolution, focus, color, crop, or archival quality.
- The rename CSV is advisory and is never applied by v0.1.0.

## Open questions

None block v0.1.0. The user's goal explicitly authorizes routine product and
technical choices, so this spec is the implementation baseline.

