# ADR-0001: Model physical leaves explicitly

## Status

Accepted

## Date

2026-08-27

## Context

Small book-scanning workflows often start cleanup or OCR before discovering a
missing verso, duplicated spread, or incorrectly ordered capture. Filenames and
printed page numbers are unreliable structural evidence: cameras number files
by time, covers and blank leaves may be unnumbered, and foldouts need dedicated
views.

RectoReady v0.1.0 must remain offline, explainable, runnable in under a minute,
and small enough for a solo maintainer. It must produce useful failure evidence
without claiming image-quality or OCR correctness.

## Decision

Represent a left-to-right bound volume as an ordered list of physical leaves,
each with recto and verso surfaces. Derive the first recto, interior
verso/next-recto spreads, and final verso deterministically. Insert each declared
extra capture immediately after the shot containing its referenced surface.

Use strict JSON for the manifest and a two-column CSV for observed captures.
Keep a standard-library-only runtime. Validate untrusted inputs and filesystem
paths at boundaries, then use immutable internal records. Never apply renames;
emit a complete advisory mapping only when reconciliation has no findings.

## Alternatives considered

### Infer order from filenames

Fast to start, but it confuses capture chronology with physical structure and
cannot reliably represent covers, blanks, retakes, or foldouts. Rejected because
the exact problem is finding disagreement between chronology and structure.

### Infer pages with OCR or image models

Potentially reduces manifest work, but introduces large dependencies,
nondeterminism, language/layout error, and image-quality claims. Rejected for
the v0.1.0 structural checker.

### Build a GUI or institutional workflow service

Could manage projects, users, scanners, and databases, but overlaps mature
digitization suites and cannot be delivered as the narrow 60-second product.
Rejected in favor of files that remain inspectable and portable.

### Apply the rename plan automatically

Convenient after success, but source mutation raises recovery and trust costs.
Rejected for v0.1.0; downstream tools or the user may review and apply the CSV.

## Consequences

- Planning and findings are deterministic and easy to test.
- The user must declare the true leaf structure; RectoReady cannot prove that
  declaration is correct.
- Only left-to-right bound volumes are supported until a separately specified
  capture model exists.
- JSON, CSV, and HTML can be generated from one result without a database.
- Source captures stay recoverable because RectoReady only reads them.
