# RectoReady

## Problem statement

How might we help people digitizing a bound volume prove that every physical
surface was captured exactly once and in the intended order before they spend
time on cleanup or OCR?

The target user is a solo book scanner, a small archive, or a researcher with a
camera/flatbed workflow but without an institutional digitization platform.
Today the usual workaround is a filename sequence, a handwritten checklist,
and a late visual review. A missed leaf or ambiguous retake may only surface
after processing hundreds of images.

Success for v0.1.0 is a one-minute, offline flow:

1. describe the physical leaves and special captures;
2. compile the expected single-page/spread shot list;
3. reconcile a real capture log and capture directory;
4. receive either a complete canonical rename manifest or precise repairs for
   missing, duplicated, unexpected, out-of-order, or absent files.

## Candidates considered

The local inventory on 2026-08-27 covered roughly 200 project directories,
including document/PDF tools, physical packing and scheduling solvers, archive
inspection, print checks, and several new projects being built the same day.
The following candidates were deliberately chosen from different domains.

Scores are 1-5 against the seven criteria in the project brief: real problem,
substantive differentiation, non-shell implementation, 60-second demo,
v0.1.0 feasibility, installation/search clarity, and maintenance cost.

| Candidate | Domain and real job | Score | Decision |
| --- | --- | ---: | --- |
| **RectoReady** | Bound-volume digitization: compile physical leaves into shots and reconcile captures before OCR | **34/35** | Chosen: high differentiation, deterministic core, no hardware or cloud dependency |
| NeedleRelay | Knitting: assign interchangeable tips/cables across works in progress and expose the smallest shortage | 31/35 | Rejected: real but relatively infrequent pain and high structured-input burden |
| SpoolRelay | 3D printing: allocate partial filament spools across a pending print queue | 28/35 | Rejected: active projects already combine queues, inventory, matching, and pending-demand warnings |
| ClampPlan | Woodworking: place available clamps across a panel glue-up | 27/35 | Rejected: useful output depends on material/joint expertise that cannot be reduced to a safe general rule in this release |

The rejected directions are not backlog items. They are recorded to avoid
silently recycling them into future scope.

## Closest public projects and concrete differences

The following README/project pages were read, not inferred from search snippets.
Links and descriptions were checked on 2026-08-27; repository activity and
popularity can change.

1. [ScanTailor Advanced](https://github.com/arpadbalind/ScanTailor) processes
   already captured images: splitting, deskewing, borders, content selection,
   and dewarping. Its README explicitly places scanning and document assembly
   out of scope. RectoReady does not alter pixels; it proves the capture set and
   order before ScanTailor receives it.
2. [Aglaia](https://github.com/yb85/aglaia) is an end-to-end camera/PDF capture,
   image correction, OCR, and export application with native GUI and optional
   acceleration. RectoReady is a small metadata/file reconciliation CLI: no
   camera control, ML, OCR, PDF generation, or GUI.
3. [photos2pdf](https://github.com/chrisspen/photos2pdf) sorts photos by filename,
   assumes each is a two-page spread, runs ScanTailor/ImageMagick, and assembles
   a PDF. RectoReady addresses the assumption before that pipeline: it derives
   the expected spread sequence from physical leaves, checks the logged files,
   and emits a reviewed rename manifest.
4. [Kitodo.Production](https://github.com/kitodo/kitodo-production) is a Tomcat,
   MySQL, and Java workflow platform for institutional mass digitization and
   standards such as METS/MODS/ALTO. RectoReady needs only Python and local
   files, and intentionally does not manage catalogs, users, or institutions.
5. [Goobi workflow](https://github.com/intranda/goobi-workflow) models complete
   institutional digitization processes, integrates scanners/OCR, and includes
   pagination and metadata editing. RectoReady provides one portable preflight
   that can be used without deploying a server or adopting a full workflow.
6. [OnTheBooks](https://github.com/UNC-Libraries-data/OnTheBooks/blob/main/workflow.md)
   documents a corpus-specific pipeline whose team manually combined filenames,
   leaf numbers, hand side, printed page numbers, and section metadata in CSV.
   RectoReady turns the reusable capture-completeness part of that kind of
   process into a versioned input contract and deterministic diagnostics.
7. [Book Scan Wizard](https://sourceforge.net/projects/bookscanwizard/) corrects
   crop, rotation, keystone, DPI, color, and lighting for camera captures.
   RectoReady remains upstream and structural rather than image-processing.

Searches also covered combinations of `book scanning`, `capture manifest`,
`foliation`, `recto verso`, `missing pages`, and `capture reconciliation` on
GitHub. This evidence supports a differentiated wedge; it is not a claim that
no similar project exists anywhere on GitHub.

## Recommended direction

Build a dependency-free Python CLI named **RectoReady**. A manifest lists the
physical leaves as recto/verso surfaces plus optional dedicated captures (for
example, an opened foldout). RectoReady deterministically derives the closed
front, interior spread, special-capture, and final-verso shot sequence. A
capture log then maps actual filenames to those shot IDs. Reconciliation checks
the log against the real directory and produces stable JSON, CSV, and a
self-contained HTML report.

The core insight is to work from physical leaves, not assumed page filenames.
Image-processing tools can fix a crooked image; they cannot recover a surface
that was never captured.

## Key assumptions to validate

- [x] Existing lightweight tools usually begin with an already ordered image
  sequence. Validation: the closest README files above focus on capture/image
  processing or full institutional workflow rather than a small structural
  preflight.
- [ ] Users will tolerate a small JSON leaf manifest. Validation: ship `init`
  to generate the repetitive structure and an editable six-leaf example.
- [ ] A capture log is less work than discovering omissions after OCR.
  Validation: keep the log to two CSV columns (`filename,shot_id`) and make
  every repair directly executable.
- [ ] Structural completeness is valuable without pixel-quality inspection.
  Validation: state the boundary prominently and make outputs composable with
  ScanTailor/OCR tools.

## MVP scope

- LTR bound volumes with one recto and one verso surface per physical leaf.
- `init`, `plan`, and `reconcile` commands with stable exit codes.
- Optional dedicated captures placed after a declared surface.
- Real capture-directory checks and diagnostics for missing/duplicate/
  unexpected/out-of-order mappings, missing files, and empty files.
- Deterministic JSON/CSV/self-contained HTML outputs and a canonical rename
  manifest; inputs are never renamed or modified.
- Success, boundary, and intentional-failure examples; tests, package, CI,
  release assets, and clean-install verification.

## Not doing (and why)

- **Image quality, blur, color, crop, dewarp, or OCR** — mature adjacent tools
  own pixel processing; pretending to judge it would blur the product contract.
- **Automatic page-number recognition** — it adds ML/OCR uncertainty before the
  structural model is proven useful.
- **RTL bindings, loose-sheet duplex feeds, and multi-volume works** — each has
  different sequencing rules; v0.1.0 documents the LTR bound-volume limit.
- **Renaming or moving capture files** — v0.1.0 emits a reviewable manifest and
  never mutates source evidence.
- **METS/MODS/IIIF export or scanner integration** — institutional integration
  would dominate the small standalone product.
- **GUI, accounts, cloud sync, database, or telemetry** — none is required for
  the one core job.

## Open questions after v0.1.0

- Which additional physical structures (gatefolds, tipped-in plates, RTL books)
  deserve explicit models based on user evidence?
- Should a later release export a small METS/IIIF bridge without becoming a
  workflow platform?
- Do real capture systems expose enough metadata to generate the two-column log
  automatically through optional adapters?

