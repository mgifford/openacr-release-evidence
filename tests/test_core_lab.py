import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from acr_evidence.adapters.core_lab import (
    CoreLabError,
    build_import,
    resolve_target,
    validate_manifest,
)

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "core_lab"
COMMITTED_IMPORT = ROOT / "data" / "evidence-imports" / "core-lab" / "import.json"
COMMITTED_MANIFEST = ROOT / "data" / "evidence-imports" / "core-lab" / "3619127.json"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def document(root=FIXTURE):
    return {
        "schema_version": "0.1.0",
        "source": {
            "id": "drupal-core-lab",
            "repository": "https://github.com/mgifford/drupal-core-lab",
            "revision": "a" * 40,
            "retrieved_at": "2026-12-09",
        },
        "records": [{
            "issue_id": "drupal:9999999",
            "artifact": "results.json",
            "artifact_sha256": sha(root / "results.json"),
            "status_artifact": "status.json",
            "status_sha256": sha(root / "status.json"),
            "evidence_documents": [{
                "path": "REPRODUCE.md",
                "sha256": sha(root / "REPRODUCE.md"),
            }],
            "criterion": "3.3.3",
            "criterion_candidates": ["3.3.1", "3.3.3"],
            "expected": "The sidebar opens and focus moves to the field.",
            "review_status": "unreviewed",
            "synthetic": True,
        }],
    }


def target(target_id, commit, release, themes, admin, profile="standard"):
    return {
        "id": target_id,
        "product": "Drupal Core",
        "release": release,
        "ref": release,
        "tag_commit": commit,
        "installation": {
            "profile": profile,
            "enabled_themes": {"default": themes[0], "admin": admin},
        },
    }


class CoreLabImportTests(unittest.TestCase):
    def test_import_preserves_source_identity_and_does_not_verify_target(self):
        targets = [target("t-exact", "a" * 40, "12.0.0", ["default_admin"], "default_admin")]
        artifact = build_import(document(), targets, source_root=FIXTURE)
        record = artifact["records"][0]
        self.assertEqual("drupal-core-lab", record["source_id"])
        self.assertEqual("a" * 40, record["source_revision"])
        self.assertTrue(record["executed_by_source"])
        self.assertFalse(record["executed_here"])
        self.assertEqual("reproduced-and-fixed", record["outcome"])
        resolution = record["targets"]["t-exact"]
        self.assertEqual("applicable-with-limitations", resolution["reuse_classification"])
        self.assertEqual("not-established", resolution["target_applicability"])
        self.assertFalse(resolution["target_verified"])
        self.assertEqual(0, artifact["summary"]["target_verified"])
        self.assertIsNone(record.get("conformance_result"))

    def test_same_commit_but_different_configuration_requires_revalidation(self):
        resolution = resolve_target(
            {
                "tested_source": {"commit": "a" * 40},
                "installation": {"profile": "standard", "themes": ["default_admin"], "theme": {"admin": "default_admin"}},
                "release": "12.0-dev",
            },
            target("t", "a" * 40, "12.0.0", ["olivero"], "default_admin", profile="minimal"),
        )
        self.assertEqual("requires-revalidation", resolution["reuse_classification"])

    def test_different_release_line_is_context_not_verification(self):
        resolution = resolve_target(
            {
                "tested_source": {"commit": "a" * 40},
                "installation": {"profile": "standard", "themes": ["default_admin"], "theme": {"admin": "default_admin"}},
                "release": "12.0-dev",
            },
            target("t", "b" * 40, "11.4.12", ["olivero"], "default_admin"),
        )
        self.assertEqual("requires-revalidation", resolution["reuse_classification"])
        self.assertFalse(resolution["target_verified"])

    def test_absent_administration_theme_is_inapplicable(self):
        resolution = resolve_target(
            {
                "tested_source": {"commit": "a" * 40},
                "installation": {"profile": "standard", "themes": ["default_admin"], "theme": {"admin": "default_admin"}},
                "release": "12.0-dev",
            },
            target("t", "b" * 40, "10.6.21", ["olivero"], "claro"),
        )
        self.assertEqual("inapplicable", resolution["reuse_classification"])

    def test_import_is_deterministic(self):
        targets = [target("t", "a" * 40, "12.0.0", ["default_admin"], "default_admin")]
        first = build_import(document(), targets, source_root=FIXTURE)
        second = build_import(document(), targets, source_root=FIXTURE)
        self.assertEqual(first["evidence_digest"], second["evidence_digest"])

    def test_digest_mismatch_is_rejected(self):
        data = document()
        data["records"][0]["artifact_sha256"] = "0" * 64
        with self.assertRaises(CoreLabError):
            build_import(data, [], source_root=FIXTURE)

    def test_unsupported_result_schema_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            results = json.loads((FIXTURE / "results.json").read_text(encoding="utf-8"))
            results["schema"] = 1
            (root / "results.json").write_text(json.dumps(results), encoding="utf-8")
            (root / "status.json").write_text((FIXTURE / "status.json").read_text(encoding="utf-8"), encoding="utf-8")
            (root / "REPRODUCE.md").write_text("synthetic\n", encoding="utf-8")
            with self.assertRaises(CoreLabError):
                build_import(document(root), [], source_root=root)

    def test_unknown_verdict_is_rejected(self):
        data = document()
        data["records"][0]["criterion"] = "3.3.3"
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            results = json.loads((FIXTURE / "results.json").read_text(encoding="utf-8"))
            results["verdict"] = "definitely-fixed"
            (root / "results.json").write_text(json.dumps(results), encoding="utf-8")
            (root / "status.json").write_text((FIXTURE / "status.json").read_text(encoding="utf-8"), encoding="utf-8")
            (root / "REPRODUCE.md").write_text("synthetic\n", encoding="utf-8")
            with self.assertRaises(CoreLabError):
                build_import(document(root), [], source_root=root)

    def test_manifest_rejects_path_traversal(self):
        data = document()
        data["records"][0]["artifact"] = "../secrets.json"
        with self.assertRaises(CoreLabError):
            validate_manifest(data)


class CommittedImportTests(unittest.TestCase):
    def test_committed_import_is_conservative_for_every_target(self):
        artifact = json.loads(COMMITTED_IMPORT.read_text(encoding="utf-8"))
        self.assertEqual("external-behavioural-evidence-import", artifact["artifact_type"])
        self.assertEqual(0, artifact["summary"]["target_verified"])
        record = artifact["records"][0]
        self.assertEqual("drupal:3619127", record["issue_id"])
        self.assertFalse(record["executed_here"])
        self.assertEqual("reported-by-source", record["regression_sensitivity"]["status"])
        self.assertTrue(record["material_digest"])
        for resolution in record["targets"].values():
            self.assertFalse(resolution["target_verified"])
            self.assertEqual("not-established", resolution["target_applicability"])
        self.assertEqual(
            "requires-revalidation",
            record["targets"]["drupal-core-11.4.12"]["reuse_classification"],
        )
        self.assertEqual(
            "inapplicable",
            record["targets"]["drupal-core-10.6.21"]["reuse_classification"],
        )

    def test_committed_manifest_matches_import_identity(self):
        manifest = json.loads(COMMITTED_MANIFEST.read_text(encoding="utf-8"))
        artifact = json.loads(COMMITTED_IMPORT.read_text(encoding="utf-8"))
        self.assertEqual(manifest["source"]["revision"], artifact["source"]["revision"])
        self.assertEqual(
            manifest["records"][0]["artifact_sha256"],
            artifact["records"][0]["artifact"]["sha256"],
        )


if __name__ == "__main__":
    unittest.main()
