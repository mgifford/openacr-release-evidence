# Implementation report: traceable claims, executed evidence and revalidation

**Date:** 2026-12-09
**Scope:** Phase 1–5 of the requested sequence, with Phase 6–7 prepared as design
notes only. This is not a conformance report.

## Repositories and revisions reviewed

| Repository | Revision | Notes |
| --- | --- | --- |
| `mgifford/openacr-release-evidence` | `e2023ac52d3c58fba65ee509796d1b81005d98dc` | Working tree also contained a concurrent weekly-snapshot regeneration |
| `dcgoodwin2112/research-archive-template` | `540083ad27bf6714876650100b4e146f596f823e` | MIT, Copyright (c) 2026 Dan Goodwin |
| `mgifford/drupal-core-lab` | `528734178bdd528f4ea6acb40e3f46918219872d` | Sparse checkout of issue 3619127 |
| `CivicActions/drupal-ai-sprint-kit` | none | Private; not accessed |
| GSA/CivicActions OpenACR | pinned `d6d18a9` | Vendored schema/catalogue, unchanged |

The capability comparison is in `docs/CAPABILITY-COMPARISON.md`. The attribution
record is in `docs/ATTRIBUTION.md` and `NOTICE`.

## Attribution and licensing

- Research Archive is MIT at the exact revision above. Copyright notice
  preserved in the attribution record.
- The adaptation is methodological. No Research Archive source file, schema or
  prose was copied.
- The private Sprint Kit was not accessed and none of its material is present.
- Core Lab, WCAG Spine, OpenACR and ATAG remain third-party material with their
  own terms; see `NOTICE`.
- No endorsement by CivicActions, GSA, Drupal or Dan Goodwin is implied.

## Current roadmap phase

- Phase 1 (review, terminology, attribution): complete.
- Phase 2 (target-specific evidence import): complete for one Core Lab case; the
  imported result is not target-verified.
- Phase 3 (review and revalidation): engine and tests complete; real human
  review not available.
- Phase 4 (evidence-integrity validation): complete; official editor round-trip
  remains unverified.
- Phase 5 (end-to-end pilot): workflow executed; no approved report and no
  target-specific execution.
- Phase 6–7 (broader interoperability, reciprocal learning): documented
  opportunities and an unpublished collaboration note.

## Existing infrastructure reused

- The criterion-evidence ledger, target model and applicability classifier.
- `evidence_digest`/`manifest_digest` and the existing report generator.
- The weekly collection cache and PR-based publication.
- The OpenACR schema/catalogue validation path.
- Core Lab's existing Playwright `results.json` (schema 2) and `status.json`.

No second claims database, scanner, mutation engine, browser framework or AI
evaluation platform was added.

## Changes implemented

### Fix inclusion versus behavioural verification

`confirmed-fixed` keeps its machine meaning. Each finding now carries:

- `public_label`: "Fix code included — behavioural correction not verified";
- `verification.code_inclusion`: `included`, `not-included`, `not-identified`;
- `verification.behavioural`: `not-verified`, `reproduced`,
  `observed-not-reproduced`;
- `verification.regression_sensitivity`: `not-recorded`;
- `verification.installation`: `enabled`, `feature-not-enabled`, `not-assessed`.

The classifier handles a reproduced barrier overriding commit inclusion, a
reverted fix, a partial fix, a superseding implementation, multiple fixes and a
fix whose module is not enabled in the declared installation. No applicability
enum or digest algorithm changed.

### Claims, stances and review

- Claims extend the criterion ledger; `conformance_result` is always `null`.
- Evidence stances: `supports`, `challenges`, `informs`, `not-applicable`,
  `insufficient-evidence`.
- Review decisions are bound to the claim digest and the material digest of each
  cited record. A model name is rejected as a reviewer.
- States: `unreviewed`, `under-review`, `reviewed`, `rejected`, `contested`,
  `stale`, `superseded`.

### Review request

- `acr-evidence review-packet` writes a deterministic request with claims,
  evidence summaries, target compatibility, digests and reviewer questions.
- It also writes a deliberately invalid decision template; no reviewer is named
  and nothing becomes `reviewed`.
- The #3619127 packet is committed at
  `data/review-requests/drupal-core-11.4.12/3619127/`.

### Revalidation

- Material change to cited evidence → dependent claim `stale`.
- Formatting-only change → review preserved.
- Unrelated change → review preserved.
- New watched evidence → targeted review request.
- Historical decisions are never rewritten.

### Core Lab import

- Curated manifest `data/evidence-imports/core-lab/3619127.json`.
- Deterministic import `data/evidence-imports/core-lab/import.json` (10.6 KB).
- Source revision, artifact SHA-256, tested commit, patch stack, profile, theme,
  modules, browser, viewport, scenario, observed state, axe totals, regression
  report and limitations are preserved.
- No screenshots, traces or raw issue content are copied.
- Target compatibility: `directly-applicable`, `applicable-with-limitations`,
  `requires-revalidation`, `contextual-only`, `inapplicable`,
  `insufficiently-documented`.
- `target_verified` is never set by the adapter.

### Citation and numeric validation

- Declared counts are recomputed from structured findings.
- Material numbers must be declared; versions, criteria, commits and dimensions
  are structural.
- Quotations must appear in the cited record.
- Inapplicable support and synthetic evidence in a real claim are rejected.
- AI criterion-summary numbers must match the web/authoring group they name.

### Publication readiness

Four separate layers: structural, evidence integrity, assessment review and
publication authorization. Not Applicable scope claims need a rationale and are
blocked while project-asserted. An approval is bound to the report and claim
register digests. This is separate from `openacr-validate --strict`.

## Target applicability results for #3619127

