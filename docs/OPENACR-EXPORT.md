# OpenACR export and human review

Each target report can export a machine-readable **draft** OpenACR YAML file.
The file is validated against the Civicactions/GSA OpenACR 0.1.0 schema and the
pinned OpenACR 2.5 WCAG 2.2 + Revised Section 508 catalog.

It is a review skeleton, not an approved ACR.

## Pinned standard

Vendored under `src/acr_evidence/standards/openacr/`:

| Item | Value |
| --- | --- |
| Source | https://github.com/Civicactions/openacr (fork of GSA/openacr) |
| Ref | `ca-main` |
| Commit | `d6d18a93d8b043f7edfec13834f2d6b9557c5dbd` |
| Schema | `openacr-0.1.0.json` |
| Catalog | `2.5-edition-wcag-2.2-508-en.yaml` |
| License | CC0/public domain; W3C data under the W3C license (see vendored `LICENSE.md`) |

Update the vendored files only from a new pinned commit and record the change in
the vendored README.

## Commands

Requires the `openacr` extra (`jsonschema` plus PyYAML):

```sh
python3 -m pip install -e '.[openacr]'

# Export one target
acr-evidence openacr-export \
  --analysis reports/drupal-core-11.4.12/evidence.json \
  --output reports/drupal-core-11.4.12

# Validate an edited file
acr-evidence openacr-validate --file reports/drupal-core-11.4.12/openacr.yaml

# Validate a reviewed, non-draft file
acr-evidence openacr-validate --file reports/drupal-core-11.4.12/openacr.yaml --strict
```

`acr-evidence report` and `acr-evidence multi` run the export automatically and
write:

- `openacr.yaml`
- `openacr-validation.json`

The report page links both files and the ACR narrative
(`acr.html`/`acr.md`). The narrative and YAML use draft issue-queue values:
the draft applies the declared Drupal surface assessment and known-barrier
register: reported issues are not conformance findings, so non-`Not Applicable`
adherence values are left unset. Documented feature absence is Not Applicable. Electronic
Documents and Software are Not Applicable from documented product scope.

## What the draft contains

- A title marked **DRAFT**.
- Evidence scope note: active/review-relevant issues only (Active, Needs review,
  Needs work, RTBC, Patch); fixed and closed issues are excluded. Some active
  issues are metadata-only inventory records.
- Product name/version/description from the target.
- A placeholder author:
  - name: `Unassigned reviewer (draft)`
  - email: `reviewer@example.invalid`
- Report and last-modified dates from the evidence artifact.
- Draft notes, honest evaluation methods, legal disclaimer, repository and
  feedback links.
- The pinned catalog name.
- All seven catalog chapters and all **182** catalog criteria, in catalog order.
- Chapter-level draft notes linking the evidence report.
- Four Section 508 component names on each WCAG criterion;
- no inferred `supports` or `partially-supports` values from issue presence or
  absence;
- `not-applicable` on Electronic Documents/Software and the documented media
  criteria (1.2.1/1.2.3/1.2.4/1.2.5);
- no `does-not-support` without explicit broad-failure evidence;
- no `not-evaluated` values.
- Extension fields `draft`, `target` and `standard_source` for provenance. The
  0.1.0 schema permits additional properties; the official editor may ignore
  them.

No adherence value is assigned from an issue tag. The criterion-evidence ledger
records reported barriers, candidate mappings, release applicability and
verification gaps; it does not make a conformance decision. Web/Authoring
components remain unset in the draft, and `component_scope` marks Web and
Authoring Tool `unassessed`. `not-evaluated` remains restricted to AAA in this
catalog. A human must complete the assessment and supply any formal
adherence value.

## Validation

`openacr-validation.json` records:

- JSON Schema validation (`jsonschema`, draft-07).
- Catalog validation: chapter IDs, criterion numbers, component definitions,
  component support per criterion, adherence terms.
- Completeness: every catalog criterion is present.
- Policy: `not-evaluated` is rejected for Level A/AA.
- For `--strict`: `draft: false`, a real reviewer name/email, and populated
  components/adherence for every non-disabled criterion.

A valid draft result means **the document structure is valid**, not that any
accessibility claim is true. `--strict` is a structural and completeness check;
it is not independent accessibility approval. Reviewed publication readiness is
a separate check (`acr-evidence publication-check`) with evidence-integrity,
assessment-review and authorization layers. See
[`PUBLICATION-READINESS.md`](PUBLICATION-READINESS.md).

On 2026-11-07 all five target drafts were checked with the official
`@civicactions/openacr` 0.3.11 CLI using the vendored catalog; each returned
`Valid!`. After the 2026-11-12 regeneration they were rechecked with the
repository's vendored schema/catalog validator; all five returned valid. On
2026-12-11 they were also checked directly with the GSA repository
(`GSA/openacr` at `86f890a`, package `@openacr/openacr` 0.3.8) and all five
returned `Valid!`.

