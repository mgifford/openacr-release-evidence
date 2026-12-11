"""External reproduction evidence, kept separate from target verification.

Two kinds of record are supported:

- imported, executed scenarios from Drupal Core Lab's machine-readable
  ``results.json`` (see ``adapters/core_lab.py``); and
- the older curated ``config/reproduction-sources.json`` list.

Neither claims that a reproduction was performed on the selected OpenACR
target, and neither becomes a conformance result. Target compatibility is
resolved explicitly; the conservative default remains ``not-established``.
"""
import json
from pathlib import Path

from .adapters.core_lab import resolve_target
from .evidence import load_json

SCHEMA_VERSION = "0.1.0"
SOURCE_PATH = Path(__file__).resolve().parents[2] / "config" / "reproduction-sources.json"
IMPORT_ROOT = Path(__file__).resolve().parents[2] / "data" / "evidence-imports"


def load_sources(path=None):
    data = load_json(path or SOURCE_PATH, None)
    if not isinstance(data, dict):
        return {"records": []}
    return data


def _import_paths(paths=None):
    if paths is not None:
        return list(paths)
    if IMPORT_ROOT.exists():
        return sorted(IMPORT_ROOT.glob("**/*.json"))
    return []


def _import_entries(analysis, paths):
    findings = {finding.get("issue_id"): finding for finding in analysis.get("findings") or []}
    target = dict(analysis.get("target") or {})
    assessment = analysis.get("assessment") or {}
    target.setdefault("id", target.get("assessment_id") or assessment.get("id"))
    target.setdefault("installation", assessment.get("installation") or {})
    entries = []
    for path in paths:
        document = load_json(path, {}) or {}
        if document.get("artifact_type") != "external-behavioural-evidence-import":
            continue
        for record in document.get("records") or []:
            issue_id = record.get("issue_id")
            finding = findings.get(issue_id)
            resolution = (record.get("targets") or {}).get(target.get("id"))
            if resolution is None:
                resolution = resolve_target(record, target)
            entries.append({
                "record_type": "executed-scenario",
                "issue_id": issue_id,
                "in_active_collection": bool(finding),
                "issue_url": (finding or {}).get("source_url") or record.get("source_issue_url"),
                "issue_title": (finding or {}).get("title"),
                "source": "Drupal Core Lab",
                "source_repository": record.get("source_repository"),
                "source_revision": record.get("source_revision"),
                "source_url": record.get("source_url"),
                "source_core_commit": (record.get("tested_source") or {}).get("commit"),
                "source_verified_at": (record.get("scenario") or {}).get("executed_at"),
                "source_result": record.get("outcome") or "not-recorded",
                "source_scope": (
                    "Executed by Drupal Core Lab against its own pinned environment; "
                    "not executed by OpenACR Release Evidence."
                ),
                "methods": record.get("methods") or [],
                "limitations": "; ".join(record.get("limitations") or []) or None,
                "environment": record.get("environment"),
                "installation": record.get("installation"),
                "scenario": record.get("scenario"),
                "regression_sensitivity": record.get("regression_sensitivity"),
                "evidence_digest": record.get("material_digest"),
                "target_applicability": resolution.get("target_applicability", "not-established"),
                "target_verified": False,
                "target_scope_note": " ".join(resolution.get("reasons") or []),
                "reuse_classification": resolution.get("reuse_classification"),
                "target_verification": resolution.get("target_verification"),
                "review_status": record.get("review_status") or "unreviewed",
                "conformance_result": None,
            })
    return entries


def _configured_entries(analysis, sources):
    findings = {finding.get("issue_id"): finding for finding in analysis.get("findings") or []}
    entries = []
    for record in sources.get("records") or []:
        issue_id = record.get("issue_id")
        finding = findings.get(issue_id)
        entries.append({
            "record_type": "curated-source-record",
            "issue_id": issue_id,
            "in_active_collection": bool(finding),
            "issue_url": (finding or {}).get("source_url"),
            "issue_title": (finding or {}).get("title"),
            "source": sources.get("source") or "Drupal Core Lab",
            "source_url": record.get("source_url"),
            "source_core_commit": record.get("source_core_commit"),
            "source_verified_at": record.get("source_verified_at"),
            "source_result": record.get("source_result") or "not-recorded",
            "source_scope": record.get("source_scope"),
            "methods": record.get("methods") or [],
            "limitations": record.get("limitations"),
            "target_applicability": "not-established",
            "target_verified": False,
            "target_scope_note": "External Core Lab evidence; not reproduced on the selected OpenACR target.",
            "reuse_classification": "insufficiently-documented",
            "review_status": record.get("review_status") or "unreviewed",
            "conformance_result": None,
        })
    return entries


def build_reproduction_evidence(analysis, source_path=None, import_paths=None):
    sources = load_sources(source_path)
    imported = _import_entries(analysis, _import_paths(import_paths))
    configured = _configured_entries(analysis, sources)
    entries = imported + configured
    entries.sort(key=lambda item: (item.get("issue_id") or "", item.get("record_type") or ""))
    by_reuse = {}
    for item in imported:
        key = item.get("reuse_classification") or "insufficiently-documented"
        by_reuse[key] = by_reuse.get(key, 0) + 1
    return {
        "schema_version": SCHEMA_VERSION,
        "artifact_type": "reproduction-evidence-ledger",
        "target_id": (analysis.get("target") or {}).get("assessment_id"),
        "release": (analysis.get("target") or {}).get("release"),
        "source_repository": sources.get("source_repository"),
        "disclaimer": (
            "External reproduction and executed-scenario evidence only. It does not verify the "
            "selected target and does not establish conformance."
        ),
        "summary": {
            "records": len(entries),
            "executed_scenarios": len(imported),
            "curated_source_records": len(configured),
            "in_active_collection": sum(1 for item in entries if item["in_active_collection"]),
            "target_verified": 0,
            "external_only": sum(1 for item in entries if item["in_active_collection"]),
            "by_reuse_classification": dict(sorted(by_reuse.items())),
        },
        "entries": entries,
    }