| Target | Classification | Why |
| --- | --- | --- |
| 10.6.21 | `inapplicable` | Default Admin not enabled |
| 11.4.12 | `requires-revalidation` | Different release line and commit |
| 12.0.0-alpha1 | `inapplicable` | Claro is the declared admin theme |
| 12.0.0-beta2 | `requires-revalidation` | Same line, different commit |
| main | `requires-revalidation` | Same line, newer head, issue open |

All carry `target_applicability: not-established` and `target_verified: false`.

## Behavioural verification

The imported record observed, on the tested 12.0-dev configuration:

- before: sidebar closed, field not in viewport, not focused (mouse and keyboard);
- after: sidebar open, field in viewport, focused (mouse and keyboard);
- saved sidebar preference unchanged;
- axe 0 before and after;
- virtual screen reader only; no real VoiceOver/NVDA.

This supports the narrow scenario claim. It does not establish 11.4.12 behaviour.

## Regression-test sensitivity

Core Lab reports:

- PHPUnit failed before the change (visibility assertion, 10 assertions) and
  passed after (13 assertions);
- a reverse mutation (restoring the persisting `showSidebar()` call) failed the
  `localStorage` assertion.

These are reported-by-source results. OpenACR Release Evidence did not execute
them and does not derive a criterion result.

## Criterion assessment changes

Two claims are attached to criterion 3.3.3 for the authoring-tool component.
Both are `unreviewed`; one is supported by the imported observation, one records
insufficient evidence for the target. The ledger still reports 0 formal
conformance results and 0 reviewed criteria.

## Supporting and challenging evidence

The real record contains a controlled before/after pair and a reported mutation.
The pilot keeps a target-compatibility limitation alongside the supporting
observation. No conflicting observation from a second environment is recorded
yet; that remains a gap.

## Review and revalidation results

No authorized human reviewer was available, so no real decision exists. A
synthetic test fixture demonstrates:

- a bound review is `reviewed`;
- a material change makes only the dependent claim `stale`;
- the historical decision bytes are unchanged;
- an unrelated claim remains `reviewed`;
- the claim register digest is stable for unchanged inputs.

## Report validation results

- 274 tests run with the `openacr` extra; 0 skipped, 0 failures.
- `python3 -m compileall -q src` passed.
- `evidence-check` on the real report: OK, 2 claims, 0 citation problems.
- `publication-check`: not ready, with draft OpenACR, unreviewed claims,
  unreviewed N/A scope and no approval.
- Report rebuild for 11.4.12 into a scratch directory matched all committed
  artifact files byte-for-byte.
- Chromium/Playwright at 320 px: no horizontal scrolling on index, criteria and
  sources pages.
- axe-core (WCAG 2.0–2.2 A/AA): 0 violations (25/22/28 passes; 0 incomplete).
- Skip link focused on first Tab; Enter moved to `#main`.
- `criteria.html` has zero `<script>` elements; one `<h1>`; no duplicate IDs.
- Claims and review state are rendered on a separate `claims.html` review
  appendix, not on the default criteria page.

## Official OpenACR compatibility findings

- The official schema and catalogue are unchanged and remain authoritative.
- `--strict` keeps its structural/completeness meaning.
- No adherence value was added for A/AA; unassessed criteria remain unset.
- All five drafts validate against the pinned schema/catalog and the official
  `@civicactions/openacr` 0.3.11 CLI (`Valid!`).
- The GSA repository CLI (`GSA/openacr` at `86f890a`) independently validates
  all five drafts.
- The hosted GSA ACR Editor v1.0 supports only VPAT 2.4 WCAG 2.0/2.1 catalogs.
  It cannot import a valid WCAG 2.2 draft, but that is an optional authoring-UI
  limitation, not a format failure. Do not downgrade the assessment to 2.1.

## Known failures and execution blockers

- No authorized human review of the two claims.
- No target-specific execution on 11.4.12.
- The tested Core Lab stack is not the current MR head; the issue is still Needs
  review.
- No real screen-reader pass.
- No approval record, so publication is blocked by design.
- The working tree contained concurrent weekly-snapshot changes that are not part
  of this implementation.
- The hosted editor's own 2.1 round-trip was not completed; only the catalog
  surface and the 2.2 rejection were verified.

## Unexecuted checks

- Editor 2.1 import/export round-trip.
- Official ACR Editor round-trip.
- Live Drupal/GitLab calls and `drupalorg-cli` checks.
- Real assistive-technology session or Windows forced-colors.
- Observatory, Open Scans, USWDS and DKAN integrations.

## Deliberately omitted

- Mutation execution (belongs in Core Lab).
- A scanner or browser-testing framework.
- A universal evidence schema.
- Multiple import adapters before the first proves value.
- Automatic approval or model confidence as review.
- A DKAN ACR without a declared target and evidence.

## Decisions requiring human approval

- The two #3619127 claims and their criterion mapping.
- The Not Applicable scope decisions and their project-asserted status.
- Publication of the imported Core Lab record and its attribution.
- Any external contribution or public collaboration text.
- Wording of the private collaboration note before sharing.

## Potential upstream contributions

- Research Archive: release-specific provenance, accessibility claim examples,
  dependency-aware revalidation and evidence-integrity fixtures.
- Core Lab: a small stable evidence index pointing at the chosen result, patch
  stack, coverage and limitations.
- Sprint Kit: accessibility regression and invariant examples, only with
  permission.
- OpenACR upstream: draft/reviewed/approved separation, evidence references and
  revalidation conventions.
- DKAN: a future explicit assessment target and behavioural scenarios.

## Collaboration document

Private and gitignored:
`private-evidence/collaboration/dan-goodwin-openacr-release-evidence-collaboration.md`.

It is a working note for Mike and Dan, not an agreement and not for publication.
