# Reviewed publication readiness

`openacr-validate --strict` answers a structural and completeness question. It
does not establish that anyone reviewed the accessibility evidence.

`publication-check` adds governance layers. It never certifies conformance and
never substitutes for a qualified accessibility reviewer.

## Layers

| Layer | Checks | Passing means |
| --- | --- | --- |
| Structural | JSON/YAML parse; pinned OpenACR schema and catalogue when dependencies are present; no draft marker | The file is structurally valid |
| Evidence integrity | Target is real; artifact digest reproduces; evidence references resolve; no stale claim; no pipeline conformance value; synthetic evidence excluded; unresolved conflicts have a decision; every Not Applicable claim has a rationale and is not merely project-asserted | The evidence chain is internally consistent |
| Assessment review | Every material claim is `reviewed` or reviewed as `insufficient-evidence`; reviewer and date are present; reviewer is human or an attributable record | A person examined each claim, even if the conclusion is that evidence is missing |
| Publication authorization | An approval is bound to the exact report digest and claim-register digest; approver is accountable; independent approval if required | Someone authorized this exact artifact |

`ready` is true only when every layer passes.

## Blockers

Blockers carry a layer and a stable code, for example:

- `draft-openacr`, `missing-openacr`, `invalid-openacr`;
- `invalid-target`, `digest-mismatch`, `missing-digest`;
- `stale-claim`, `unresolved-evidence`, `unreviewed-conflict`;
- `na-without-rationale`, `unreviewed-na-scope`, `synthetic-evidence`;
- `no-claims`, `unreviewed-claim`, `missing-reviewer`, `invalid-reviewer`;
- `missing-approval`, `invalid-approval`.

A blocker is an instruction to review, not an accessibility finding.

## Approval record

```json
{
  "decision": "approved",
  "approver": "Named accountable person",
  "approved_at": "2026-12-09",
  "report_evidence_digest": "<evidence.json evidence_digest>",
  "claims_digest": "<sha256 of the published claim register>",
  "independent": true,
  "scope": "Drupal Core 11.4.12, declared Default Admin configuration",
  "conditions": ["Revalidate if the target commit changes"],
  "synthetic": false
}
```

The approval is invalid if either digest differs. It also cannot authorize a
synthetic report as if it were real.

A hash shows that the approver bound a decision to specific bytes. It does **not**
prove identity, authority or the quality of the review. Those depend on the
review process and the named person.

## What is not required

- Every criterion does not need a dedicated automated test. Some criteria need
  manual evaluation, scope assessment or content review.
- A claim does not need a passing automated scan.
- A report does not need a numeric score or percentage.

## What readiness does not establish

- That the accessibility judgments are correct.
- That the product is WCAG conformant or legally compliant.
- That the reviewer was independent in law or procurement terms.
- That an artifact hash proves reviewer identity.

## Current status

The committed `reports/drupal-core-11.4.12` snapshot is expected to be **not
ready**:

- the OpenACR file is still a draft;
- the two imported-evidence claims are `unreviewed`;
- the Not Applicable scope decisions are project-asserted, not reviewed;
- there is no accountable approval record.

That is the intended conservative state. A ready result requires a named human
review and an approval bound to the exact report.

## Command

```sh
acr-evidence publication-check \
  --report-dir reports/drupal-core-11.4.12 \
  --approval reports/drupal-core-11.4.12/approval.json
```

The command exits non-zero when not ready. It writes JSON only when `--output`
is supplied.

## Tests

- `tests/test_publication.py`
- `tests/test_criterion_claims.py`
- `tests/test_claim_validation.py`
