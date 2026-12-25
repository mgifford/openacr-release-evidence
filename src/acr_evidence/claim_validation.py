"""Deterministic validation of claim citations, numbers and quotations.

This is a mechanical safeguard, not semantic verification. It checks that:

- cited evidence exists and is applicable to the claim's target;
- a quotation appears in the evidence it cites;
- a declared count can be recomputed from the structured collection; and
- a material number is declared rather than appearing anywhere in the source.

It cannot establish that a correct number is used for the right purpose, or
that a claim is a complete accessibility conclusion. A human reviewer does that.
"""
import re

from .evidence import evidence_text
from .criterion_claims import ClaimError, validate_claims_document

NUMBER_RE = re.compile(r"(?<![\w.])(\d[\d,]*(?:\.\d+)?)(?![\w.])")
CRITERION_RE = re.compile(r"\b\d+\.\d+\.\d+\b")
VERSION_RE = re.compile(r"\b\d+\.\d+(?:\.\d+)?(?:-[A-Za-z0-9.]+)?\b")
COMMIT_RE = re.compile(r"\b[0-9a-f]{7,40}\b")
DIMENSION_RE = re.compile(r"\b\d+\s*(?:x|by)\s*\d+\b", re.IGNORECASE)
YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")

ALLOWED_NUMBER_CONTEXTS = (CRITERION_RE, VERSION_RE, COMMIT_RE, DIMENSION_RE, YEAR_RE)


def _normalise(text):
    return re.sub(r"\s+", " ", str(text or "")).strip().casefold()


def material_numbers(text):
    """Numbers a claim must declare explicitly.

    Criterion identifiers, software versions, commit fragments, dimensions and
    years are structural, not evidence counts. Everything else is material.
    """
    work = str(text or "")
    for pattern in ALLOWED_NUMBER_CONTEXTS:
        work = pattern.sub(" ", work)
    values = []
    for match in NUMBER_RE.finditer(work):
        raw = match.group(1).replace(",", "")
        try:
            values.append(float(raw))
        except ValueError:
            continue
    return sorted(set(values))


def _count_findings(analysis, where):
    findings = analysis.get("findings") or []
    count = 0
    for finding in findings:
        if where.get("criterion") and where["criterion"] not in (finding.get("wcag_candidates") or []):
            continue
        if where.get("applicability") and finding.get("applicability") != where["applicability"]:
            continue
        if where.get("surface") and (finding.get("surface") or {}).get("surface") != where["surface"]:
            continue
        count += 1
    return count


def _count_evidence(evidence_by_id, where):
    count = 0
    for record in (evidence_by_id or {}).values():
        if where.get("issue_id") and record.get("issue_id") != where["issue_id"]:
            continue
        if where.get("criterion") and where["criterion"] not in (
            record.get("criterion_candidates") or [record.get("criterion")]
        ):
            continue
        count += 1
    return count


def recompute(derivation, analysis, evidence_by_id, claims):
    if not isinstance(derivation, dict):
        raise ClaimError("derivation must be an object")
    kind = derivation.get("kind")
    where = derivation.get("where") or {}
    if kind == "finding-count":
        return _count_findings(analysis or {}, where)
    if kind == "evidence-count":
        return _count_evidence(evidence_by_id, where)
    if kind == "claim-count":
        return len(claims or [])
    raise ClaimError(f"Unknown derivation kind {kind!r}")


def validate_claims_citations(document, analysis=None, evidence_by_id=None, collection=None):
    """Return a validation result; never raises for a content problem."""
    evidence_by_id = evidence_by_id or {}
    problems = []
    checks = {"claims": 0, "numbers": 0, "quotations": 0, "derivations": 0}
    try:
        validate_claims_document(
            document,
            evidence_by_id=evidence_by_id,
            target=(analysis or {}).get("target") or None,
        )
    except ClaimError as exc:
        return {"ok": False, "problems": [{"kind": "claim-structure", "message": str(exc)}], "checks": checks}

    claims = document.get("claims") or []
    analysis = analysis or {}
    for claim in claims:
        checks["claims"] += 1
        identifier = claim.get("claim_id")
        target_id = claim.get("assessment_target")
        for number in material_numbers(claim.get("claim")):
            checks["numbers"] += 1
            declared = [
                item for item in claim.get("numbers") or []
                if float(item.get("value", -1)) == number
            ]
            if not declared:
                problems.append({
                    "kind": "undeclared-number",
                    "claim_id": identifier,
                    "message": f"Number {number:g} in the claim text has no declared derivation.",
                })
        for item in claim.get("numbers") or []:
            try:
                value = float(item["value"])
                actual = recompute(item.get("derivation"), analysis, evidence_by_id, claims)
            except (KeyError, TypeError, ValueError, ClaimError) as exc:
                problems.append({
                    "kind": "invalid-derivation",
                    "claim_id": identifier,
                    "message": f"Cannot recompute a declared number: {exc}",
                })
                continue
            checks["derivations"] += 1
            if value != float(actual):
                problems.append({
                    "kind": "wrong-count",
                    "claim_id": identifier,
                    "message": (
                        f"Declared {value:g} but the structured evidence yields {actual:g} "
                        f"for {item.get('derivation')}."
                    ),
                })
        for quotation in claim.get("quotes") or []:
            checks["quotations"] += 1
            ref_id = quotation.get("evidence_id")
            text = quotation.get("text")
            record = evidence_by_id.get(ref_id)
            if record is None:
                problems.append({
                    "kind": "unknown-quotation-source",
                    "claim_id": identifier,
                    "message": f"Quotation cites unknown evidence {ref_id!r}.",
                })
                continue
            if not isinstance(text, str) or len(text.strip()) < 8:
                problems.append({
                    "kind": "invalid-quotation",
                    "claim_id": identifier,
                    "message": "Quotation must be at least eight characters.",
                })
                continue
            if _normalise(text) not in _normalise(evidence_text(record)):
                problems.append({
                    "kind": "invented-quotation",
                    "claim_id": identifier,
                    "message": f"Quotation not found in the cited evidence {ref_id!r}.",
                })
        for ref in claim.get("evidence_refs") or []:
            record = evidence_by_id.get(ref.get("id"))
            if record is None:
                continue
            resolution = (record.get("targets") or {}).get(target_id) or {}
            if ref.get("stance") == "supports" and resolution.get("reuse_classification") == "inapplicable":
                problems.append({
                    "kind": "inapplicable-support",
                    "claim_id": identifier,
                    "message": (
                        f"Evidence {ref['id']!r} is inapplicable to {target_id!r} but is cited "
                        "as supporting the claim."
                    ),
                })
            if record.get("synthetic") and not claim.get("synthetic"):
                problems.append({
                    "kind": "synthetic-evidence",
                    "claim_id": identifier,
                    "message": f"Synthetic evidence {ref['id']!r} is cited by a non-synthetic claim.",
                })
    return {"ok": not problems, "problems": problems, "checks": checks}
