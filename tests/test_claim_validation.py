import unittest

from acr_evidence.claim_validation import material_numbers, validate_claims_citations
from acr_evidence.evidence import attach_digests

TARGET = "drupal-core-11.4.12"


def record(identifier="scenario-1", **overrides):
    value = {
        "id": identifier,
        "evidence_type": "executed-behavioural-scenario",
        "issue_id": "drupal:1",
        "criterion": "3.3.3",
        "notes": "The sidebar opened and focus moved to the URL alias field.",
        "targets": {TARGET: {"reuse_classification": "requires-revalidation"}},
        "synthetic": False,
    }
    value.update(overrides)
    return attach_digests(value)


def claim(**overrides):
    value = {
        "claim_id": "claim-1",
        "criterion": "3.3.3",
        "assessment_target": TARGET,
        "component_scope": "authoring-tool",
        "claim": "The sidebar opened in the tested configuration.",
        "evidence_refs": [{"id": "scenario-1", "stance": "supports"}],
        "coverage": {"method": "executed-browser"},
        "limitations": ["One browser"],
        "review_status": "unreviewed",
        "conformance_result": None,
        "synthetic": False,
    }
    value.update(overrides)
    return value


def document(claim_value):
    return {"target_id": TARGET, "claims": [claim_value], "review_decisions": []}


ANALYSIS = {
    "findings": [
        {"issue_id": "drupal:1", "wcag_candidates": ["3.3.3"], "applicability": "likely-affected", "surface": {"surface": "authoring"}},
        {"issue_id": "drupal:2", "wcag_candidates": ["3.3.3"], "applicability": "unknown", "surface": {"surface": "web"}},
    ]
}


class NumberTests(unittest.TestCase):
    def test_material_numbers_ignore_versions_and_criteria(self):
        values = material_numbers("WCAG 3.3.3 on 11.4.12 with commit aa556ff1 at 480 by 900.")
        self.assertEqual([], values)

    def test_undeclared_number_is_rejected(self):
        result = validate_claims_citations(
            document(claim(claim="The sidebar opened in 7 tested configurations.")),
            ANALYSIS,
            {"scenario-1": record()},
        )
        self.assertFalse(result["ok"])
        self.assertTrue(any(item["kind"] == "undeclared-number" for item in result["problems"]))

    def test_percentage_is_a_material_number(self):
        result = validate_claims_citations(
            document(claim(claim="The failure rate fell by 50%.")),
            ANALYSIS,
            {"scenario-1": record()},
        )
        self.assertFalse(result["ok"])
        self.assertTrue(any(item["kind"] == "undeclared-number" for item in result["problems"]))

    def test_declared_count_is_recomputed(self):
        value = claim(
            claim="The sidebar opened; 2 findings match this criterion.",
            numbers=[{
                "value": 2,
                "label": "findings tagged 3.3.3",
                "derivation": {"kind": "finding-count", "where": {"criterion": "3.3.3"}},
            }],
        )
        result = validate_claims_citations(document(value), ANALYSIS, {"scenario-1": record()})
        self.assertTrue(result["ok"], result["problems"])

    def test_wrong_denominator_is_rejected(self):
        value = claim(
            claim="The sidebar opened; 1 finding matches this criterion.",
            numbers=[{
                "value": 1,
                "label": "findings tagged 3.3.3",
                "derivation": {"kind": "finding-count", "where": {"criterion": "3.3.3"}},
            }],
        )
        result = validate_claims_citations(document(value), ANALYSIS, {"scenario-1": record()})
        self.assertFalse(result["ok"])
        self.assertTrue(any(item["kind"] == "wrong-count" for item in result["problems"]))


class CitationTests(unittest.TestCase):
    def test_quotation_must_appear_in_cited_evidence(self):
        value = claim(quotes=[{
            "text": "The sidebar opened and focus moved",
            "evidence_id": "scenario-1",
        }])
        result = validate_claims_citations(document(value), ANALYSIS, {"scenario-1": record()})
        self.assertTrue(result["ok"], result["problems"])

    def test_invented_quotation_is_rejected(self):
        value = claim(quotes=[{
            "text": "The sidebar opened and focus moved to the field in Firefox",
            "evidence_id": "scenario-1",
        }])
        result = validate_claims_citations(document(value), ANALYSIS, {"scenario-1": record()})
        self.assertFalse(result["ok"])
        self.assertTrue(any(item["kind"] == "invented-quotation" for item in result["problems"]))

    def test_support_cannot_come_from_inapplicable_evidence(self):
        value = claim()
        evidence = record(targets={TARGET: {"reuse_classification": "inapplicable"}})
        result = validate_claims_citations(document(value), ANALYSIS, {"scenario-1": evidence})
        self.assertFalse(result["ok"])
        self.assertTrue(any(item["kind"] == "inapplicable-support" for item in result["problems"]))

    def test_synthetic_evidence_in_real_claim_is_rejected(self):
        evidence = record(synthetic=True)
        result = validate_claims_citations(document(claim()), ANALYSIS, {"scenario-1": evidence})
        self.assertFalse(result["ok"])
        self.assertTrue(any(item["kind"] == "synthetic-evidence" for item in result["problems"]))

    def test_claim_for_a_different_target_is_rejected(self):
        analysis = {"target": {"assessment_id": "drupal-core-10.6.21"}, "findings": []}
        result = validate_claims_citations(document(claim()), analysis, {"scenario-1": record()})
        self.assertFalse(result["ok"])
        self.assertTrue(any(item["kind"] == "claim-structure" for item in result["problems"]))

    def test_conformance_language_is_rejected(self):
        result = validate_claims_citations(
            document(claim(claim="The product conforms with criterion 3.3.3.")),
            ANALYSIS,
            {"scenario-1": record()},
        )
        self.assertFalse(result["ok"])
        self.assertTrue(any(item["kind"] == "claim-structure" for item in result["problems"]))


if __name__ == "__main__":
    unittest.main()
