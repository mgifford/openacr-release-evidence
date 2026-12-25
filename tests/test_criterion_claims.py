import unittest

from acr_evidence.criterion_claims import (
    ClaimError,
    build_claims_report,
    claim_digest,
    evaluate_claim,
    validate_claims_document,
    validate_decision,
)
from acr_evidence.evidence import attach_digests, content_digest, material_digest

TARGET = {"assessment_id": "drupal-core-11.4.12", "product": "Drupal Core", "release": "11.4.12", "synthetic": False}


def evidence(identifier, observed="fail", extra=None, material_fields=None):
    record = {
        "id": identifier,
        "evidence_type": "executed-behavioural-scenario",
        "issue_id": "drupal:3619127",
        "criterion": "3.3.3",
        "observed": {"after": {"sidebarOpen": observed == "pass"}},
        "outcome": "reproduced-and-fixed" if observed == "pass" else "reproduced-not-fixed",
        "limitations": ["Chromium only"],
    }
    if material_fields:
        record["material_fields"] = material_fields
    if extra:
        record.update(extra)
    return attach_digests(record)


def claim(refs, **overrides):
    value = {
        "claim_id": "claim-001",
        "criterion": "3.3.3",
        "assessment_target": "drupal-core-11.4.12",
        "component_scope": "authoring-tool",
        "surface": "authoring",
        "claim": "The sidebar opened and focus moved to the invalid field in the tested configuration.",
        "evidence_refs": refs,
        "coverage": {"method": "executed-browser", "browsers": ["chromium"]},
        "limitations": ["One browser"],
        "review_status": "unreviewed",
        "conformance_result": None,
        "synthetic": False,
    }
    value.update(overrides)
    return value


def decision_for(claim_value, evidence_by_id, **overrides):
    value = {
        "decision_id": "decision-001",
        "claim_id": claim_value["claim_id"],
        "decision": "reviewed",
        "reviewer": "Synthetic Reviewer (test fixture)",
        "reviewed_at": "2026-12-01",
        "rationale": "The imported observation is narrow and the limitations are recorded.",
        "limitations": ["Imported, not executed here"],
        "outstanding_questions": [],
        "revalidation_triggers": ["new-contradictory-evidence"],
        "binding": {
            "claim_digest": claim_digest(claim_value),
            "evidence_digests": {
                identifier: material_digest(record)
                for identifier, record in evidence_by_id.items()
            },
            "evidence_content_digests": {
                identifier: content_digest(record)
                for identifier, record in evidence_by_id.items()
            },
        },
    }
    value.update(overrides)
    return value


