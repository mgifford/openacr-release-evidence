# Session learnings

Date: 2026-11-12

This is a durable record of decisions, corrections and process lessons from the
session that added the criterion-evidence, impact-data and human-impact layers.
It is context for maintainers, not a replacement for `AGENTS.md`, `TODO.md` or
the current code.

## Durable product decisions

1. **The issue queue is a known-barrier register, not a conformance result.**
   A tagged issue is reported evidence; it does not prove reproduction or a
   criterion-level outcome.
2. **Surface assessment policy is explicit, but it does not grade the queue.**
   `config/surface-assessments.json` records the project-asserted Web/Authoring
   assessment. A reported issue is a potential barrier, not a conformance
   result. Documented feature absence may be Not Applicable; Does Not Support
   requires explicit broad-failure evidence. Every other criterion remains Not
   Evaluated until a reviewer records reviewed evidence.
3. **Neither presence nor absence of reports decides support.** An empty issue
   queue is not evidence that a criterion is met, and an unreproduced report is
   not evidence that it is not met. OpenACR adherence values are left unset for
   human review rather than inferred from the queue.
4. **N/A needs a factual basis.**
   Electronic Documents/Software and 1.2.1/1.2.3/1.2.4/1.2.5/1.4.2 are excluded
   for documented feature/product absence, not because no issue was tagged.
5. **N/A rationale belongs once in the introduction and audit table**, not
   repeated in every criterion row. Criterion-specific media explanations remain
   with their rows.
6. **Every WCAG 2.2 criterion needs a user-impact description.**
   The impact dataset has 86 active records plus historical 4.1.1. Generic
   descriptions are independent of Drupal issues and release evidence.
7. **Imported mappings remain provisional.**
   Section 508 covers 36/86 criteria. EN 301 549 relationships are pending. A
   missing crosswalk is not evidence of no impact.
8. **Global statistics are context, not Drupal estimates.**
   WHO figures are overlapping populations with definitions and limitations.
   Never multiply them by installations, page loads or users.
9. **Automated coverage is partial evaluation.**
   Axe/ACT mappings show where checks are possible; `result: not-recorded` is not
   a pass. 1.3.2 has no ACT/axe mapping. Guidepup is a separate behavioral method,
   not an assumed result.
10. **External Core Lab evidence is not target verification.**
    A reproduction on a pinned lab commit does not prove the selected release.
11. **OpenACR and the ACR remain drafts.**
    No user-impact mapping, issue tag or automated result becomes a formal
    conformance decision automatically.
12. **The report stays static and JavaScript-free.**
    Native anchors, `<details>` and generated navigation are used instead of
    SkipTo or client-side components.

## Corrections made during the session

- The initial evidence/conformance separation overcorrected: every criterion
  became Not Evaluated. A later surface-assessment policy tried to make the
  report more useful by turning known issues into Partially Supports and empty
  assessed surfaces into Supports. That was not supportable either: an
  unreproduced report is not a conformance finding, and an empty queue is not
  positive evidence. The policy now leaves both at Not Evaluated.
- A known issue is a potential barrier, not **Partially Supports**. Supports
  means the criterion is met, not that no barrier is known.
- “No active issue” is not Supports. It is Not Evaluated unless a reviewer
  records positive evidence.
- `Partially Supports` must never be inferred from a tag or an active issue
  report without reviewed evidence.
- 1.3.2 is not covered by axe/ACT; its Support result rests on the assessment, not
  automation.
- 1.4.2 belongs with the native-media N/A scope.
- 4.1.1 is historical in WCAG 2.2 and must not appear as active.
- The non-WCAG chapter labels needed full names; raw IDs were unhelpful.
- Component-wide N/A text was duplicated in every row and was consolidated.
- External reproduction evidence was initially at risk of being read as target
  verification; it is now explicitly `target_verified: false`.
