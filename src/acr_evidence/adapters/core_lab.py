"""Import executed evidence from Drupal Core Lab.

Core Lab already publishes a machine-readable Playwright result
(``results.json``, schema 2) beside each issue report. This adapter reads that
artifact instead of inventing a new export. It records what was tested, under
which environment, and how the result relates to each declared OpenACR target.

An import never becomes target verification. Even an exact commit match still
needs a reviewer to confirm the installation, scenario and limitations.
"""
import hashlib
import json
import re
from pathlib import Path

from ..evidence import attach_digests, sha256_json

SCHEMA_VERSION = "0.1.0"
CORE_LAB_SCHEMA = 2
SOURCE_ID = "drupal-core-lab"
VERDICTS = ("reproduced-and-fixed", "reproduced-not-fixed", "not-reproduced", "inconclusive")
REUSE_CLASSIFICATIONS = (
    "directly-applicable",
    "applicable-with-limitations",
    "requires-revalidation",
    "contextual-only",
    "inapplicable",
    "insufficiently-documented",
)
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")
SAFE_PATH_RE = re.compile(r"^[A-Za-z0-9._/-]+$")


class CoreLabError(ValueError):
    pass


def _require(condition, message):
    if not condition:
        raise CoreLabError(message)


def load_manifest(path):
    try:
        document = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise CoreLabError(f"Cannot read Core Lab import manifest: {exc}") from exc
    return document


def validate_manifest(document):
    _require(isinstance(document, dict), "Import manifest must be an object")
    source = document.get("source")
    _require(isinstance(source, dict), "Import manifest needs a source object")
    _require(source.get("id") == SOURCE_ID, f"source.id must be {SOURCE_ID!r}")
    repo = source.get("repository")
    _require(
        isinstance(repo, str) and repo.startswith("https://github.com/"),
        "source.repository must be an HTTPS GitHub URL",
    )
    _require(SHA_RE.match(str(source.get("revision") or "")), "source.revision must be a 40-character commit SHA")
    _require(isinstance(source.get("retrieved_at"), str), "source.retrieved_at is required")
    records = document.get("records")
    _require(isinstance(records, list) and records, "Import manifest needs at least one record")
    seen = set()
    for record in records:
        _require(isinstance(record, dict), "Each record must be an object")
        issue = record.get("issue_id")
        _require(
            isinstance(issue, str) and re.match(r"^drupal:\d+$", issue),
            "record.issue_id must look like 'drupal:<nid>'",
        )
        _require(issue not in seen, f"Duplicate imported issue {issue}")
        seen.add(issue)
        for field in ("artifact", "status_artifact"):
            value = record.get(field)
            _require(
                isinstance(value, str) and SAFE_PATH_RE.match(value) and ".." not in value,
                f"{field} must be a relative path inside the source repository",
            )
        for field in ("artifact_sha256", "status_sha256"):
            _require(DIGEST_RE.match(str(record.get(field) or "")), f"{field} must be a SHA-256 digest")
        documents = record.get("evidence_documents") or []
        _require(isinstance(documents, list), "evidence_documents must be a list")
        for item in documents:
            _require(isinstance(item, dict), "evidence_documents entries must be objects")
            _require(
                isinstance(item.get("path"), str) and SAFE_PATH_RE.match(item["path"]),
                "evidence document path must be relative",
            )
            _require(DIGEST_RE.match(str(item.get("sha256") or "")), "evidence document needs a SHA-256 digest")
        _require(
            record.get("review_status", "unreviewed") in ("unreviewed", "under-review", "reviewed"),
            "import review_status must be unreviewed, under-review or reviewed",
        )
        _require(
            isinstance(record.get("synthetic", False), bool),
            "record.synthetic must be a boolean",
        )
    return document


def _read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise CoreLabError(f"Cannot read Core Lab artifact {path}: {exc}") from exc


def _sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_artifacts(document, source_root):
    """Verify declared digests when a checkout of the source is available."""
    root = Path(source_root)
    for record in document["records"]:
        for field, path_field in (
            ("artifact_sha256", "artifact"),
            ("status_sha256", "status_artifact"),
        ):
            path = root / record[path_field]
            _require(path.is_file(), f"Missing source artifact {record[path_field]}")
            _require(
                _sha256_file(path) == record[field],
                f"Digest mismatch for {record[path_field]}",
            )
        for item in record.get("evidence_documents") or []:
            path = root / item["path"]
            _require(path.is_file(), f"Missing evidence document {item['path']}")
            _require(
                _sha256_file(path) == item["sha256"],
                f"Digest mismatch for {item['path']}",
            )
    return True


