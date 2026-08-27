# RectoReady v0.1.0 tasks

## 1. Package foundation

- [ ] Add `pyproject.toml`, package metadata, entry point, and `.gitignore`.
- [ ] Add frozen domain records with version `0.1.0`.
- Acceptance: package imports and prints the exact version.
- Verify: focused version/import test.
- Files: `pyproject.toml`, `src/rectoready/__init__.py`, test file.

## 2. Manifest boundary and init

- [ ] Write failing tests for valid, unknown-key, duplicate-ID, bad-reference,
      empty-leaf, overwrite, and generated-manifest behavior.
- [ ] Implement strict manifest parsing and `init` output.
- Acceptance: valid inputs produce a model; every malformed example fails fast
  with a repair and no partial output.
- Verify: focused model/CLI tests.
- Dependencies: task 1.
- Files: model/CLI modules and focused tests.

## 3. Physical shot planning

- [ ] Write failing tests for one leaf, multiple leaves, and extra captures.
- [ ] Implement deterministic shot compilation and plan artifacts.
- Acceptance: exact surface order and stable shot IDs match the spec; repeated
  outputs are byte-identical.
- Verify: planner and renderer tests plus real CLI plan.
- Dependencies: task 2.
- Files: planner/renderer modules and focused tests.

## 4. Capture reconciliation

- [ ] Write failing tests for complete, missing, duplicate, unexpected,
      out-of-order, missing-file, empty-file, and path-escape cases.
- [ ] Implement two-column log parsing, real-file checks, findings, and rename
      targets.
- Acceptance: complete input exits 0; findings exit 1; unusable input exits 2.
- Verify: reconciliation unit/integration tests with real temporary files.
- Dependencies: tasks 2-3.
- Files: reconciliation/renderer/CLI modules and focused tests.

## 5. End-to-end examples

- [ ] Add a valid six-leaf example with an extra foldout capture.
- [ ] Add one-leaf boundary and missing/duplicate failure logs.
- [ ] Verify JSON, CSV, HTML, console repairs, and source immutability.
- Acceptance: committed inputs exercise success, boundary, and two independent
  failure paths in under 60 seconds.
- Verify: CLI integration tests and direct commands.
- Dependencies: task 4.
- Files: `examples/`, integration tests.

## 6. Documentation and public repository surface

- [ ] Add README problem/audience/install/quick start/I-O/limits/troubleshooting.
- [ ] Add input/repair docs, Chinese quick start, MIT license, contributing,
      security, changelog, and release notes.
- Acceptance: primary commands are executable and limitations are prominent.
- Verify: gate executes installed variants of README commands.
- Dependencies: task 5.
- Files: README and focused public docs.

## 7. Local release gate and automation

- [ ] Add `scripts/check.py` as the only complete acceptance command.
- [ ] Add deterministic zipapp/examples ZIP builder.
- [ ] Add CI that invokes the same gate and tagged-release asset upload.
- Acceptance: format/lint/types/tests >=90% branch coverage, examples, build,
  clean wheel install, installed CLI, README commands, and zipapp all pass.
- Verify: `uv run --no-sync python scripts/check.py`.
- Dependencies: tasks 1-6.
- Files: scripts and workflows.

## 8. Review and local release candidate

- [ ] Review the complete diff for correctness, simplicity, secret absence,
      packaging contents, and contributor metadata.
- [ ] Fix substantive findings and rerun the complete gate.
- [ ] Copy/synchronize the exact repository to
      `D:\我的\GitHub\rectoready` and run the gate there.
- Acceptance: final diff is intentional, worktree clean, canonical directory
  passes the gate.
- Verify: diff review, git status/log/shortlog, full gate.
- Dependencies: tasks 1-7.

## 9. Public main and CI

- [ ] Verify official GitHub CLI authentication as `KanadeK`.
- [ ] Create public `KanadeK/rectoready`, push `main`, and verify CI success.
- Acceptance: unauthenticated repository URL resolves and default branch is the
  reviewed commit.
- Verify: GitHub API/CLI plus public URL read.
- Dependencies: task 8.

## 10. Tag, Release, and remote install

- [ ] Create annotated `v0.1.0` at the reviewed commit.
- [ ] Publish a non-draft/non-prerelease Release with wheel, sdist, zipapp, and
      examples ZIP.
- [ ] Download the remote wheel/zipapp into a fresh location, install/run the
      real example, and verify the public Release without login.
- Acceptance: all tag/Release/assets/install/run evidence points to one commit.
- Verify: remote refs/API, release download, clean venv, installed CLI.
- Dependencies: task 9.

## 11. Final notification

- [ ] Verify clean worktree, author/committer, contributors, current limits, and
      all twelve remote Definition of Done items.
- [ ] Send Gmail to `me` with value, links, install, shortest example, CI/gate/
      remote-install results, and known limits.
- Acceptance: Gmail connector returns a sent message ID after all evidence is
  complete.
- Verify: sent response plus final evidence report.
- Dependencies: task 10.

