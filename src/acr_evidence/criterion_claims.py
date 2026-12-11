"""Narrowly scoped behavioural claims, review decisions and revalidation.

A claim records one thing that was observed, under a declared target and
coverage. It is not a success-criterion decision. Evidence references carry a
stance (supports, challenges, informs) so contradictory observations survive.

A review decision is a separate record bound to:

- the claim content digest, and
- the material digest of every evidence record the claim cites.

When material evidence changes, the review becomes ``stale``. A formatting-only
change preserves it. Unrelated evidence never invalidates a review.
"""
import re

from .evidence import (
    content_digest,
    load_json,
    material_digest,
    sha256_json,
)

SCHEMA_VERSION = "0.1.0"

STANCES = ("supports", "challenges", "informs", "not-applicable", "insufficient-evidence")
EVIDENCE_STATES = (
    "observed-support",
    "challenged",
    "conflicting-observations",
    "no-direct-observation",
    "insufficient-evidence",
)
REVIEW_STATUSES = (
    "unreviewed",
    "under-review",
    "reviewed",
    "rejected",
    "contested",
    "stale",
    "superseded",
)
REVIEW_DECISIONS = ("reviewed", "rejected", "contested", "insufficient-evidence")

# Reasons a reviewed claim may need re-examination. They describe evidence
# dependencies, not automatic invalidation.
REVALIDATION_TRIGGERS = (
    "source-description-change",
    "new-comment",
    "merge-request-head-change",
    "fix-applicability-change",
    "new-target-release",
    "dependency-change",
    "theme-change",
    "browser-change",
    "assistive-technology-change",
    "scanner-rules-change",
    "scenario-change",
    "standards-mapping-change",
    "new-contradictory-evidence",
    "scope-change",
)

CRITERION_RE = re.compile(r"^\d+\.\d+\.\d+$")
DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")
PLACEHOLDER_RE = re.compile(
    r"(TEMPLATE|SET-A-REAL|SET-EXACT|EXAMPLE|UNVERIFIED|TODO|CHANGEME|REPLACE-ME|TBD)",
    re.IGNORECASE,
)
MODEL_NAME_RE = re.compile(
    r"^(ai|a\.i\.|model|assistant|llm|gpt[\w.-]*|claude[\w.-]*|deepseek[\w.-]*|gemini[\w.-]*|copilot)$",
    re.IGNORECASE,
)
# Explicit conformance conclusions, not ordinary words such as "support".
CONFORMANCE_LANGUAGE_RE = re.compile(
    r"\b(?:conforms?|conformant|certified|fully\s+supports?|meets\s+wcag|"
    r"passed\s+the\s+criterion|wcag\s+compliant)\b",
    re.IGNORECASE,
)


class ClaimError(ValueError):
    pass


def claim_content(claim):
    """Fields that define the claim for review-binding purposes."""
    return {
        "claim_id": claim.get("claim_id"),
        "criterion": claim.get("criterion"),
        "assessment_target": claim.get("assessment_target"),
        "component_scope": claim.get("component_scope"),
        "surface": claim.get("surface"),
        "claim": claim.get("claim"),
        "scope": claim.get("scope"),
        "evidence_refs": [
            {
                "id": ref.get("id"),
                "stance": ref.get("stance"),
                "note": ref.get("note"),
            }
            for ref in claim.get("evidence_refs") or []
        ],
        "coverage": claim.get("coverage"),
        "limitations": claim.get("limitations") or [],
        "synthetic": bool(claim.get("synthetic")),
    }


def claim_digest(claim):
    return sha256_json(claim_content(claim))


