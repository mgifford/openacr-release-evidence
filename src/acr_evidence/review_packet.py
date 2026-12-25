"""Build a deterministic human-review packet for recorded claims.

A packet is a request for review. It does not contain a reviewer decision and it
does not mark anything reviewed. The decision template is deliberately invalid
until a named person fills it in and binds it to the evidence digests.
"""
import json
from pathlib import Path

from .criterion_claims import (
    REVIEW_STATUSES,
    STANCES,
    build_claims_report,
    claim_digest,
    load_claims_document,
    validate_claims_document,
)
from .evidence import content_digest, material_digest, sha256_json

SCHEMA_VERSION = "0.1.0"

DECISION_OPTIONS = ("reviewed", "rejected", "contested", "insufficient-evidence")

REVALIDATION_OPTIONS = (
    "new-contradictory-evidence",
    "browser-change",
    "assistive-technology-change",
    "scenario-change",
    "new-target-release",
    "dependency-change",
    "theme-change",
    "standards-mapping-change",
    "scope-change",
)


def _claim_questions(claim, evidence):
    questions = [
        "Does the claim state exactly what the cited evidence established, without widening it to the criterion?",
        "Is the declared coverage sufficient for the wording, including browser, assistive technology and user preference?",
        "Are the limitations complete enough for a reader who will not open the source artifact?",
    ]
    if any(ref.get("stance") == "challenges" for ref in claim.get("evidence_refs") or []):
        questions.append("What resolves the challenging observation, and is the challenged condition equivalent?")
    if any(ref.get("stance") == "insufficient-evidence" for ref in claim.get("evidence_refs") or []):
        questions.append("What evidence would be needed before this claim could become a positive observation?")
    for item in evidence:
        compatibility = item.get("compatibility") or {}
        classification = compatibility.get("reuse_classification")
        if classification and classification not in ("directly-applicable", "applicable-with-limitations"):
            questions.append(
                f"Evidence {item['id']} is classified {classification} for this target. "
                "Is that acceptable for the claim as worded, or must the scenario be re-executed?"
            )
        environment = item.get("environment") or {}
        if not environment.get("assistive_technology"):
            questions.append(
                f"Evidence {item['id']} records no real assistive-technology session. "
                "Does the claim rely only on browser automation or a virtual screen reader?"
            )
    return questions


def _evidence_summary(record, target_id):
    resolution = (record.get("targets") or {}).get(target_id) or {}
    return {
        "id": record.get("id"),
        "issue_id": record.get("issue_id"),
        "evidence_type": record.get("evidence_type"),
        "source_id": record.get("source_id"),
        "source_repository": record.get("source_repository"),
        "source_revision": record.get("source_revision"),
        "source_url": record.get("source_url"),
        "tested_source": record.get("tested_source"),
        "product": record.get("product"),
        "release": record.get("release"),
        "installation": record.get("installation"),
        "environment": record.get("environment"),
        "scenario": record.get("scenario"),
        "outcome": record.get("outcome"),
        "observed": record.get("observed"),
        "assertions": record.get("assertions"),
        "regression_sensitivity": record.get("regression_sensitivity"),
        "limitations": record.get("limitations") or [],
        "executed_by_source": record.get("executed_by_source"),
        "executed_here": record.get("executed_here"),
        "review_status": record.get("review_status"),
        "material_digest": material_digest(record),
        "content_digest": content_digest(record),
        "compatibility": resolution,
    }


def build_packet(analysis, claims_document, evidence_by_id, target=None):
    target = target or (analysis.get("target") or {})
    target_id = target.get("assessment_id") or (analysis.get("assessment") or {}).get("id")
    validate_claims_document(
        claims_document,
        evidence_by_id=evidence_by_id,
        target={**target, "assessment_id": target_id, "synthetic": (analysis.get("assessment") or {}).get("synthetic", False)},
    )
    claims = claims_document.get("claims") or []
    packet_claims = []
    all_evidence = {}
    decisions = []
    for claim in claims:
        refs = []
        for ref in claim.get("evidence_refs") or []:
            record = evidence_by_id[ref["id"]]
            summary = _evidence_summary(record, target_id)
            cited = dict(summary)
            cited["stance"] = ref.get("stance")
            cited["note"] = ref.get("note")
            refs.append(cited)
            aggregate = all_evidence.setdefault(
                summary["id"], dict(summary, cited_by=[])
            )
            aggregate["cited_by"].append({
                "claim_id": claim.get("claim_id"),
                "stance": ref.get("stance"),
            })
        packet_claims.append({
            "claim_id": claim.get("claim_id"),
            "criterion": claim.get("criterion"),
            "assessment_target": claim.get("assessment_target"),
            "component_scope": claim.get("component_scope"),
            "surface": claim.get("surface"),
            "claim": claim.get("claim"),
            "scope": claim.get("scope"),
            "coverage": claim.get("coverage"),
            "limitations": claim.get("limitations") or [],
            "claim_digest": claim_digest(claim),
            "evidence": refs,
            "questions": _claim_questions(claim, refs),
            "review_status": claim.get("review_status") or "unreviewed",
            "conformance_result": None,
        })
        decisions.append({
            "decision_id": "REPLACE-WITH-A-STABLE-ID",
            "claim_id": claim.get("claim_id"),
            "decision": "REPLACE-WITH-ONE-OF: " + ", ".join(DECISION_OPTIONS),
            "reviewer": "REPLACE-WITH-A-NAMED-HUMAN-REVIEWER",
            "reviewed_at": "YYYY-MM-DD",
            "rationale": "REPLACE WITH THE REVIEW RATIONALE",
            "limitations": [],
            "outstanding_questions": [],
            "revalidation_triggers": list(REVALIDATION_OPTIONS[:4]),
            "binding": {
                "claim_digest": claim_digest(claim),
                "evidence_digests": {
                    ref["id"]: ref["material_digest"] for ref in refs
                },
                "evidence_content_digests": {
                    ref["id"]: ref["content_digest"] for ref in refs
                },
            },
        })
    return {
        "schema_version": SCHEMA_VERSION,
        "artifact_type": "claim-review-request",
        "target_id": target_id,
        "product": (analysis.get("assessment") or {}).get("product") or target.get("product"),
        "release": target.get("release"),
        "generated_from": analysis.get("generated_at"),
        "disclaimer": (
            "Review request only. No decision is recorded, no reviewer is named and no "
            "conformance result is assigned. The decision template is invalid until a named "
            "human edits it and binds it to the listed evidence digests."
        ),
        "claims": packet_claims,
        "evidence": sorted(all_evidence.values(), key=lambda item: item.get("id") or ""),
        "review_questions": sorted({
            question for claim in packet_claims for question in claim["questions"]
        }),
        "decision_template": {"review_decisions": decisions},
        "allowed_review_states": list(REVIEW_STATUSES),
        "allowed_stances": list(STANCES),
    }


