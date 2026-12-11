# 0005: Reviewed claims, bound evidence and selective revalidation

- **Status:** accepted, 2026-12-09
- **Context:** the evidence model separated applicability from conformance, but
  there was no record of a narrow behavioural claim, no review decision bound to
  a specific evidence revision, and no way to tell which reviewed conclusions a
  source change invalidates.

## Decision

1. **Claims extend the criterion ledger.** A claim records one narrow
   observation with a target, component, coverage and limitations. It never
   carries a conformance result.
2. **Evidence stance is explicit.** References declare `supports`, `challenges`,
   `informs`, `not-applicable` or `insufficient-evidence`.
3. **Review is a separate decision.** It names a human reviewer or attributable
   record, date, rationale, limitations, outstanding questions and revalidation
   triggers. It is bound to the claim digest and the material digest of every
   cited evidence record.
4. **Revalidation is selective.** A material change to cited evidence marks only
   dependent claims `stale`. Formatting-only changes preserve the review.
   Unrelated changes never invalidate a review.
5. **External execution evidence is imported, not reimplemented.** The first
   adapter reads Drupal Core Lab's existing Playwright `results.json` (schema 2)
   and resolves target compatibility. It never sets `target_verified`.
6. **Publication readiness is a separate command and result.** `--strict` keeps
   its structural meaning. `publication-check` adds evidence integrity,
   assessment review and authorization layers.
7. **No universal schema.** The import contract is small and source-specific.
   The OpenACR schema and catalogue remain authoritative.

## Consequences

- The applicability enum and `evidence_digest` algorithm are unchanged.
- New public artifacts: `criterion-evidence.json` gains a `claim_register`;
  imported evidence is stored under `data/evidence-imports/`.
- A draft report is expected to fail `publication-check` until a human reviews
  the claims and approves the exact artifact.
- Existing reports gain an empty or populated claims section; no conformance
  value is added.
- A second AI model cannot satisfy the independent-review requirement.

## Alternatives rejected

- **A separate claims database.** It would duplicate target, criterion and
  issue references already in the ledger.
- **Reusing applicability overrides for claims.** Overrides describe an issue's
  release applicability, not a behavioural observation with coverage.
- **Invalidating the whole report on any source change.** It would discard
  unaffected reviews and encourage reviewers to stop recording decisions.
- **Executing mutations here.** Execution belongs in Core Lab and other testing
  environments.

## Tests

- `tests/test_criterion_claims.py`
- `tests/test_claim_validation.py`
- `tests/test_core_lab.py`
- `tests/test_fix_verification.py`
- `tests/test_publication.py`
- `tests/test_revalidation_pilot.py`

## Documentation

- `docs/CLAIMS-AND-REVIEW.md`
- `docs/REVALIDATION.md`
- `docs/PUBLICATION-READINESS.md`
- `docs/REPRODUCTION-EVIDENCE.md`
- `docs/CRITERION-EVIDENCE.md`
- `docs/PILOT-3619127.md`
- `docs/ATTRIBUTION.md`
