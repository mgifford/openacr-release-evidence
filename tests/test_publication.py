import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from acr_evidence.evidence import sha256_json
from acr_evidence.model import digest_artifact
from acr_evidence.publication import check_publication_readiness


def evidence():
    artifact = {
        "assessment": {
            "id": "drupal-core-11.4.12",
            "product": "Drupal Core",
            "release": "11.4.12",
            "ref": "11.4.12",
            "synthetic": False,
        },
        "target": {"assessment_id": "drupal-core-11.4.12", "release": "11.4.12", "ref": "11.4.12"},
        "generated_at": "2026-12-09T00:00:00Z",
    }
    artifact["evidence_digest"] = digest_artifact(artifact)
    return artifact


def claim(**overrides):
    value = {
        "claim_id": "claim-1",
        "criterion": "3.3.3",
        "claim": "The sidebar opened in the tested configuration.",
        "evidence_state": "observed-support",
        "review_status": "reviewed",
        "conformance_result": None,
        "evidence": [{"id": "scenario-1", "available": True}],
        "revalidation": {"required": False, "reasons": []},
        "decision": {
            "decision_id": "decision-1",
            "reviewer": "Jordan Lee",
            "reviewed_at": "2026-12-01",
            "rationale": "Narrow claim and recorded limitations.",
        },
    }
    value.update(overrides)
    return value


def register(claim_value=None):
    return {
        "claims": [claim_value or claim()],
        "summary": {"claims": 1, "reviewed": 1, "stale": 0, "revalidation_required": 0},
    }


def write_report(folder, evidence_doc=None, register_doc=None, ledger=None):
    root = Path(folder)
    evidence_doc = evidence_doc or evidence()
    (root / "evidence.json").write_text(json.dumps(evidence_doc), encoding="utf-8")
    document = {"claim_register": register_doc or register()}
    if ledger is not None:
        document.update(ledger)
    (root / "criterion-evidence.json").write_text(json.dumps(document), encoding="utf-8")
    (root / "openacr.yaml").write_text("draft: false\n", encoding="utf-8")
    return root


def approval(evidence_doc, register_doc, **overrides):
    value = {
        "decision": "approved",
        "approver": "Jordan Lee",
        "approved_at": "2026-12-01",
        "report_evidence_digest": evidence_doc["evidence_digest"],
        "claims_digest": sha256_json(register_doc),
        "independent": True,
        "synthetic": False,
    }
    value.update(overrides)
    return value


