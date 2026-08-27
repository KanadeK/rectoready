# Implementation Plan: RectoReady v0.1.0

## Overview

Build the smallest complete offline chain from a physical leaf manifest to a
reconciled set of real capture files and a reviewable rename manifest. Work in
thin, test-first slices; each checkpoint leaves the package runnable.

## Architecture decisions

- Model physical leaves explicitly and derive spreads; do not infer structure
  from image names.
- Keep a standard-library runtime and JSON/CSV contracts for a small install and
  long-lived, inspectable data.
- Make source captures read-only; output a rename plan instead of applying it.
- Separate invalid input (exit 2) from a valid run with capture findings (exit
  1), so automation can distinguish repairable evidence from unusable input.
- Emit console, JSON, CSV, and HTML from the same domain result to prevent
  renderer drift.

## Dependency graph

```text
manifest contract + domain records
        |
        +--> physical shot compiler --> plan renderers --> plan CLI
        |
        +--> capture-log parser + real-file checks
                         |
                         +--> reconciliation --> report renderers --> CLI
                                                       |
                                                       +--> examples/gate/package
                                                                    |
                                                                    +--> CI/release
```

## Task list

### Phase 1: Foundation

- [ ] Task 1: Add package/build configuration and public domain records.
- [ ] Task 2: Parse and validate manifests, including `init` output.

### Checkpoint: valid model

- [ ] Focused tests pass and a generated manifest round-trips.

### Phase 2: Core vertical slices

- [ ] Task 3: Compile and render a complete shot plan.
- [ ] Task 4: Reconcile capture logs and real files with stable findings.
- [ ] Task 5: Connect CLI exits and end-to-end artifacts.

### Checkpoint: product loop

- [ ] Valid, one-leaf, missing-shot, and duplicate-shot flows work from CLI.

### Phase 3: Shipping surface

- [ ] Task 6: Add public examples, README, repair/input docs, license, security,
      contributing guide, changelog, and release notes.
- [ ] Task 7: Add the single acceptance gate, release asset builder, CI, and
      tagged-release workflow.
- [ ] Task 8: Review/simplify the final diff, run the full gate, and commit.

### Checkpoint: local release candidate

- [ ] Full gate passes from the canonical project directory.
- [ ] Built wheel and zipapp both run the real example after clean install.
- [ ] Worktree, authorship, and staged content are clean and intentional.

### Phase 4: Remote closure

- [ ] Task 9: Create public repository, push main, and verify CI.
- [ ] Task 10: Tag/release v0.1.0 with assets and verify remote clean install.
- [ ] Task 11: Verify public access/contributors/limits and send Gmail.

## Risks and mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Physical-sequence semantics are wrong | High | Encode one LTR model only; assert exact one-, two-, and multi-leaf sequences before renderers |
| Structured input is tedious | Medium | `init` generates repetitive leaves; example remains small and editable |
| Reconcile reports disagree across formats | Medium | Build one immutable result and test JSON/CSV/HTML against it |
| Package works only from source | High | Gate installs the built wheel in a fresh venv and invokes the console entry |
| GitHub/auth/network fails | High | Finish local release work first, preserve exact errors, use official CLI login only if required |
| Scope grows into OCR/workflow software | High | Enforce the explicit Not Doing list and documented limitations |

## Verification checkpoints

Each behavior task follows RED -> GREEN -> focused verification. The full gate
runs only after changes that affect it. Remote success is verified separately
for main CI, tag, Release, assets, public access, and downloaded artifacts.

