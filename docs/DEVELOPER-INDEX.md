# Developer evidence index

Each target report includes a static component index and per-issue developer
state. This is an index over collected evidence, not a severity ranking or a
remediation assignment.

## Component index

Findings are grouped by the component recorded on Drupal.org. For each component
the report shows:

- all issue IDs and links to their canonical anchors;
- likely-affected count;
- unknown applicability count;
- issues with merge requests;
- issues still needing target reproduction.

The component name is the tracker value. It is not a claim about the responsible
team or source file.

## Per-issue state

The issue index and issue records add:

- **Next action** — collect evidence, reproduce, review a merge request, verify a
  fix’s behaviour, or resolve applicability;
- **Verification** — needs target reproduction, external lab evidence, or an
  external reproduction that is still not target-verified.

These are derived from collected fields only. The report does not invent source
files, code ownership, severity or fix status.

## Example actions

| Evidence state | Next action |
|---|---|
| Metadata-only inventory | Collect comments, MRs and commit evidence |
| MR exists, fix not contained | Review merge request and reproduce |
| MR exists, fix contained | Verify fix behaviour on target |
| Likely affected, no MR | Reproduce on target |
| Unknown applicability | Resolve applicability and evidence |

## Boundaries

- A merge request is not proof of a fix.
- Commit inclusion is not behavioural verification.
- External Core Lab reproduction is not target verification.
- Missing evidence is not a failed test.
- The issue tracker remains the source of truth for ownership and priority.

## Claims, import and revalidation

| Module | Responsibility |
| --- | --- |
| `src/acr_evidence/criterion_claims.py` | Claim validation, evidence stances, review binding and stale evaluation |
| `src/acr_evidence/evidence.py` | Material/content digests and evidence loading |
| `src/acr_evidence/adapters/core_lab.py` | Read Core Lab `results.json` and resolve target compatibility |
| `src/acr_evidence/claim_validation.py` | Deterministic citation, quotation, count and applicability checks |
| `src/acr_evidence/publication.py` | Four-layer readiness check, separate from `--strict` |

Data:

- `data/evidence-imports/core-lab/` — curated manifest and deterministic import;
- `data/criterion-claims/<target-id>.json` — claims and review decisions;
- `reports/<target-id>/criterion-evidence.json` — ledger plus `claim_register`.

Commands:

- `acr-evidence evidence-import`
- `acr-evidence evidence-check`
- `acr-evidence publication-check`

Do not add a second claims store, a mutation runner or a general evidence
database. Extend these modules or add a small adapter.
