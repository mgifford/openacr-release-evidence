import json
import tempfile
import unittest
from pathlib import Path

from acr_evidence.criterion_claims import ClaimError
from acr_evidence.criterion_evidence import build_criterion_evidence
from acr_evidence.evidence import attach_digests

TARGET_ID = "drupal-core-test"


def analysis():
    return {
        "assessment": {"id": TARGET_ID, "product": "Drupal Core"},
        "target": {"assessment_id": TARGET_ID, "release": "11.4.12", "ref": "11.4.12"},
        "generated_at": "2026-12-09T00:00:00Z",
        "findings": [],
    }


def evidence_record():
    return attach_digests({
        "id": "scenario-1",
        "evidence_type": "executed-behavioural-scenario",
        "issue_id": "drupal:1",
        "criterion": "3.3.3",
        "observed": {"after": {"sidebarOpen": True}},
        "outcome": "reproduced-and-fixed",
        "targets": {TARGET_ID: {"reuse_classification": "requires-revalidation"}},
        "synthetic": False,
    })


def claims_document(ref_id="scenario-1"):
    return {
        "target_id": TARGET_ID,
        "claims": [{
            "claim_id": "claim-1",
            "criterion": "3.3.3",
            "assessment_target": TARGET_ID,
            "component_scope": "authoring-tool",
            "claim": "The sidebar opened in the tested configuration.",
            "evidence_refs": [{"id": ref_id, "stance": "supports"}],
            "coverage": {"method": "executed-browser"},
            "limitations": ["One browser"],
            "review_status": "unreviewed",
            "conformance_result": None,
            "synthetic": False,
        }],
        "review_decisions": [],
    }


class CriterionClaimsLedgerTests(unittest.TestCase):
    def test_claim_is_attached_to_criterion_and_component(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            evidence_path = root / "import.json"
            evidence_path.write_text(json.dumps({
                "artifact_type": "external-behavioural-evidence-import",
                "records": [evidence_record()],
            }), encoding="utf-8")
            claims_path = root / "claims.json"
            claims_path.write_text(json.dumps(claims_document()), encoding="utf-8")
            ledger = build_criterion_evidence(
                analysis(), claims_path=claims_path, evidence_paths=[evidence_path]
            )
        criterion = next(item for item in ledger["criteria"] if item["criterion"] == "3.3.3")
        self.assertEqual(1, len(criterion["claims"]))
        authoring = next(item for item in criterion["components"] if item["component"] == "authoring-tool")
        self.assertEqual(1, len(authoring["claims"]))
        self.assertEqual("observed-support", criterion["claims"][0]["evidence_state"])
        self.assertEqual("unreviewed", criterion["claims"][0]["review_status"])
        self.assertIsNone(criterion["claims"][0]["conformance_result"])
        self.assertEqual(1, ledger["summary"]["claims"])
        self.assertEqual(0, ledger["summary"]["formal_conformance_results"])

    def test_unknown_evidence_reference_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            claims_path = root / "claims.json"
            claims_path.write_text(json.dumps(claims_document("missing")), encoding="utf-8")
            with self.assertRaises(ClaimError):
                build_criterion_evidence(analysis(), claims_path=claims_path, evidence_paths=[])

    def test_no_claims_is_not_an_error(self):
        ledger = build_criterion_evidence(analysis(), claims_path=None, evidence_paths=[])
        self.assertEqual(0, ledger["summary"]["claims"])
        self.assertEqual(0, ledger["summary"]["formal_conformance_results"])


if __name__ == "__main__":
    unittest.main()
