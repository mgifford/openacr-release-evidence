import json
import unittest
from pathlib import Path

from acr_evidence.criterion_claims import (
    build_claims_report,
    claim_digest,
    evaluate_claim,
    validate_decision,
)
from acr_evidence.evidence import attach_digests, content_digest, material_digest, sha256_json

ROOT = Path(__file__).resolve().parents[1]
CLAIMS = json.loads((ROOT / "data" / "criterion-claims" / "drupal-core-11.4.12.json").read_text(encoding="utf-8"))
IMPORT = json.loads((ROOT / "data" / "evidence-imports" / "core-lab" / "import.json").read_text(encoding="utf-8"))
RECORD = IMPORT["records"][0]
EVIDENCE = {RECORD["id"]: RECORD}


def synthetic_decision(claim, records, decision_id="synthetic-review-1"):
    return {
        "decision_id": decision_id,
        "claim_id": claim["claim_id"],
        "decision": "reviewed",
        "reviewer": "Synthetic Review Fixture (test only)",
        "reviewed_at": "2026-12-09",
        "rationale": "Synthetic fixture: exercises review binding, not a real reviewer decision.",
        "limitations": ["Synthetic test fixture"],
        "outstanding_questions": [],
        "revalidation_triggers": ["new-contradictory-evidence"],
        "binding": {
            "claim_digest": claim_digest(claim),
            "evidence_digests": {key: material_digest(value) for key, value in records.items()},
            "evidence_content_digests": {key: content_digest(value) for key, value in records.items()},
        },
    }


class RevalidationPilotTests(unittest.TestCase):
    def test_material_change_stales_only_dependent_claims_and_preserves_decision(self):
        claim = CLAIMS["claims"][0]
        decision = synthetic_decision(claim, EVIDENCE)
        validate_decision(decision)
        before = evaluate_claim(claim, decision, EVIDENCE)
        self.assertEqual("reviewed", before["review_status"])
        self.assertFalse(before["revalidation"]["required"])

        history = json.dumps(decision, sort_keys=True)
        changed = dict(RECORD)
        changed["outcome"] = "reproduced-not-fixed"
        changed["observed"] = {
            "before": RECORD["observed"]["before"],
            "after": {"mouse": {"sidebarOpen": False, "aliasFieldFocused": False}, "keyboard": {}},
        }
        changed = attach_digests(changed)
        after = evaluate_claim(claim, decision, {changed["id"]: changed})
        self.assertEqual("stale", after["review_status"])
        self.assertIn("material-evidence-changed", " ".join(after["revalidation"]["reasons"]))
        self.assertEqual(history, json.dumps(decision, sort_keys=True))

    def test_unrelated_claim_is_unaffected(self):
        claim = CLAIMS["claims"][0]
        decision = synthetic_decision(claim, EVIDENCE)
        changed = attach_digests(dict(RECORD, outcome="reproduced-not-fixed"))
        other_claim = dict(claim, claim_id="unrelated-claim", evidence_refs=[{"id": "other-evidence", "stance": "supports"}])
        other_record = attach_digests({
            "id": "other-evidence",
            "issue_id": "drupal:9999999",
            "observed": {"after": {"sidebarOpen": True}},
            "outcome": "reproduced-and-fixed",
        })
        other_decision = synthetic_decision(other_claim, {"other-evidence": other_record}, "synthetic-review-2")
        result = evaluate_claim(other_claim, other_decision, {changed["id"]: changed, "other-evidence": other_record})
        self.assertEqual("reviewed", result["review_status"])

    def test_register_digest_is_stable_for_unchanged_inputs(self):
        register = build_claims_report(CLAIMS, evidence_by_id=EVIDENCE)
        again = build_claims_report(CLAIMS, evidence_by_id=EVIDENCE)
        self.assertEqual(sha256_json(register), sha256_json(again))
        self.assertEqual(2, register["summary"]["claims"])
        self.assertEqual(0, register["summary"]["formal_conformance_results"])
        self.assertEqual(0, register["summary"]["reviewed"])


if __name__ == "__main__":
    unittest.main()