def _validate_results(results, issue_id):
    _require(isinstance(results, dict), "Core Lab results must be an object")
    _require(results.get("schema") == CORE_LAB_SCHEMA, f"Unsupported Core Lab result schema: {results.get('schema')!r}")
    _require(str(results.get("issue")) == issue_id.split(":")[-1], "Core Lab result is for a different issue")
    _require(results.get("verdict") in VERDICTS, f"Unknown Core Lab verdict {results.get('verdict')!r}")
    core = results.get("core") or {}
    _require(SHA_RE.match(str(core.get("commit") or "")), "Core Lab result has no tested core commit")
    environment = results.get("environment") or {}
    _require(isinstance(environment, dict) and environment.get("browser"), "Core Lab result has no browser environment")
    sides = results.get("sides") or {}
    _require(isinstance(sides.get("before"), dict) and isinstance(sides.get("after"), dict), "Core Lab result needs before and after sides")
    for side in ("before", "after"):
        runs = sides[side].get("runs") or {}
        _require(isinstance(runs, dict) and runs, f"Core Lab {side} side has no runs")
        _require("mouse" in runs or "keyboard" in runs, f"Core Lab {side} side has no input method")
    _require(isinstance(results.get("unexpected", 0), int), "unexpected count must be an integer")
    return results


def _state(runs, mode):
    run = (runs or {}).get(mode) or {}
    after = (run.get("afterUse") or {}).get("state")
    return after if isinstance(after, dict) else None


def _axe(runs):
    totals = []
    for mode in ("mouse", "keyboard"):
        run = (runs or {}).get(mode) or {}
        for stage in ("prepared", "afterUse"):
            axe = (run.get(stage) or {}).get("axe") or {}
            if isinstance(axe.get("total"), int):
                totals.append(axe["total"])
    return totals


def _methods(results):
    methods = ["browser-automation"]
    sides = results.get("sides") or {}
    if any("keyboard" in ((sides[side].get("runs") or {})) for side in sides):
        methods.append("keyboard-input")
    if any(_axe(sides[side].get("runs") or {}) for side in sides):
        methods.append("axe-core")
    if any("speech" in (sides[side] or {}) for side in sides):
        methods.append("virtual-screen-reader")
    return methods


def _installation(results):
    site = ((results.get("sides") or {}).get("after") or {}).get("site") or {}
    return {
        "drupal_version": site.get("drupal"),
        "php_version": site.get("php"),
        "profile": site.get("profile"),
        "themes": site.get("themes") or [],
        "theme": site.get("theme") or {},
        "enabled_modules": site.get("modules") or [],
        "language": (site.get("defaultLangcode") or "not-recorded"),
        "user_role": "not-recorded",
    }


def _patch_stack(results):
    recorded = (
        ((results.get("patchState") or {}).get("after") or {}).get("recorded") or {}
    )
    return {
        "base_commit": recorded.get("base"),
        "footprint": recorded.get("footprint"),
        "patches": [
            {"path": item.get("path"), "sha256": item.get("sha256")}
            for item in recorded.get("patches") or []
        ],
    }


def _record_id(results, artifact):
    browser = (results.get("environment") or {}).get("browser") or "browser"
    when = re.sub(r"[^0-9A-Za-z]+", "", str(results.get("when") or ""))[:15]
    viewport = (results.get("environment") or {}).get("viewport") or {}
    size = f"{viewport.get('width', 'x')}x{viewport.get('height', 'x')}"
    return f"core-lab:{results.get('issue')}:{when}:{browser}:{size}"


def _same_release_line(left, right):
    def line(value):
        match = re.match(r"^(\d+)\.(\d+)", str(value or ""))
        return match.groups() if match else None
    return bool(line(left) and line(left) == line(right))