- Report regeneration must happen after code changes; CI caught stale ACR/ATAG
  artifacts. Always regenerate all target reports and compare.
- Branch work must start from the latest `main` and check open PRs first; several
  conflicts came from regenerated report files.
- OpenACR `not-evaluated` is rejected for A/AA; use unset/omitted adherence where
  appropriate and keep documented N/A values.
- A schema-valid OpenACR file can still be incomplete; validation is not review.

## Process lessons

- Read `AGENTS.md`, `ACCESSIBILITY.md`, current code and open PRs before editing.
- Keep generated evidence and generic impact data separate.
- Preserve issue IDs, source URLs and release applicability.
- Use deterministic checked-in data and offline generation.
- Run tests, regenerate reports, validate OpenACR, run axe/reflow and compare
  artifacts before opening a PR.
- Do not add a client-side dependency for navigation that native HTML can provide.
- Record uncertainty in data and report wording; do not smooth it away.
- Update `TODO.md` when work is deferred rather than implying completion.

## Still open

See [`TODO.md`](../TODO.md), especially:

- human review of all 86 impact descriptions;
- remaining Section 508 and EN 301 549 crosswalks;
- target-specific reproduction;
- Drupal CMS and LocalGov pilots;
- AI provider evaluation and human judge;
- reconciliation of historical audit language.

## 2026-12-09 reflection

The November work delivered the report split, issue grouping, component history,
WCAG pictograms and changed-path provenance. The following lessons are worth
keeping.

### Correctness

- **A queue-derived result is not a conformance result.** The project briefly
  produced `Supports` from an empty assessed surface and `Partially Supports`
  from an active report. Both were removed. Every non-`Not Applicable` criterion
  must remain `Not Evaluated` until a reviewer records reviewed evidence.
- **Component movement is scope evidence.** Removing Claro or Olivero does not
  fix their issues; adopting Gin or Claro code does not inherit predecessor
  issues. The report now states this beside the component history.
- **Changed paths are strong but not sufficient.** They identify code that
  changed, not whether a barrier exists in a release. Test-only paths
  over-attributed issues to every module a test touched; they are now excluded
  from association while remaining in the public path audit.
- **Weak signals must stay labelled.** Tracker components are a separate
  vocabulary; title and description mentions are candidates, not verified code.

### Reproducibility

- **Generated reports must rebuild without local, ignored artifacts.** The first
  provenance PR failed CI because the report read a local
  `issue-provenance.json` that the clean rebuild did not have. The generator now
  falls back to the committed target artifact. Any new report input needs the
  same test.
- **Generated data must be wired into the scheduled workflow.** Weekly snapshots
  regenerated reports but not changed-path provenance, leaving the artifact
  stale. The weekly workflow now runs `issue-provenance` before `multi`.
- **Hardcoded snapshot counts drift.** README counts were several weekly runs
  behind. The generated report is authoritative; update or remove manual counts
  whenever the collection changes.

### Accessibility and presentation

- **Automated checks are necessary, not sufficient.** axe-core returned 0
  violations, but manual screen-reader, Windows forced-colors and representative
  reader sessions remain outstanding.
- **Decorative SVG must be hidden.** The WCAG pictograms are `aria-hidden` and
  `focusable="false"` beside visible criterion text. The external `<use>`
  fallback is text-only and was not tested in Safari.
- **A jump list can be a keyboard burden.** Eighty component links before a
  table became 80 tab stops. A native `<details>` disclosure reduced that to one.
- **Validation should produce fixes, not only a report.** The Phase 6 tasks found
  a misleading summary link and the tab-stop problem; both were fixed in the
  same PR.

### Git and review

- **Base every PR on `main` or explicitly stack and retarget it.** Two PRs were
  merged into the feature branch because GitHub retained the original base after
  the parent merged. Follow-up PRs were needed to bring the work into `main`.
- **Check branch ancestry before cleanup.** Only delete remote branches whose
  tips are merged into `main`; unmerged branches may contain work not represented
  by a PR.
