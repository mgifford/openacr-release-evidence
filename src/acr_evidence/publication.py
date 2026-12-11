"""Publication readiness, distinct from structural validation and review.

Four layers are reported separately:

1. structural - the OpenACR file parses and, when dependencies are installed,
   validates against the pinned schema/catalog;
2. evidence integrity - references resolve, digests reproduce, targets exist,
   synthetic evidence is excluded and no claim is stale;
3. assessment review - every material claim has a reviewer decision and every
   unresolved conflict is recorded;
4. publication authorization - an accountable approver is bound to this exact
   report and claim register.

Passing these checks means the documented governance requirements were met. It
does not mean the accessibility judgments are correct, and it is not legal
compliance.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

from .criterion_claims import MODEL_NAME_RE, PLACEHOLDER_RE
from .evidence import load_json, sha256_json
from .model import digest_artifact

SCHEMA_VERSION = "0.1.0"


def _blocker(layer, code, message):
    return {"layer": layer, "code": code, "message": message}


def _target_valid(target, assessment):
    problems = []
    for field in ("id", "product", "release", "ref"):
        value = assessment.get(field) or target.get(field)
        if not isinstance(value, str) or not value.strip():
            problems.append(f"Missing target field {field}")
        elif PLACEHOLDER_RE.search(value):
            problems.append(f"Placeholder value in target field {field}")
    if assessment.get("synthetic"):
        problems.append("Synthetic assessment cannot be published as a real report")
    return problems


def _structural(report_dir):
    layer = {"status": "not-run", "checks": [], "blockers": []}
    evidence_path = report_dir / "evidence.json"
    if not evidence_path.is_file():
        layer["blockers"].append(_blocker("structural", "missing-evidence", "evidence.json is missing"))
        layer["status"] = "fail"
        return layer
    try:
        json.loads(evidence_path.read_text(encoding="utf-8"))
        layer["checks"].append("evidence.json parses as JSON")
    except ValueError as exc:
        layer["blockers"].append(_blocker("structural", "invalid-json", f"evidence.json is invalid: {exc}"))
        layer["status"] = "fail"
        return layer
    openacr_path = report_dir / "openacr.yaml"
    if not openacr_path.is_file():
        layer["blockers"].append(_blocker("structural", "missing-openacr", "openacr.yaml is missing"))
        layer["status"] = "fail"
        return layer
    try:
        import yaml
    except ImportError:
        layer["status"] = "not-run"
        layer["blockers"].append(
            _blocker("structural", "yaml-dependency", "PyYAML is not installed; YAML structure was not checked")
        )
        return layer
    try:
        document = yaml.safe_load(openacr_path.read_text(encoding="utf-8"))
        layer["checks"].append("openacr.yaml parses as YAML")
    except Exception as exc:
        layer["blockers"].append(_blocker("structural", "invalid-yaml", f"openacr.yaml is invalid: {exc}"))
        layer["status"] = "fail"
        return layer
    try:
        from .openacr_export import OpenACRError, validate_file
    except ImportError:
        layer["status"] = "not-run"
        layer["blockers"].append(
            _blocker("structural", "openacr-dependency", "OpenACR validation modules are unavailable")
        )
        return layer
    try:
        result = validate_file(openacr_path, strict=False)
        layer["checks"].append("openacr.yaml passed pinned OpenACR schema/catalog validation")
        if not result.get("valid"):
            layer["blockers"].append(
                _blocker("structural", "invalid-openacr", "openacr.yaml failed pinned schema/catalog validation")
            )
    except OpenACRError as exc:
        if "Install optional dependency" in str(exc):
            layer["status"] = "not-run"
            layer["blockers"].append(
                _blocker(
                    "structural",
                    "openacr-dependency",
                    "The pinned OpenACR schema dependency is not installed; structural conformance was not checked",
                )
            )
            return layer
        layer["blockers"].append(
            _blocker("structural", "openacr-validation-error", f"OpenACR validation failed: {exc}")
        )
    except Exception as exc:
        layer["blockers"].append(
            _blocker("structural", "openacr-validation-error", f"OpenACR validation failed: {exc}")
        )
    layer["status"] = "fail" if layer["blockers"] else "pass"
    return layer


def _claim_register(report_dir, claims_path):
    criterion = load_json(report_dir / "criterion-evidence.json", None)
    if criterion and criterion.get("claim_register"):
        return criterion["claim_register"]
    document = load_json(claims_path, None) if claims_path else None
    if document is None:
        return {"claims": [], "summary": {"claims": 0, "reviewed": 0, "stale": 0, "revalidation_required": 0}}
    from .criterion_claims import build_claims_report

    return build_claims_report(document)


def _integrity(report_dir, target, assessment, register):
    layer = {"status": "pass", "checks": [], "blockers": []}
    for problem in _target_valid(target, assessment):
        layer["blockers"].append(_blocker("evidence-integrity", "invalid-target", problem))
    evidence = load_json(report_dir / "evidence.json", {}) or {}
    claimed_digest = evidence.get("evidence_digest")
    if claimed_digest:
        if digest_artifact(evidence) == claimed_digest:
            layer["checks"].append("evidence.json digest reproduces")
        else:
            layer["blockers"].append(
                _blocker("evidence-integrity", "digest-mismatch", "evidence.json digest does not reproduce")
            )
    else:
        layer["blockers"].append(
            _blocker("evidence-integrity", "missing-digest", "evidence.json has no evidence_digest")
        )
    for claim in register.get("claims") or []:
        if claim.get("review_status") == "stale":
            layer["blockers"].append(
                _blocker(
                    "evidence-integrity",
                    "stale-claim",
                    f"Claim {claim.get('claim_id')} is stale after a material evidence change",
                )
            )
        if claim.get("conformance_result") is not None:
            layer["blockers"].append(
                _blocker(
                    "evidence-integrity",
                    "pipeline-conformance",
                    f"Claim {claim.get('claim_id')} carries a pipeline-assigned conformance result",
                )
            )
        for ref in claim.get("evidence") or []:
            if not ref.get("available"):
                layer["blockers"].append(
                    _blocker(
                        "evidence-integrity",
                        "unresolved-evidence",
                        f"Claim {claim.get('claim_id')} cites unavailable evidence {ref.get('id')}",
                    )
                )
            if ref.get("synthetic") and not claim.get("synthetic"):
                layer["blockers"].append(
                    _blocker(
                        "evidence-integrity",
                        "synthetic-evidence",
                        f"Claim {claim.get('claim_id')} cites synthetic evidence {ref.get('id')}",
                    )
                )
        if claim.get("evidence_state") == "conflicting-observations" and not (claim.get("decision") or {}):
            layer["blockers"].append(
                _blocker(
                    "evidence-integrity",
                    "unreviewed-conflict",
                    f"Claim {claim.get('claim_id')} has conflicting observations without a review decision",
                )
            )
    layer["status"] = "fail" if layer["blockers"] else "pass"
    return layer


def _scope_claims(report_dir, layer):
    """Not Applicable is a scope claim and needs a rationale and review."""
    ledger = load_json(report_dir / "criterion-evidence.json", None)
    if not ledger:
        return
    missing = []
    unreviewed = 0
    total = 0
    for criterion in ledger.get("criteria") or []:
        for component in criterion.get("components") or []:
            if component.get("evidence_state") != "outside-documented-scope":
                continue
            total += 1
            basis = component.get("scope_basis")
            if not isinstance(basis, str) or len(basis.strip()) < 10:
                missing.append(f"{criterion.get('criterion')}:{component.get('component')}")
            if component.get("scope_review_status") != "reviewed":
                unreviewed += 1
    if missing:
        layer["blockers"].append(
            _blocker(
                "assessment-review",
                "na-without-rationale",
                f"{len(missing)} Not Applicable component claim(s) have no documented rationale: "
                + ", ".join(missing[:8]),
            )
        )
    if unreviewed:
        layer["blockers"].append(
            _blocker(
                "assessment-review",
                "unreviewed-na-scope",
                f"{unreviewed} of {total} Not Applicable component claims are project-asserted, not reviewed",
            )
        )


def _review(report_dir, register):
    layer = {"status": "pass", "checks": [], "blockers": []}
    claims = register.get("claims") or []
    if not claims:
        layer["blockers"].append(
            _blocker("assessment-review", "no-claims", "No reviewed criterion claims are recorded")
        )
    for claim in claims:
        if claim.get("review_status") not in {"reviewed", "insufficient-evidence"}:
            layer["blockers"].append(
                _blocker(
                    "assessment-review",
                    "unreviewed-claim",
                    f"Claim {claim.get('claim_id')} is {claim.get('review_status')}",
                )
            )
            continue
        decision = claim.get("decision") or {}
        if not decision.get("reviewer"):
            layer["blockers"].append(
                _blocker(
                    "assessment-review",
                    "missing-reviewer",
                    f"Claim {claim.get('claim_id')} has no accountable reviewer",
                )
            )
        elif MODEL_NAME_RE.match(str(decision["reviewer"]).strip()) or PLACEHOLDER_RE.search(
            str(decision["reviewer"])
        ):
            layer["blockers"].append(
                _blocker(
                    "assessment-review",
                    "invalid-reviewer",
                    f"Claim {claim.get('claim_id')} has a model or placeholder reviewer",
                )
            )
        if not decision.get("reviewed_at"):
            layer["blockers"].append(
                _blocker(
                    "assessment-review",
                    "missing-review-date",
                    f"Claim {claim.get('claim_id')} has no review date",
                )
            )
    _scope_claims(report_dir, layer)
    layer["status"] = "fail" if layer["blockers"] else "pass"
    return layer


def validate_approval(approval, report_digest, claims_digest, require_independent=False):
    problems = []
    if not isinstance(approval, dict):
        return ["Approval record must be an object"]
    if approval.get("decision") != "approved":
        problems.append("Approval decision must be 'approved'")
    if not approval.get("approver") or PLACEHOLDER_RE.search(str(approval["approver"])):
        problems.append("Approver is missing or a placeholder")
    elif MODEL_NAME_RE.match(str(approval["approver"]).strip()):
        problems.append("A model or assistant cannot be the accountable approver")
    if not isinstance(approval.get("approved_at"), str) or not re_date(approval["approved_at"]):
        problems.append("approved_at must be an ISO date")
    if approval.get("report_evidence_digest") != report_digest:
        problems.append("Approval is not bound to this report digest")
    if approval.get("claims_digest") != claims_digest:
        problems.append("Approval is not bound to this claim register")
    if require_independent and approval.get("independent") is not True:
        problems.append("Independent approval is required but not recorded")
    if approval.get("synthetic") and not approval.get("allow_synthetic"):
        problems.append("Synthetic approval cannot authorize a real publication")
    return problems


def re_date(value):
    try:
        datetime.strptime(value, "%Y-%m-%d")
        return True
    except (TypeError, ValueError):
        return False


def check_publication_readiness(report_dir, claims_path=None, approval_path=None, require_independent=False):
    report_dir = Path(report_dir)
    evidence = load_json(report_dir / "evidence.json", {}) or {}
    assessment = evidence.get("assessment") or {}
    target = evidence.get("target") or {}
    register = _claim_register(report_dir, claims_path)
    claims_digest = sha256_json(register)
    report_digest = evidence.get("evidence_digest")
    structural = _structural(report_dir)
    integrity = _integrity(report_dir, target, assessment, register)
    review = _review(report_dir, register)
    approval = load_json(approval_path, None) if approval_path else None
    authorization = {"status": "fail", "checks": [], "blockers": []}
    openacr = None
    try:
        import yaml

        openacr = yaml.safe_load((report_dir / "openacr.yaml").read_text(encoding="utf-8"))
    except (ImportError, OSError, ValueError):
        openacr = None
    if isinstance(openacr, dict) and openacr.get("draft") is True:
        authorization["blockers"].append(
            _blocker("publication-authorization", "draft-openacr", "openacr.yaml is still marked draft")
        )
    if approval is None:
        authorization["blockers"].append(
            _blocker(
                "publication-authorization",
                "missing-approval",
                "No accountable publication approval record is supplied",
            )
        )
    else:
        problems = validate_approval(
            approval, report_digest, claims_digest, require_independent=require_independent
        )
        authorization["blockers"].extend(
            _blocker("publication-authorization", "invalid-approval", problem) for problem in problems
        )
        if not problems:
            authorization["checks"].append("Approval is bound to this report and claim register")
    authorization["status"] = "fail" if authorization["blockers"] else "pass"
    layers = {
        "structural": structural,
        "evidence_integrity": integrity,
        "assessment_review": review,
        "publication_authorization": authorization,
    }
    blockers = [
        blocker
        for layer in layers.values()
        for blocker in layer.get("blockers") or []
    ]
    return {
        "schema_version": SCHEMA_VERSION,
        "artifact_type": "publication-readiness",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "target_id": assessment.get("id") or target.get("assessment_id"),
        "report_evidence_digest": report_digest,
        "claims_digest": claims_digest,
        "layers": layers,
        "ready": not blockers,
        "blockers": blockers,
        "disclaimer": (
            "Publication readiness checks governance requirements only. It does not establish WCAG "
            "conformance, legal compliance or the correctness of an accessibility judgment."
        ),
    }
