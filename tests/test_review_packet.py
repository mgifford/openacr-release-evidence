import json
import tempfile
import unittest
from pathlib import Path

from acr_evidence.criterion_claims import ClaimError, claim_digest, validate_decision
from acr_evidence.evidence import load_evidence_records, material_digest
from acr_evidence.review_packet import (
    build_packet,
    packet_digest,
    render_markdown,
    write_packet,
)

ROOT = Path(__file__).resolve().parents[1]
ANALYSIS = json.loads((ROOT / "reports" / "drupal-core-11.4.12" / "evidence.json").read_text(encoding="utf-8"))
CLAIMS = json.loads((ROOT / "data" / "criterion-claims" / "drupal-core-11.4.12.json").read_text(encoding="utf-8"))
EVIDENCE = load_evidence_records(
    [ROOT / "data" / "evidence-imports" / "core-lab" / "import.json"],
    artifact_type="external-behavioural-evidence-import",
)


class ReviewPacketTests(unittest.TestCase):
    def test_packet_is_a_request_not_a_decision(self):
        packet = build_packet(ANALYSIS, CLAIMS, EVIDENCE)
        self.assertEqual(2, len(packet["claims"]))
        self.assertEqual(1, len(packet["evidence"]))
        self.assertEqual("claim-review-request", packet["artifact_type"])
        for claim in packet["claims"]:
            self.assertEqual("unreviewed", claim["review_status"])
            self.assertIsNone(claim["conformance_result"])
        self.assertIn("review requested — no decision recorded", render_markdown(packet))
        cited = packet["evidence"][0]["cited_by"]
        self.assertEqual({"supports", "insufficient-evidence"}, {item["stance"] for item in cited})

    def test_decision_template_is_deliberately_invalid(self):
        packet = build_packet(ANALYSIS, CLAIMS, EVIDENCE)
        decision = packet["decision_template"]["review_decisions"][0]
        with self.assertRaises(ClaimError):
            validate_decision(decision)

    def test_binding_digests_match_the_claim_and_evidence(self):
        packet = build_packet(ANALYSIS, CLAIMS, EVIDENCE)
        claim = packet["claims"][0]
        decision = packet["decision_template"]["review_decisions"][0]
        self.assertEqual(claim["claim_digest"], decision["binding"]["claim_digest"])
        source = CLAIMS["claims"][0]
        self.assertEqual(claim_digest(source), claim["claim_digest"])
        for identifier, digest in decision["binding"]["evidence_digests"].items():
            self.assertEqual(material_digest(EVIDENCE[identifier]), digest)

    def test_packet_is_deterministic(self):
        first = build_packet(ANALYSIS, CLAIMS, EVIDENCE)
        second = build_packet(ANALYSIS, CLAIMS, EVIDENCE)
        self.assertEqual(packet_digest(first), packet_digest(second))

    def test_packet_files_are_written(self):
        packet = build_packet(ANALYSIS, CLAIMS, EVIDENCE)
        with tempfile.TemporaryDirectory() as folder:
            write_packet(packet, folder)
            for name in ("review-packet.json", "review-packet.md", "decision-template.json"):
                self.assertTrue((Path(folder) / name).is_file())


if __name__ == "__main__":
    unittest.main()
