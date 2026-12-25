# Dependency-aware revalidation

A weekly snapshot must not invalidate every reviewed decision. Revalidation is
scoped to the claims whose cited evidence actually changed.

## What is compared

Every imported evidence record carries:

- `material_digest` — the fields that can change the meaning of the result;
- `content_digest` — the whole published record.

Every review decision binds the claim digest and the material digest of each
cited evidence record. Evaluation compares the current record with that binding.

| Change | Treatment |
| --- | --- |
| Unchanged source | Review is preserved |
| Formatting-only change | Review is preserved; the claim records a note |
| Material supporting-evidence change | Dependent claim becomes `stale` |
| Material challenging-evidence change | Dependent claim becomes `stale` |
| New contradictory observation | Targeted review is requested (`new-evidence-available`) |
| Temporary collection failure | Historical evidence is retained; no rewrite |
| Permanent source removal | Provenance remains; a missing reference makes the claim `stale` |
| New release | New target compatibility; the old review is not copied |
| Changed test method or scenario | New evidence; comparability is declared, not assumed |
| Changed standards mapping | Criterion claim needs targeted review |
| Unrelated issue or component change | Reviewed claims remain `reviewed` |

A generation timestamp never invalidates a review. Only claim content or material
evidence does.

## Formatting-only change

Some records declare `material_fields` when the producer knows which fields
carry meaning. A change to a field outside that list changes `content_digest`
but not `material_digest`, so the review survives.

Without `material_fields`, every non-volatile field is material. That is the
conservative default. Do not add the declaration to suppress a real change.

## New evidence

A claim may declare:

```json
"watch": {
  "issue_ids": ["drupal:3619127"],
  "criteria": ["3.3.3"]
}
```

If an imported record matches the watch and is not already cited, evaluation
sets `revalidation.required` and `reasons: ["new-evidence-available"]`. This
requests review; it does not decide whether the new evidence is stronger.

## Stale versus rejected

- `stale` means the review no longer matches the evidence. It says nothing about
  whether the claim is true.
- `rejected` is a reviewer verdict on the claim itself.
- `superseded` means a later decision replaces an earlier one.

A stale claim is not deleted. The prior decision remains as history.

## Historical decisions

`reviews/` is not rewritten. A decision record, its claim digest and its evidence
digests remain unchanged after revalidation. The current status is computed from
the comparison; it is not written back into the historical record.

The approved report is likewise kept in Git history. When an artifact changes,
the previous report remains the record of what was approved. The new report is a
new draft with a new digest.

## Limits

- A digest proves that bytes changed; it does not prove what the change means.
- An unchanged digest does not prove that the evidence is still available at the
  original URL.
- Revalidation cannot detect new evidence that no import has collected.
- Revalidation cannot decide whether a change is material to a human judgment.
  The reviewer does.

## Implementation

- `src/acr_evidence/criterion_claims.py` — digests, evaluation, stale states
- `src/acr_evidence/evidence.py` — material/content digests and evidence loading
- `tests/test_criterion_claims.py` — material, formatting and unrelated changes
- `tests/test_revalidation_pilot.py` — the #3619127 pilot with a synthetic review