def resolve_target(record, target):
    """Relate one imported result to a declared target.

    ``target_verified`` is always false here. The best outcome is
    ``applicable-with-limitations`` with ``target_verification.status`` set to
    ``pending-review``.
    """
    target_id = target.get("id") or target.get("assessment_id") or "unknown-target"
    target_commit = target.get("tag_commit") or target.get("commit")
    target_installation = target.get("installation") or {}
    tested_commit = (record.get("tested_source") or {}).get("commit")
    tested_installation = record.get("installation") or {}
    reasons = []
    result = {
        "target_id": target_id,
        "product": target.get("product"),
        "release": target.get("release"),
        "ref": target.get("ref"),
        "target_commit": target_commit,
        "tested_commit": tested_commit,
        "target_applicability": "not-established",
        "target_verified": False,
        "target_verification": {
            "status": "not-established",
            "reviewer": None,
            "reviewed_at": None,
        },
        "reuse_classification": "insufficiently-documented",
        "reasons": reasons,
    }
    if not target_commit:
        reasons.append("The target has no resolved commit, so exact source identity cannot be compared.")
        return result

    target_themes = target_installation.get("enabled_themes") or {}
    target_theme_names = set(target_installation.get("themes") or [])
    for value in target_themes.values():
        if value:
            target_theme_names.add(value)
    tested_themes = set(tested_installation.get("themes") or [])
    tested_theme = tested_installation.get("theme") or {}
    tested_admin = tested_theme.get("admin")
    if tested_admin and target_theme_names and tested_admin not in target_theme_names:
        result["reuse_classification"] = "inapplicable"
        reasons.append(
            f"The tested administration theme {tested_admin!r} is not enabled in {target_id}."
        )
        return result

    if tested_commit == target_commit:
        profile_match = (
            not target_installation.get("profile")
            or target_installation.get("profile") == tested_installation.get("profile")
        )
        theme_match = (
            not target_themes
            or all(
                not value or value in tested_themes
                for value in target_themes.values()
            )
        )
        if profile_match and theme_match:
            result["reuse_classification"] = "applicable-with-limitations"
            reasons.append(
                "The tested core commit matches the target commit and the declared profile/theme "
                "configuration is compatible; a human must still confirm the scenario, environment "
                "and limitations before this becomes target verification."
            )
        else:
            result["reuse_classification"] = "requires-revalidation"
            reasons.append(
                "The core commit matches, but the installation profile or theme configuration differs "
                "from the declared target."
            )
        return result

    target_release = target.get("release") or target.get("ref")
    if _same_release_line(record.get("release"), target_release):
        reasons.append(
            "The result was executed on a different commit in the same release line; behaviour must "
            "be re-executed on the exact target commit and configuration."
        )
    else:
        reasons.append(
            "The result was executed on a different release line. The scenario and method can inform "
            "this target, but the behaviour must be re-executed on the exact target commit and "
            "configuration before it is treated as target evidence."
        )
    result["reuse_classification"] = "requires-revalidation"
    if tested_installation.get("profile") and target_installation.get("profile") and (
        tested_installation["profile"] != target_installation["profile"]
    ):
        reasons.append(
            f"Installation profiles differ: tested {tested_installation['profile']!r}, "
            f"target {target_installation['profile']!r}."
        )
    return result