class ClaimEvaluationTests(unittest.TestCase):
    def test_supporting_and_challenging_evidence_are_preserved(self):
        supports = evidence("scenario-pass", "pass")
        challenges = evidence("scenario-fail", "fail")
        value = claim([
            {"id": "scenario-pass", "stance": "supports"},
            {"id": "scenario-fail", "stance": "challenges"},
        ])
        result = evaluate_claim(value, evidence_by_id={"scenario-pass": supports, "scenario-fail": challenges})
        self.assertEqual("conflicting-observations", result["evidence_state"])
        self.assertEqual("unreviewed", result["review_status"])
        self.assertIsNone(result["conformance_result"])

    def test_no_evidence_is_not_a_pass(self):
        result = evaluate_claim(
            claim([{"id": "missing", "stance": "supports"}]),
            evidence_by_id={},
        )
        self.assertEqual("observed-support", result["evidence_state"])
        self.assertTrue(any(ref["available"] is False for ref in result["evidence"]))
        self.assertIsNone(result["conformance_result"])

    def test_review_is_bound_to_material_evidence(self):
        record = evidence("scenario-pass", "pass")
        value = claim([{"id": "scenario-pass", "stance": "supports"}])
        decision = decision_for(value, {"scenario-pass": record})
        result = evaluate_claim(value, decision, {"scenario-pass": record})
        self.assertEqual("reviewed", result["review_status"])
        self.assertFalse(result["revalidation"]["required"])

    def test_material_change_makes_only_dependent_claim_stale(self):
        record = evidence("scenario-pass", "pass")
        value = claim([{"id": "scenario-pass", "stance": "supports"}])
        decision = decision_for(value, {"scenario-pass": record})
        changed = evidence("scenario-pass", "fail")
        result = evaluate_claim(value, decision, {"scenario-pass": changed})
        self.assertEqual("stale", result["review_status"])
        self.assertTrue(result["revalidation"]["required"])
        self.assertTrue(any("material-evidence-changed" in reason for reason in result["revalidation"]["reasons"]))

    def test_formatting_only_change_preserves_review(self):
        record = evidence("scenario-pass", "pass", material_fields=["observed", "outcome"])
        value = claim([{"id": "scenario-pass", "stance": "supports"}])
        decision = decision_for(value, {"scenario-pass": record})
        reformatted = dict(record)
        reformatted["notes"] = "Whitespace and presentation changed only."
        reformatted = attach_digests(reformatted)
        self.assertEqual(material_digest(record), material_digest(reformatted))
        self.assertNotEqual(content_digest(record), content_digest(reformatted))
        result = evaluate_claim(value, decision, {"scenario-pass": reformatted})
        # material_fields keeps observed/outcome stable even though the record changed.
        self.assertEqual("reviewed", result["review_status"])

    def test_unrelated_change_does_not_invalidate_review(self):
        record = evidence("scenario-pass", "pass")
        other = evidence("unrelated", "pass")
        value = claim([{"id": "scenario-pass", "stance": "supports"}])
        decision = decision_for(value, {"scenario-pass": record})
        changed_other = evidence("unrelated", "fail")
        result = evaluate_claim(value, decision, {"scenario-pass": record, "unrelated": changed_other})
        self.assertEqual("reviewed", result["review_status"])

    def test_new_watched_evidence_requests_review(self):
        record = evidence("scenario-pass", "pass")
        value = claim(
            [{"id": "scenario-pass", "stance": "supports"}],
            watch={"issue_ids": ["drupal:3619127"]},
        )
        decision = decision_for(value, {"scenario-pass": record})
        new = evidence("scenario-new", "fail")
        result = evaluate_claim(
            value, decision, {"scenario-pass": record, "scenario-new": new},
            candidates=[record, new],
        )
        self.assertTrue(result["revalidation"]["required"])
        self.assertIn("new-evidence-available", result["revalidation"]["reasons"])

    def test_model_is_not_an_independent_reviewer(self):
        record = evidence("scenario-pass", "pass")
        value = claim([{"id": "scenario-pass", "stance": "supports"}])
        decision = decision_for(value, {"scenario-pass": record})
        decision["reviewer"] = "DeepSeek"
        with self.assertRaises(ClaimError):
            validate_decision(decision)

    def test_claim_cannot_carry_conformance(self):
        value = claim([{"id": "scenario-pass", "stance": "supports"}], conformance_result="supports")
        with self.assertRaises(ClaimError):
            validate_claims_document(
                {"target_id": "drupal-core-11.4.12", "claims": [value], "review_decisions": []},
                target=TARGET,
            )

    def test_synthetic_claim_cannot_describe_real_target(self):
        value = claim([{"id": "scenario-pass", "stance": "supports"}], synthetic=True)
        with self.assertRaises(ClaimError):
            validate_claims_document(
                {"target_id": "drupal-core-11.4.12", "claims": [value], "review_decisions": []},
                target=TARGET,
            )


class ClaimRegisterTests(unittest.TestCase):
    def test_register_counts_states_without_conformance(self):
        record = evidence("scenario-pass", "pass")
        document = {
            "target_id": "drupal-core-11.4.12",
            "claims": [claim([{"id": "scenario-pass", "stance": "supports"}])],
            "review_decisions": [],
        }
        register = build_claims_report(document, evidence_by_id={"scenario-pass": record})
        self.assertEqual(1, register["summary"]["claims"])
        self.assertEqual(0, register["summary"]["reviewed"])
        self.assertEqual(0, register["summary"]["formal_conformance_results"])
        self.assertIsNone(register["claims"][0]["conformance_result"])


if __name__ == "__main__":
    unittest.main()