That is a structural/schema/catalog check, not an accessibility review. The GSA
schema, catalogue and CLI are the format authority; the ACR Editor is a
downstream authoring UI, not a format requirement.

## Optional editor compatibility (not a format check)

The hosted [GSA ACR Editor](https://acreditor.section508.gov/) is version 1.0
(published April 2024). Its catalog selector offers:

- VPAT 2.4 508: Revised Section 508 Edition (WCAG 2.0);
- VPAT 2.4 508 + WCAG: Revised Section 508 Edition (WCAG 2.1);
- VPAT 2.4 WCAG: WCAG 2.1.

It has no WCAG 2.2 / catalog 2.5 option. Importing
`reports/drupal-core-11.4.12/openacr.yaml` (catalog
`2.5-edition-wcag-2.2-508-en`) produced:

> Import OpenACR is invalid. ... criteria '2.4.11' is not included in 'Table 2:
> Success Criteria, Level AA' ... criteria '3.3.8' is not included ...

The rejection is the expected consequence of a catalog mismatch, not a defect in
this draft. The same file is valid against the pinned catalog and the official
`@civicactions/openacr` 0.3.11 CLI:

```text
reports/drupal-core-10.6.21: Valid!
reports/drupal-core-11.4.12: Valid!
reports/drupal-core-12.0.0-alpha1: Valid!
reports/drupal-core-12.0.0-beta2: Valid!
reports/drupal-core-main: Valid!
```

### What not to do

Do not downgrade the report to the 2.1 catalog, remove 2.2 criteria, or claim a
2.1 export as the 2.2 assessment. That would change the declared standard.

### Smallest useful upstream improvement

Add the catalog 2.5 edition (WCAG 2.2, with Section 508) to the hosted editor's
catalog selector, including the new 2.2 criteria and the changed 4.1.1 removal.
Until then, editor round-trip is unavailable, but **the format is not blocked**:
the GSA schema/catalogue and CLI accept all five drafts. Do not treat an editor
UI limitation as a publication-readiness failure.

### Reproducing the check

1. Open <https://acreditor.section508.gov/>.
2. Choose **Open report** and select a draft `openacr.yaml`.
3. Read the catalog list under **Select report type and catalog**.
4. For a supported catalog, an import reports `OpenACR "<name>" loaded`.

No report content was uploaded to a server by this check; the editor stores
report data in the browser. Do not enter private evidence into the hosted editor.

## Human review workflow

1. Open the target report and its `openacr.yaml`.
2. Replace the placeholder author with an accountable reviewer and contact.
3. Review the report’s issue evidence and verification gaps for each criterion.
4. Confirm the applicable components and the proposed issue-queue results. The
   draft lists `web`, `electronic-docs`, `software` and `authoring-tool`; remove a
   component only with a scope rationale.
5. Set `adherence.level` only from the catalog terms:
   `supports`, `partially-supports`, `does-not-support`, `not-applicable`, or
   `not-evaluated` for AAA only.
6. Add remarks under `adherence.notes` explaining the evidence and gaps.
7. Set `draft: false` only after review.
8. Run `acr-evidence openacr-validate --file openacr.yaml`, then `--strict`.
9. Submit the reviewed YAML and report for independent approval. The
   [OpenACR editor](https://acreditor.section508.gov/) can be used for authoring
   its supported VPAT 2.4 / WCAG 2.1 catalogs, but it cannot import this WCAG 2.2
   draft (see "Editor compatibility" above).

A reviewer must not treat a populated file as approved merely because it
validates. Validation checks structure, not truthfulness or test coverage.

## Deliberately not done

- Round-trip import/edit/export of a **WCAG 2.2** draft in the hosted ACR
  Editor is blocked upstream: the editor's newest catalog is VPAT 2.4 / WCAG 2.1.
  The 2.2 drafts validate with the official CLI but are rejected on editor import.
- No WCAG conformance values are generated automatically.
- No hardware/software/FPC scope decisions are made automatically.
- The EU catalog is not included; the pinned catalog is WCAG 2.2 + Section 508.
- The hosted GSA ACR Editor (v1.0, published April 2024) supports only VPAT 2.4
  WCAG 2.0 and 2.1 catalogs. This was verified on 2026-12-10; see below.
  The Civicactions/GSA CLI validates all five drafts, but that is a different
  compatibility surface.
- ATAG 2.0 is not serialized into OpenACR WCAG chapters. See
  [`docs/ATAG-EVIDENCE.md`](ATAG-EVIDENCE.md); the OpenACR notes link to the ATAG
  report and the `authoring-tool` component is left for human review.
- Parent-linked contributed-project ACRs (Claro, Olivero, Drupal CMS, LocalGov)
  are future work.

## CI and publication

CI installs the `openacr` extra, regenerates each target report and compares the
committed `openacr.yaml`/`openacr-validation.json` byte-for-byte. The Pages
workflow publishes these files with the report. Publication remains a human
decision; the weekly workflow opens a review PR rather than auto-publishing.