class PublicationReadinessTests(unittest.TestCase):
    def run_check(self, root, approval_doc=None):
        approval_path = None
        if approval_doc is not None:
            approval_path = root / "approval.json"
            approval_path.write_text(json.dumps(approval_doc), encoding="utf-8")
        with patch("acr_evidence.publication._structural", return_value={"status": "pass", "checks": [], "blockers": []}):
            return check_publication_readiness(root, approval_path=approval_path)

    def test_missing_claims_and_approval_block_publication(self):
        with tempfile.TemporaryDirectory() as folder:
            root = write_report(folder, register_doc={"claims": [], "summary": {}})
            result = self.run_check(root)
        self.assertFalse(result["ready"])
        codes = {item["code"] for item in result["blockers"]}
        self.assertIn("no-claims", codes)
        self.assertIn("missing-approval", codes)

    def test_unreviewed_claim_blocks_publication(self):
        with tempfile.TemporaryDirectory() as folder:
            evidence_doc = evidence()
            register_doc = register(claim(review_status="unreviewed", decision=None))
            root = write_report(folder, evidence_doc, register_doc)
            result = self.run_check(root, approval(evidence_doc, register_doc))
        self.assertFalse(result["ready"])
        self.assertIn("unreviewed-claim", {item["code"] for item in result["blockers"]})

    def test_stale_claim_blocks_publication(self):
        with tempfile.TemporaryDirectory() as folder:
            evidence_doc = evidence()
            register_doc = register(claim(review_status="stale"))
            root = write_report(folder, evidence_doc, register_doc)
            result = self.run_check(root, approval(evidence_doc, register_doc))
        self.assertFalse(result["ready"])
        self.assertIn("stale-claim", {item["code"] for item in result["blockers"]})

    def test_conflicting_evidence_without_review_blocks_publication(self):
        with tempfile.TemporaryDirectory() as folder:
            evidence_doc = evidence()
            register_doc = register(claim(evidence_state="conflicting-observations", decision=None))
            root = write_report(folder, evidence_doc, register_doc)
            result = self.run_check(root, approval(evidence_doc, register_doc))
        self.assertFalse(result["ready"])
        self.assertIn("unreviewed-conflict", {item["code"] for item in result["blockers"]})

    def test_valid_review_and_approval_can_be_ready(self):
        with tempfile.TemporaryDirectory() as folder:
            evidence_doc = evidence()
            register_doc = register()
            root = write_report(folder, evidence_doc, register_doc)
            result = self.run_check(root, approval(evidence_doc, register_doc))
        self.assertTrue(result["ready"], result["blockers"])
        self.assertIn("does not establish WCAG", result["disclaimer"])

    def test_reviewed_insufficient_evidence_can_be_ready(self):
        with tempfile.TemporaryDirectory() as folder:
            evidence_doc = evidence()
            register_doc = register(claim(review_status="insufficient-evidence"))
            root = write_report(folder, evidence_doc, register_doc)
            result = self.run_check(root, approval(evidence_doc, register_doc))
        self.assertTrue(result["ready"], result["blockers"])

    def test_synthetic_evidence_blocks_real_publication(self):
        with tempfile.TemporaryDirectory() as folder:
            evidence_doc = evidence()
            register_doc = register(claim(evidence=[{
                "id": "scenario-1", "available": True, "synthetic": True,
            }]))
            root = write_report(folder, evidence_doc, register_doc)
            result = self.run_check(root, approval(evidence_doc, register_doc))
        self.assertFalse(result["ready"])
        self.assertIn("synthetic-evidence", {item["code"] for item in result["blockers"]})

    def test_placeholder_approver_blocks_publication(self):
        with tempfile.TemporaryDirectory() as folder:
            evidence_doc = evidence()
            register_doc = register()
            root = write_report(folder, evidence_doc, register_doc)
            result = self.run_check(root, approval(evidence_doc, register_doc, approver="TODO"))
        self.assertFalse(result["ready"])
        self.assertIn("invalid-approval", {item["code"] for item in result["blockers"]})

    def test_approval_bound_to_another_report_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            evidence_doc = evidence()
            register_doc = register()
            root = write_report(folder, evidence_doc, register_doc)
            result = self.run_check(root, approval(evidence_doc, register_doc, report_evidence_digest="0" * 64))
        self.assertFalse(result["ready"])
        self.assertIn("invalid-approval", {item["code"] for item in result["blockers"]})

    def test_synthetic_target_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            evidence_doc = evidence()
            evidence_doc["assessment"]["synthetic"] = True
            evidence_doc["evidence_digest"] = digest_artifact(evidence_doc)
            register_doc = register()
            root = write_report(folder, evidence_doc, register_doc)
            result = self.run_check(root, approval(evidence_doc, register_doc))
        self.assertFalse(result["ready"])
        self.assertIn("invalid-target", {item["code"] for item in result["blockers"]})

    def test_not_applicable_scope_without_rationale_blocks_publication(self):
        with tempfile.TemporaryDirectory() as folder:
            evidence_doc = evidence()
            register_doc = register()
            ledger = {
                "criteria": [{
                    "criterion": "1.2.1",
                    "components": [{
                        "component": "web",
                        "evidence_state": "outside-documented-scope",
                        "scope_basis": "",
                        "scope_review_status": "project-asserted",
                    }],
                }],
            }
            root = write_report(folder, evidence_doc, register_doc, ledger)
            result = self.run_check(root, approval(evidence_doc, register_doc))
        codes = {item["code"] for item in result["blockers"]}
        self.assertIn("na-without-rationale", codes)
        self.assertIn("unreviewed-na-scope", codes)

    def test_draft_is_an_authorization_blocker_not_a_format_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            evidence_doc = evidence()
            register_doc = register()
            root = write_report(folder, evidence_doc, register_doc)
            (root / "openacr.yaml").write_text("draft: true\n", encoding="utf-8")
            result = self.run_check(root, approval(evidence_doc, register_doc))
        self.assertEqual("pass", result["layers"]["structural"]["status"])
        draft = [
            item for item in result["layers"]["publication_authorization"]["blockers"]
            if item["code"] == "draft-openacr"
        ]
        self.assertEqual(1, len(draft))

    def test_digest_tampering_is_detected(self):
        with tempfile.TemporaryDirectory() as folder:
            evidence_doc = evidence()
            register_doc = register()
            root = write_report(folder, evidence_doc, register_doc)
            tampered = dict(evidence_doc)
            tampered["assessment"] = dict(evidence_doc["assessment"], release="11.4.11")
            (root / "evidence.json").write_text(json.dumps(tampered), encoding="utf-8")
            result = self.run_check(root, approval(evidence_doc, register_doc))
        self.assertFalse(result["ready"])
        self.assertIn("digest-mismatch", {item["code"] for item in result["blockers"]})


if __name__ == "__main__":
    unittest.main()
