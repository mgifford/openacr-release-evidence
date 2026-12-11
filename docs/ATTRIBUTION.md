# Attribution and licensing

OpenACR Release Evidence is independently maintained by its contributors. This
page records methodological inspiration, the exact revisions reviewed, and what
was **not** reused. It does not imply endorsement by CivicActions, GSA, Drupal,
Dan Goodwin or any other project.

## Dan Goodwin's work

Dan Goodwin's Research Archive and his Drupal contribution methodology are the
main methodological inspiration for this work. Dan and Mike Gifford are
colleagues at CivicActions working on complementary approaches to open source
research, accessibility and AI-assisted software development. The projects
remain independently maintained.

### Research Archive

- Repository: <https://github.com/dcgoodwin2112/research-archive-template>
- Revision reviewed: `540083ad27bf6714876650100b4e146f596f823e`
  (retrieved 2026-12-09)
- Licence at that revision: MIT, `Copyright (c) 2026 Dan Goodwin`
- Files consulted: `README.md`, `METHOD.md`, `AGENTS.md`, `tools/points.py`,
  `tools/facts.py`, `tools/review.py`, `tools/recapture.py`,
  `tools/check_reports.py`, and the source/point/fact/question/conflict record
  documentation in `METHOD.md`. This was a methodological review, not a
  line-by-line audit of every tool.

What was adapted as an independent implementation:

- source identity and exact-reference discipline;
- a point between a source and a conclusion, with a quotation that can be
  checked against the saved copy;
- separating observations, verified points, conclusions and conflicts;
- independent checking by a different reader, never by the original author;
- re-running a source capture and marking only dependent points stale;
- report checks that require a number or quotation to come from the cited
  record, not from anywhere in the corpus;
- machine-readable record validation.

What was not copied: no Research Archive source file, schema or prose was copied
into this repository. The implementation here uses different types, field names
and storage. The adaptation is methodological.

### Drupal contribution methodology

The approach to executed behavioural evidence and regression-test sensitivity
was informed by Dan's related Drupal contribution work, including the idea that
a test is only credible when a controlled mutation makes it fail for the
intended reason. OpenACR Release Evidence does not execute mutations. It records
and references those experiments, which belong in Drupal Core Lab or another
testing project.

### Drupal AI Sprint Kit

- Repository: `CivicActions/drupal-ai-sprint-kit` (private)
- Revision reviewed: none. Access was not available for this work, and access
  would not by itself establish permission to republish.
- No code, prompt, reviewer configuration, client information or evaluation
  record from the Sprint Kit is present in this repository.

Only the public description in the project brief informed the capability
comparison. Any future adaptation requires explicit permission and an attributed
review of the exact material.

## Other projects

- **Drupal Core Lab** (`mgifford/drupal-core-lab`): source of executed
  Playwright evidence imported by `data/evidence-imports/core-lab/`. Its
  published artifacts remain its own work and are referenced, not relicensed.
  Revision `528734178bdd528f4ea6acb40e3f46918219872d` was used for the pilot.
- **WCAG Spine** (`mgifford/wcag-spine`): canonical source of the vendored ACT/
  axe coverage mapping. See `config/wcag-automation-coverage.json`.
- **OpenACR** (GSA and CivicActions): authoritative interchange format. The
  pinned schema and catalogue are vendored under
  `src/acr_evidence/standards/openacr/`; see `NOTICE`.
- **WAI ATAG Report Tool**: pinned ATAG criteria data under
  `src/acr_evidence/standards/atag/`; see `NOTICE`.

## Licence boundary

The repository's MIT licence applies to its source code and original
documentation. It does not relicense:

- Drupal.org issue text, comments or attachments;
- Drupal Core Lab evidence;
- W3C WCAG or ATAG material;
- the vendored OpenACR schema/catalogue.

## Authorship of existing functionality

Release applicability, commit containment, multi-target policy, surface
classification, the ATAG separation, the OpenACR draft export and the static
report were developed in OpenACR Release Evidence before this review. They are
not attributed to Dan Goodwin or to any other project.

## Potential reciprocal contributions

Candidate contributions back to the related projects are listed in
`docs/CAPABILITY-COMPARISON.md` and in the unpublished collaboration note. No
external issue, comment or pull request was created as part of this work.
