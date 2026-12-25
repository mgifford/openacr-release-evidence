"""Shared helpers for evidence identity.

Evidence records are imported from other projects. They keep two digests:

- ``material_digest`` covers the fields that can change the meaning of a
  finding (tested revision, environment, observation, result, limitations).
- ``content_digest`` covers the whole published record.

A review is bound to the material digest, so whitespace or retrieval-time
changes alone do not invalidate it. A material change does.
"""
import hashlib
import json
from pathlib import Path

# Retrieval and generation metadata does not change what was observed.
VOLATILE_KEYS = frozenset({
    "generated_at",
    "content_digest",
    "material_digest",
    "formatting_digest",
    "fetched_at",
    "retrieved_at",
    "imported_at",
    "source_retrieved_at",
    "raw",
    "raw_ref",
})


def sha256_json(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def material_view(record):
    """Fields that carry the meaning of the evidence.

    A record may declare ``material_fields`` when its producer knows that some
    fields are presentational. Without that declaration every non-volatile
    field is material, which is the conservative default.
    """
    declared = record.get("material_fields")
    if isinstance(declared, list) and declared:
        return {key: record.get(key) for key in declared}
    return {key: value for key, value in record.items() if key not in VOLATILE_KEYS}


def material_digest(record):
    return sha256_json(material_view(record))


def content_digest(record):
    return sha256_json(
        {key: value for key, value in record.items() if key not in {"content_digest"}}
    )


def attach_digests(record):
    record = dict(record)
    record["material_digest"] = material_digest(record)
    record["content_digest"] = content_digest(record)
    return record


def load_json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def load_evidence_records(paths, artifact_type=None):
    """Load evidence records from import artifacts, keyed by ``id``.

    Later duplicates are ignored: evidence identifiers must be stable and
    unique. Callers that need precedence should merge explicitly.
    """
    records = {}
    for path in paths or []:
        document = load_json(path, {}) or {}
        if artifact_type and document.get("artifact_type") != artifact_type:
            continue
        for record in document.get("records") or []:
            identifier = record.get("id")
            if identifier and identifier not in records:
                records[identifier] = record
    return records


def evidence_text(record):
    """Text a quotation may be checked against, from a record's own fields."""
    parts = [
        record.get("claim"),
        record.get("summary"),
        record.get("expected"),
        record.get("notes"),
    ]
    observed = record.get("observed")
    if isinstance(observed, dict):
        for value in observed.values():
            if isinstance(value, str):
                parts.append(value)
            elif isinstance(value, dict):
                parts.extend(str(item) for item in value.values() if isinstance(item, str))
    parts.extend(str(item) for item in record.get("limitations") or [] if isinstance(item, str))
    return "\n".join(part for part in parts if part)