def render_markdown(packet):
    def cell(value):
        return str(value if value is not None else "").replace("|", "\\|").replace("\n", " ")

    lines = [
        f"# Review request: {packet['product']} {packet['release']}",
        "",
        f"**Target:** `{packet['target_id']}`  ",
        f"**Claim count:** {len(packet['claims'])}  ",
        "**Status:** review requested — no decision recorded  ",
        "**Conformance result:** none",
        "",
        packet["disclaimer"],
        "",
        "## Claims to review",
        "",
        "| Claim | Criterion | Scope | Narrow observation | Review state |",
        "| --- | --- | --- | --- | --- |",
    ]
    for claim in packet["claims"]:
        lines.append(
            f"| `{cell(claim['claim_id'])}` | {cell(claim['criterion'])} | "
            f"{cell(claim['component_scope'])} | {cell(claim['claim'])} | "
            f"{cell(claim['review_status'])} |"
        )
    lines.extend(["", "## Evidence", ""])
    for item in packet["evidence"]:
        compatibility = item.get("compatibility") or {}
        lines.extend([
            f"### `{item['id']}`",
            "",
            "- Cited by: " + ", ".join(
                f"`{entry['claim_id']}` ({entry['stance']})"
                for entry in item.get("cited_by") or []
            ),
            f"- Issue: [{item.get('issue_id')}](https://www.drupal.org/project/drupal/issues/{str(item.get('issue_id')).split(':')[-1]})",
            f"- Source: `{item.get('source_repository')}` at `{item.get('source_revision')}`",
            f"- Tested commit: `{(item.get('tested_source') or {}).get('commit')}`",
            f"- Outcome: `{item.get('outcome')}`",
            f"- Target compatibility: `{compatibility.get('reuse_classification')}`",
            f"- Target verified: `{str(compatibility.get('target_verified', False)).lower()}`",
            f"- Material digest: `{item.get('material_digest')}`",
            f"- Content digest: `{item.get('content_digest')}`",
            f"- Limitations: {'; '.join(item.get('limitations') or []) or 'none recorded'}",
            "",
        ])
    lines.extend(["## Questions for the reviewer", ""])
    lines.extend(f"- {question}" for question in packet["review_questions"])
    lines.extend([
        "",
        "## How to record a decision",
        "",
        "Copy `decision-template.json`, replace every `REPLACE-*` value and `YYYY-MM-DD`, "
        "then add the completed decision to the target's claims document. Do not change the "
        "binding digests unless the evidence or claim changed.",
        "",
        "Allowed decisions: " + ", ".join(f"`{item}`" for item in DECISION_OPTIONS) + ".",
        "",
        "A decision that the evidence is insufficient is still a review. It does not become "
        "`Supports`, and it does not make the report publishable by itself.",
        "",
    ])
    return "\n".join(lines)


def write_packet(packet, output_dir):
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / "review-packet.json").write_text(
        json.dumps(packet, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (output / "review-packet.md").write_text(render_markdown(packet), encoding="utf-8")
    (output / "decision-template.json").write_text(
        json.dumps(packet["decision_template"], indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return output


def packet_digest(packet):
    return sha256_json({key: value for key, value in packet.items() if key != "packet_digest"})


def load_packet_inputs(analysis_path, claims_path=None, evidence_paths=None):
    from .criterion_evidence import load_import_evidence
    from .evidence import load_json

    analysis = load_json(analysis_path, {})
    target_id = (analysis.get("target") or {}).get("assessment_id") or (analysis.get("assessment") or {}).get("id")
    document = load_claims_document(target_id, claims_path)
    evidence = load_import_evidence(evidence_paths)
    return analysis, document, evidence
