# Criterion claims, evidence stance and review decisions

A **claim** is one narrow thing that has been established by evidence. It is not
a WCAG success-criterion decision.

> Focus moved to the URL alias field after the Inline Form Errors link was
> activated, in the tested Default Admin configuration and browser.

That is defensible. "Drupal supports focus management" is not.

## Where claims live

Claims are attached to the existing criterion-evidence ledger
(`criterion-evidence.json`). There is no second claims database.

- Source: `data/criterion-claims/<target-id>.json`
- Review decisions: `review_decisions` in the same file, or supplied separately
- Evidence: imported records under `data/evidence-imports/`
- Output: `criterion-evidence.json` → `claim_register`, plus `claims` on each
  criterion and component; the report renders them on the separate
  `claims.html` review appendix, not on `criteria.html`

The ledger continues to distinguish reported barriers, candidate mappings,
release applicability, automated coverage and unreviewed relationships.

## Claim fields

| Field | Meaning |
| --- | --- |
| `claim_id` | Stable identifier, never reused |
| `criterion` | WCAG criterion the observation informs, not a result |
| `assessment_target` | Exact target; a claim cannot describe two products |
| `component_scope` | `web`, `authoring-tool`, `electronic-docs` or `software` |
| `claim` | One observation, with its configuration and limits in the sentence |
| `scope` | Scenario, release, theme, profile, viewport, exclusions |
| `evidence_refs` | Evidence IDs plus a stance |
| `coverage` | Method, browsers, assistive technology, manual/automated |
| `limitations` | What the claim does not cover |
| `watch` | Issue IDs or criteria that should trigger review when new evidence appears |
| `review_status` | `unreviewed` until a decision is bound |
| `conformance_result` | Always `null`; validation rejects a pipeline value |

### Evidence stance

| Stance | Meaning |
| --- | --- |
| `supports` | The observation is consistent with the claim |
| `challenges` | The observation conflicts with the claim |
| `informs` | Relevant context, but does not settle the claim |
| `not-applicable` | The evidence covers a different target or condition |
| `insufficient-evidence` | The record shows that the needed evidence is absent |

Do not resolve a contradiction by discarding the inconvenient observation.
Check first whether the observations concern equivalent:

- software revisions, release lines or patches;
- browsers, assistive technologies or user preferences;
- themes, modules, profiles or configuration;
- user roles, content or interaction states;
- testing methods and assertions.

A Firefox failure is not cancelled by a Chromium pass. A manual
assistive-technology observation is not cancelled by a clean scanner run.

## Review decisions

A decision is a separate record:

```json
{
  "decision_id": "review-2026-12-09-001",
  "claim_id": "ife-sidebar-scenario-001",
  "decision": "reviewed",
  "reviewer": "Named human reviewer",
  "reviewed_at": "2026-12-09",
  "rationale": "The scenario, environment and limitations match the cited record.",
  "limitations": ["Imported, not executed by this project"],
  "outstanding_questions": ["Re-execute on the 11.4.12 tag"],
  "revalidation_triggers": ["new-contradictory-evidence", "browser-change"],
  "binding": {
    "claim_digest": "<sha256 of the claim content>",
    "evidence_digests": {"<evidence-id>": "<sha256 of material fields>"},
    "evidence_content_digests": {"<evidence-id>": "<sha256 of the whole record>"}
  }
}
```

Rules:

- The reviewer must be a named human or an attributable HTTPS review record.
  A model or assistant name is rejected.
- `reviewed_at` is an ISO date.
- The decision is bound to the claim content and every cited evidence record.
- `conformance_result` is forbidden in a decision.
- A decision may conclude `insufficient-evidence`; that is still a review.
- Review is not publication approval. See
  [`PUBLICATION-READINESS.md`](PUBLICATION-READINESS.md).

### States

| State | Meaning |
| --- | --- |
| `unreviewed` | No decision is bound |
| `under-review` | A reviewer is assigned; no verdict yet |
| `reviewed` | Bound decision, evidence unchanged |
| `rejected` | Reviewer rejected the claim |
| `contested` | Reviewer recorded a substantive disagreement |
| `stale` | The claim or material evidence changed after review |
| `superseded` | A later decision replaces this one |

`review_status` stays separate from evidence availability, evidence freshness,
applicability, test outcome, publication status and conformance result.

## Digest rules

- `claim_digest` covers claim identity, criterion, target, component, text,
  scope, evidence references, coverage, limitations and synthetic marker.
- It excludes `review_status`, `conformance_result` and the decision itself, so
  recording a decision does not rewrite the claim.
- `material_digest` covers the evidence fields that can change meaning.
- `content_digest` covers the whole published record.
- A record may declare `material_fields` when presentation-only fields are
  known. Without that declaration, every non-volatile field is material.

## Review packet

A packet turns a claim register into a review request without recording a
decision:

```sh
acr-evidence review-packet \
  --analysis reports/drupal-core-11.4.12/evidence.json \
  --output data/review-requests/drupal-core-11.4.12/3619127
```

It writes:

- `review-packet.json` — claims, evidence summaries, compatibility, digests and
  reviewer questions;
- `review-packet.md` — a human-readable request;
- `decision-template.json` — a deliberately invalid template with every
  reviewer, date, rationale and decision field left to fill in.

The template's binding digests are already computed. Do not change them unless
the claim or evidence actually changed.

## Commands

```sh
# Validate citations, declared numbers and quotations
acr-evidence evidence-check \
  --analysis reports/drupal-core-11.4.12/evidence.json

# Build the Core Lab import from a curated manifest
acr-evidence evidence-import \
  --input data/evidence-imports/core-lab/3619127.json \
  --targets config/drupal-core-targets.json \
  --source-root /path/to/drupal-core-lab \
  --output data/evidence-imports/core-lab/import.json
```

`evidence-check` exits non-zero on a citation problem. A stale review is
reported but does not fail the command; publication readiness treats it as a
blocker.

## Boundaries

- A supporting observation is not a complete criterion result.
- A claim with no challenge is not proof that no barrier exists elsewhere.
- Coverage limits stay in the claim.
- No automated process may promote a claim to `Supports`.
- A second model agreeing with the first is not independent verification.