- **Keep generated artifacts in the same commit as their generator.** Splitting
  code and regenerated reports across PRs makes CI and review inconsistent.

## 2026-12-11 reflection: scope, format and publication gates

This session added reviewed-claim and revalidation machinery, then deliberately
narrowed its presentation back to the project's stated purpose. These are the
lessons to keep.

### Scope

- **This repository is an issue-queue snapshot plus release applicability, not a
  reproduction project.** Discovery and replication belong to Drupal Core Lab,
  the Observatory and Open Scans. The default report must read as "these issues
  are reported, and this is how they may affect this target."
- **A companion evidence appendix is not the product.** Reproduction evidence,
  narrow claims and review state belong on a separate review appendix
  (`claims.html`), not on the issue snapshot's criteria page. Keeping them in the
  same JSON is fine; presenting them as the assessment is not.
- **"Snapshot" does not mean the whole tracker.** It means the active,
  review-relevant Accessibility queue for a declared target, with inventory and
  detail limits stated.
- **Negative space matters.** The project cannot see unreported barriers; a
  missing issue is not support. Say that next to the report, not only in a
  policy document.

### Format versus publication

- **The GSA OpenACR schema, catalogue and CLI are the format authority.** The
  hosted ACR Editor is an optional authoring UI. A 2.2 document that the editor
  cannot import is still format-valid; do not downgrade the standard to satisfy a
  UI.
- **A valid draft is not a structural failure.** `publication-check` must separate
  format validity from governance. The `draft` marker belongs to publication
  authorization, not to the structural layer.
- **Not Applicable review is assessment review, not evidence integrity.** The N/A
  scope is a substantive product-scope claim. It should block approval, not
  imply a broken evidence chain.
- **`publication-check` is not the gate for a labelled draft snapshot.** The
  weekly PR merge is the publication review event for the snapshot;
  `publication-check` is the stricter gate for a reviewed ACR.
- **Aggregate counts need nouns.** "374 of 374 Not Applicable component claims"
  is criterion/component rows, not 374 separate review documents. Say
  "component rows" and the denominator so the number is not misread.

### Evidence and review

- **A claim is one narrow observation.** It never carries a conformance result.
  Supporting, challenging, informing, not-applicable and insufficient-evidence
  references stay separate.
- **Review is bound to bytes.** A decision binds the claim digest and the
  material digest of each cited record. A formatting-only change preserves the
  review; a material change marks only dependent claims stale.
- **A review packet is a request, not a decision.** Its decision template must be
  invalid until a named human fills it in. A second model is not an independent
  reviewer.
- **External evidence is never automatically target-verified.** Matching an issue
  number or release number is not compatibility. An exact commit match still
  needs a configured-installation and scenario check.
- **Reported regression sensitivity is not executed here.** Preserve the source
  status (`reported-by-source`), the actual assertion result and the limitation;
  do not turn it into criterion coverage.

### Git and tooling

- **Push the final commit before merging.** PR #58 merged at `0614d8d` before the
  readiness-layer commit `9f36fcc` was pushed; a follow-up PR #59 was needed.
  After a merge, check `git log origin/main` for the intended tip, not only the
  PR state.
- **Resolve generated HTML conflicts by inspection.** For the five `issues.html`
  conflicts, every block differed only by four expected verification rows. Verify
  that mechanically before choosing "ours"; never blanket-resolve generated
  reports.
- **PEP 668 environments need a venv.** `pip install -e '.[openacr]'` fails on
  Homebrew Python. Use `.venv`; do not use `--break-system-packages`.
- **Delete only branches merged into `main`.** Keep private, gitignored review
  notes out of Git; do not delete unknown remote branches merely because they
  look old.
- **Rebuild generated artifacts before declaring a report change complete.**
  Regenerate every target, run the test suite, and compare a scratch rebuild
  byte-for-byte.