def build_record(entry, source, targets, source_root=None):
    artifact_path = Path(source_root) / entry["artifact"] if source_root else Path(entry["artifact"])
    results = _read_json(artifact_path)
    _validate_results(results, entry["issue_id"])
    if source_root:
        _require(_sha256_file(artifact_path) == entry["artifact_sha256"], "Result artifact digest mismatch")

    environment = results.get("environment") or {}
    sides = results.get("sides") or {}
    observed = {}
    for side in ("before", "after"):
        observed[side] = {
            mode: _state(sides[side].get("runs") or {}, mode)
            for mode in ("mouse", "keyboard")
            if _state(sides[side].get("runs") or {}, mode) is not None
        }
    axe_totals = {side: _axe(sides[side].get("runs") or {}) for side in ("before", "after")}
    limitations = list(entry.get("limitations") or [])
    if not entry.get("limitations"):
        limitations = [
            "Imported from Drupal Core Lab; not executed by OpenACR Release Evidence.",
            "The scenario covers the recorded browser, viewport, theme and profile only.",
        ]
    if not environment.get("assistiveTechnology"):
        limitations.append("No real screen-reader pass is recorded in the machine-readable result.")

    record = {
        "id": _record_id(results, entry["artifact"]),
        "evidence_type": "executed-behavioural-scenario",
        "source_id": source["id"],
        "source_repository": source["repository"],
        "source_revision": source["revision"],
        "source_url": f"{source['repository']}/blob/{source['revision']}/{entry['artifact']}",
        "source_status_url": f"{source['repository']}/blob/{source['revision']}/{entry['status_artifact']}",
        "artifact": {"path": entry["artifact"], "sha256": entry["artifact_sha256"]},
        "status_artifact": {"path": entry["status_artifact"], "sha256": entry["status_sha256"]},
        "evidence_documents": entry.get("evidence_documents") or [],
        "issue_id": entry["issue_id"],
        "source_issue_url": f"https://www.drupal.org/project/drupal/issues/{entry['issue_id'].split(':')[-1]}",
        "criterion": entry.get("criterion"),
        "criterion_candidates": entry.get("criterion_candidates") or ([entry["criterion"]] if entry.get("criterion") else []),
        "tested_source": {
            "repository": (results.get("core") or {}).get("url"),
            "commit": (results.get("core") or {}).get("commit"),
            "commit_short": (results.get("core") or {}).get("commit", "")[:8],
            "date": results.get("commits", {}).get("after"),
        },
        "product": "Drupal Core",
        "release": entry.get("tested_release") or "not-recorded",
        "installation": _installation(results),
        "environment": {
            "browser": environment.get("browser"),
            "browser_version": environment.get("browserVersion"),
            "os": environment.get("os"),
            "viewport": environment.get("viewport"),
            "color_scheme": environment.get("colorScheme"),
            "forced_colors": environment.get("forcedColors"),
            "assistive_technology": environment.get("assistiveTechnology") or [],
        },
        "scenario": {
            "id": results.get("variant"),
            "version": results.get("schema"),
            "executed_at": results.get("when"),
            "input_methods": sorted((sides.get("after") or {}).get("runs") or {}),
        },
        "patch_stack": _patch_stack(results),
        "expected": entry.get("expected") or "Recorded in the source report, not inferred by this importer.",
        "observed": observed,
        "assertions": {
            "verdict": results.get("verdict"),
            "unexpected": results.get("unexpected", 0),
            "axe_violations": axe_totals,
            "javascript_errors": {
                side: len((sides.get(side) or {}).get("jsErrors") or [])
                for side in ("before", "after")
            },
        },
        "outcome": results.get("verdict"),
        "methods": _methods(results),
        "regression_sensitivity": entry.get("regression_sensitivity") or {
            "status": "not-recorded",
            "note": "No regression-test sensitivity result is recorded in the import manifest.",
        },
        "limitations": limitations,
        "executed_by_source": True,
        "executed_here": False,
        "review_status": entry.get("review_status", "unreviewed"),
        "synthetic": bool(entry.get("synthetic", False)),
        "targets": {
            target.get("id") or target.get("assessment_id"): resolve_target(
                {
                    "tested_source": {"commit": (results.get("core") or {}).get("commit")},
                    "installation": _installation(results),
                    "release": entry.get("tested_release") or "not-recorded",
                },
                target,
            )
            for target in targets
        },
    }
    return attach_digests(record)


def build_import(document, targets=None, source_root=None):
    validate_manifest(document)
    if source_root:
        verify_artifacts(document, source_root)
    source = document["source"]
    records = [
        build_record(entry, source, targets or [], source_root=source_root)
        for entry in document["records"]
    ]
    by_reuse = {}
    for record in records:
        for resolution in record["targets"].values():
            by_reuse[resolution["reuse_classification"]] = (
                by_reuse.get(resolution["reuse_classification"], 0) + 1
            )
    artifact = {
        "schema_version": SCHEMA_VERSION,
        "artifact_type": "external-behavioural-evidence-import",
        "source": {
            "id": source["id"],
            "repository": source["repository"],
            "revision": source["revision"],
            "retrieved_at": source["retrieved_at"],
        },
        "disclaimer": (
            "Imported external execution evidence. It never becomes target verification or a "
            "conformance result without an explicit, bound human review."
        ),
        "summary": {
            "records": len(records),
            "executed_by_source": sum(1 for record in records if record["executed_by_source"]),
            "synthetic": sum(1 for record in records if record["synthetic"]),
            "target_resolutions": by_reuse,
            "target_verified": 0,
        },
        "records": records,
    }
    artifact["evidence_digest"] = sha256_json(artifact)
    return artifact


def targets_from_config(config_path, reports_dir="reports"):
    """Read declared targets from the policy file and any committed reports."""
    config = _read_json(config_path)
    out = []
    for item in config.get("targets") or []:
        manifest_path = Path(item["manifest"])
        manifest = _read_json(manifest_path) if manifest_path.exists() else {}
        report_path = Path(reports_dir) / item["id"] / "evidence.json"
        target = {}
        if report_path.exists():
            target = (_read_json(report_path).get("target") or {})
        out.append({
            "id": item["id"],
            "product": target.get("product") or manifest.get("product"),
            "release": target.get("release") or manifest.get("release"),
            "ref": target.get("ref") or item.get("ref") or manifest.get("ref"),
            "ref_type": target.get("ref_type") or item.get("ref_type") or "tag",
            "tag_commit": target.get("tag_commit"),
            "installation": manifest.get("installation") or {},
            "synthetic": bool(manifest.get("synthetic")),
        })
    return out