def _require_string(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ClaimError(f"Missing required string: {field}")


def _require_list(value, field):
    if value is not None and not isinstance(value, list):
        raise ClaimError(f"{field} must be a list")
    return value or []


def _validate_target(claim, target):
    if target is not None:
        target_id = target.get("assessment_id") or target.get("id")
        if target_id and claim.get("assessment_target") != target_id:
            raise ClaimError(
                f"Claim {claim.get('claim_id')} targets {claim.get('assessment_target')!r}, "
                f"not {target_id!r}"
            )


def validate_claim(claim, target=None):
    if not isinstance(claim, dict):
        raise ClaimError("Claim must be an object")
    for field in ("claim_id", "criterion", "assessment_target", "component_scope", "claim"):
        _require_string(claim.get(field), field)
    if not CRITERION_RE.match(claim["criterion"]):
        raise ClaimError(f"Invalid criterion {claim['criterion']!r}")
    _validate_target(claim, target)
    status = claim.get("review_status") or "unreviewed"
    if status not in REVIEW_STATUSES:
        raise ClaimError(f"Invalid review status {status!r}")
    if claim.get("conformance_result") is not None:
        raise ClaimError(
            f"Claim {claim['claim_id']} carries a conformance result; a behavioural claim "
            "must not be promoted to a criterion decision by the pipeline"
        )
    if CONFORMANCE_LANGUAGE_RE.search(claim["claim"]):
        raise ClaimError(
            f"Claim {claim['claim_id']} uses conformance language; record a narrow observation "
            "and leave the criterion result to a reviewer"
        )
    refs = _require_list(claim.get("evidence_refs"), "evidence_refs")
    if not refs:
        raise ClaimError(f"Claim {claim['claim_id']} has no evidence references")
    seen = set()
    for ref in refs:
        if not isinstance(ref, dict):
            raise ClaimError(f"Claim {claim['claim_id']} has a malformed evidence reference")
        _require_string(ref.get("id"), "evidence_refs[].id")
        if ref.get("stance") not in STANCES:
            raise ClaimError(f"Invalid evidence stance {ref.get('stance')!r}")
        if ref["id"] in seen:
            raise ClaimError(f"Duplicate evidence reference {ref['id']} in {claim['claim_id']}")
        seen.add(ref["id"])
        if ref.get("note") is not None and not isinstance(ref["note"], str):
            raise ClaimError("Evidence reference note must be a string")
    _require_list(claim.get("limitations"), "limitations")
    if claim.get("synthetic") and target is not None and not target.get("synthetic"):
        raise ClaimError(
            f"Synthetic claim {claim['claim_id']} cannot describe a real assessment target"
        )
    return claim


def validate_decision(decision, claims_by_id=None):
    if not isinstance(decision, dict):
        raise ClaimError("Review decision must be an object")
    for field in ("decision_id", "claim_id", "reviewed_at", "rationale"):
        _require_string(decision.get(field), field)
    if decision.get("decision") not in REVIEW_DECISIONS:
        raise ClaimError(f"Invalid review decision {decision.get('decision')!r}")
    if not isinstance(decision.get("reviewed_at"), str) or not re.match(
        r"^\d{4}-\d{2}-\d{2}$", decision["reviewed_at"]
    ):
        raise ClaimError("reviewed_at must be an ISO date (YYYY-MM-DD)")
    reviewer = decision.get("reviewer")
    review_record = decision.get("review_record")
    if not reviewer and not (isinstance(review_record, str) and review_record.startswith("https://")):
        raise ClaimError(f"Decision {decision['decision_id']} has no accountable reviewer")
    if reviewer and MODEL_NAME_RE.match(str(reviewer).strip()):
        raise ClaimError("A model or assistant name cannot be an independent human reviewer")
    if reviewer and PLACEHOLDER_RE.search(str(reviewer)):
        raise ClaimError("Reviewer is a placeholder")
    if claims_by_id is not None and decision["claim_id"] not in claims_by_id:
        raise ClaimError(f"Decision references unknown claim {decision['claim_id']}")
    if decision.get("conformance_result") is not None:
        raise ClaimError("A review decision must not carry a conformance result")
    binding = decision.get("binding")
    if not isinstance(binding, dict):
        raise ClaimError(f"Decision {decision['decision_id']} is not bound to evidence")
    if not DIGEST_RE.match(str(binding.get("claim_digest") or "")):
        raise ClaimError("Decision has no valid claim digest")
    evidence_digests = binding.get("evidence_digests")
    if not isinstance(evidence_digests, dict) or not evidence_digests:
        raise ClaimError("Decision has no evidence digest binding")
    for identifier, value in evidence_digests.items():
        if not isinstance(identifier, str) or not DIGEST_RE.match(str(value)):
            raise ClaimError(f"Invalid evidence digest binding for {identifier!r}")
    if binding.get("evidence_content_digests") is not None and not isinstance(
        binding["evidence_content_digests"], dict
    ):
        raise ClaimError("evidence_content_digests must be an object")
    triggers = _require_list(decision.get("revalidation_triggers"), "revalidation_triggers")
    for trigger in triggers:
        if trigger not in REVALIDATION_TRIGGERS:
            raise ClaimError(f"Unknown revalidation trigger {trigger!r}")
    _require_list(decision.get("limitations"), "limitations")
    _require_list(decision.get("outstanding_questions"), "outstanding_questions")
    return decision


def validate_claims_document(document, evidence_by_id=None, target=None):
    if not isinstance(document, dict):
        raise ClaimError("Claims document must be an object")
    target_id = document.get("target_id")
    if not target_id:
        raise ClaimError("Claims document needs a target_id")
    if target is not None:
        expected = target.get("assessment_id") or target.get("id")
        if expected and target_id != expected:
            raise ClaimError(f"Claims document targets {target_id!r}, not {expected!r}")
    claims = document.get("claims")
    if not isinstance(claims, list):
        raise ClaimError("Claims document needs a claims list")
    seen = set()
    for claim in claims:
        validate_claim(claim, target)
        if claim["claim_id"] in seen:
            raise ClaimError(f"Duplicate claim identifier {claim['claim_id']}")
        seen.add(claim["claim_id"])
        if evidence_by_id is not None:
            missing = [
                ref["id"] for ref in claim["evidence_refs"]
                if ref["id"] not in evidence_by_id
            ]
            if missing:
                raise ClaimError(
                    f"Claim {claim['claim_id']} cites unknown evidence: {', '.join(missing)}"
                )
    decisions = document.get("review_decisions") or []
    if not isinstance(decisions, list):
        raise ClaimError("review_decisions must be a list")
    seen_decisions = set()
    for decision in decisions:
        validate_decision(decision, claims_by_id={item["claim_id"]: item for item in claims})
        if decision["decision_id"] in seen_decisions:
            raise ClaimError(f"Duplicate decision identifier {decision['decision_id']}")
        seen_decisions.add(decision["decision_id"])
    return document


def latest_decisions(decisions):
    """One decision per claim: the newest reviewed_at, then decision_id."""
    chosen = {}
    for decision in decisions or []:
        claim_id = decision.get("claim_id")
        current = chosen.get(claim_id)
        key = (decision.get("reviewed_at") or "", decision.get("decision_id") or "")
        if current is None or key > (current.get("reviewed_at") or "", current.get("decision_id") or ""):
            chosen[claim_id] = decision
    return chosen


def _formatting_only(decision, ref_id, record):
    expected = ((decision.get("binding") or {}).get("evidence_content_digests") or {}).get(ref_id)
    return bool(expected) and expected == content_digest(record)


def evaluate_claim(claim, decision=None, evidence_by_id=None, candidates=None):
    """Return a claim's evidence and review state, with revalidation reasons."""
    evidence_by_id = evidence_by_id or {}
    digest = claim_digest(claim)
    refs = []
    missing = []
    for ref in claim.get("evidence_refs") or []:
        record = evidence_by_id.get(ref["id"])
        if record is None:
            missing.append(ref["id"])
        refs.append({
            "id": ref["id"],
            "stance": ref.get("stance"),
            "note": ref.get("note"),
            "available": record is not None,
            "material_digest": material_digest(record) if record is not None else None,
            "content_digest": content_digest(record) if record is not None else None,
            "synthetic": bool(record.get("synthetic")) if record is not None else None,
        })
    supports = sum(1 for ref in refs if ref["stance"] == "supports")
    challenges = sum(1 for ref in refs if ref["stance"] == "challenges")
    if supports and challenges:
        evidence_state = "conflicting-observations"
    elif challenges:
        evidence_state = "challenged"
    elif supports:
        evidence_state = "observed-support"
    elif any(ref["stance"] == "insufficient-evidence" for ref in refs):
        evidence_state = "insufficient-evidence"
    else:
        evidence_state = "no-direct-observation"

    reasons = []
    if missing:
        reasons.append("unresolved-evidence-reference")
    review_status = claim.get("review_status") or "unreviewed"
    revalidation_required = False
    formatting_change = False
    if decision is not None:
        review_status = decision["decision"]
        binding = decision.get("binding") or {}
        if binding.get("claim_digest") != digest:
            review_status = "stale"
            reasons.append("claim-changed")
            revalidation_required = True
        for ref in refs:
            if not ref["available"]:
                review_status = "stale"
                revalidation_required = True
                continue
            expected = (binding.get("evidence_digests") or {}).get(ref["id"])
            if expected != ref["material_digest"]:
                if _formatting_only(decision, ref["id"], evidence_by_id[ref["id"]]):
                    formatting_change = True
                else:
                    review_status = "stale"
                    revalidation_required = True
                    reasons.append(f"material-evidence-changed:{ref['id']}")
        if decision.get("superseded_by"):
            review_status = "superseded"
            reasons.append("superseded-by-newer-decision")

    watching = claim.get("watch") or {}
    watched_issues = {str(item) for item in watching.get("issue_ids") or []}
    watched_criteria = {str(item) for item in watching.get("criteria") or []}
    cited = {ref["id"] for ref in refs}
    new_evidence = []
    for candidate in candidates or []:
        identifier = candidate.get("id")
        if not identifier or identifier in cited:
            continue
        issue_match = str(candidate.get("issue_id") or "") in watched_issues
        criterion_match = str(candidate.get("criterion") or "") in watched_criteria
        if issue_match or criterion_match:
            new_evidence.append(identifier)
    if new_evidence:
        revalidation_required = True
        reasons.append("new-evidence-available")
    if formatting_change:
        reasons.append("formatting-only-evidence-change")

    return {
        "claim_id": claim.get("claim_id"),
        "criterion": claim.get("criterion"),
        "assessment_target": claim.get("assessment_target"),
        "component_scope": claim.get("component_scope"),
        "claim": claim.get("claim"),
        "claim_digest": digest,
        "evidence_state": evidence_state,
        "review_status": review_status,
        "conformance_result": None,
        "evidence": refs,
        "revalidation": {
            "required": revalidation_required,
            "reasons": sorted(set(reasons)),
            "new_evidence": sorted(new_evidence),
        },
        "decision": {
            "decision_id": decision.get("decision_id"),
            "reviewer": decision.get("reviewer"),
            "reviewed_at": decision.get("reviewed_at"),
            "rationale": decision.get("rationale"),
            "limitations": decision.get("limitations") or [],
            "outstanding_questions": decision.get("outstanding_questions") or [],
        } if decision is not None else None,
    }


def default_claims_path(target_id, root=None):
    from pathlib import Path

    base = Path(root) if root else Path(__file__).resolve().parents[2]
    return base / "data" / "criterion-claims" / f"{target_id}.json"


def load_claims_document(target_id, path=None, root=None):
    document = load_json(path or default_claims_path(target_id, root), None)
    if document is None:
        return {"schema_version": SCHEMA_VERSION, "target_id": target_id, "claims": [], "review_decisions": []}
    if path is None:
        return document
    # An explicit path may be a claims-only file or a document with decisions.
    return document


def build_claims_report(document, evidence_by_id=None, candidates=None, target=None):
    document = document or {}
    target_id = document.get("target_id")
    claims = document.get("claims") or []
    decisions = latest_decisions(document.get("review_decisions") or [])
    evaluated = [
        evaluate_claim(claim, decisions.get(claim.get("claim_id")), evidence_by_id, candidates)
        for claim in claims
    ]
    by_review = {}
    by_evidence = {}
    for item in evaluated:
        by_review[item["review_status"]] = by_review.get(item["review_status"], 0) + 1
        by_evidence[item["evidence_state"]] = by_evidence.get(item["evidence_state"], 0) + 1
    return {
        "schema_version": SCHEMA_VERSION,
        "artifact_type": "criterion-claim-register",
        "target_id": target_id,
        "standard": document.get("standard"),
        "disclaimer": (
            "Narrowly scoped behavioural claims and review records. A claim is not a WCAG "
            "conformance decision. No conformance result is assigned here."
        ),
        "summary": {
            "claims": len(evaluated),
            "by_review_status": dict(sorted(by_review.items())),
            "by_evidence_state": dict(sorted(by_evidence.items())),
            "stale": sum(1 for item in evaluated if item["review_status"] == "stale"),
            "revalidation_required": sum(
                1 for item in evaluated if item["revalidation"]["required"]
            ),
            "reviewed": sum(1 for item in evaluated if item["review_status"] == "reviewed"),
            "formal_conformance_results": 0,
        },
        "claims": evaluated,
    }
