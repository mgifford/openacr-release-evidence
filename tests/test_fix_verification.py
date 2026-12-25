import json
import unittest
from pathlib import Path

from acr_evidence.release import classify_issue

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "config" / "drupal-core-11.4.12.json").read_text(encoding="utf-8"))
TARGET = {
    "assessment_id": MANIFEST["id"],
    "product": "Drupal Core",
    "release": "11.4.12",
    "ref": "11.4.12",
    "ref_type": "tag",
    "tag": "11.4.12",
    "tag_commit": "aa556ff13046baca57d5f69fac25c96fc30b4f43",
    "tag_commit_short": "aa556ff1",
    "tag_date": "2026-11-06T16:05:10.000-06:00",
}


def issue(**overrides):
    value = {
        "id": "drupal:3619127",
        "url": "https://www.drupal.org/project/drupal/issues/3619127",
        "title": "Forms sidebar does not open from Inline Form Errors links",
        "component": "Admin theme",
        "status": {"code": 7, "label": "Closed (fixed)", "workflow_state": "closed-fixed"},
        "created_at": "2026-09-06T01:17:24Z",
        "wcag_candidates": ["3.3.3"],
        "surface": {"surface": "authoring", "basis": "admin-path"},
    }
    value.update(overrides)
    return value


def commit(sha="a", in_target=True, **overrides):
    value = {
        "sha": sha * 40,
        "short_id": sha * 7,
        "url": f"https://git.drupalcode.org/project/drupal/-/commit/{sha * 40}",
        "branch": "11.4.x",
        "branches": ["11.4.x"],
        "title": "Issue #3619127: open the sidebar from an IFE link",
        "in_target": in_target,
        "in_release": in_target,
    }
    value.update(overrides)
    return value


class FixInclusionTests(unittest.TestCase):
    def test_inclusion_is_labelled_as_code_not_behaviour(self):
        finding = classify_issue(issue(), MANIFEST, TARGET, [commit()])
        self.assertEqual("confirmed-fixed", finding["applicability"])
        self.assertIn("behavioural correction not verified", finding["public_label"])
        self.assertEqual("included", finding["verification"]["code_inclusion"])
        self.assertEqual("not-verified", finding["verification"]["behavioural"])
        self.assertEqual("not-recorded", finding["verification"]["regression_sensitivity"])
        self.assertEqual("unreviewed", finding["verification"]["review"])

    def test_observed_barrier_overrides_commit_inclusion(self):
        finding = classify_issue(
            issue(reproduction_status="reproduced-on-target"), MANIFEST, TARGET, [commit()]
        )
        self.assertEqual("confirmed-affected", finding["applicability"])
        self.assertEqual("target-reproduction", finding["basis"])
        self.assertEqual("reproduced", finding["verification"]["behavioural"])
        self.assertIn("observed user barrier", finding["reason"])

    def test_reverted_fix_is_not_reported_as_present(self):
        finding = classify_issue(
            issue(),
            MANIFEST,
            TARGET,
            [commit(reverted_by="b" * 40)],
        )
        self.assertEqual("unknown", finding["applicability"])
        self.assertEqual("fix-reverted", finding["basis"])

    def test_partial_fix_is_not_complete(self):
        finding = classify_issue(issue(fix_scope="partial"), MANIFEST, TARGET, [commit()])
        self.assertEqual("likely-affected", finding["applicability"])
        self.assertEqual("partial-fix-included", finding["basis"])

    def test_superseding_implementation_requires_investigation(self):
        finding = classify_issue(issue(superseded_by="!18016"), MANIFEST, TARGET, [commit()])
        self.assertEqual("unknown", finding["applicability"])
        self.assertEqual("superseding-implementation", finding["basis"])

    def test_fix_in_code_but_feature_disabled_in_configuration(self):
        finding = classify_issue(
            issue(required_modules=["inline_form_errors"]),
            {**MANIFEST, "installation": {**MANIFEST["installation"], "enabled_modules": ["node"]}},
            TARGET,
            [commit()],
        )
        self.assertEqual("confirmed-fixed", finding["applicability"])
        self.assertEqual("feature-not-enabled", finding["verification"]["installation"])
        self.assertIn("not enabled", finding["reason"])

    def test_multiple_fixes_name_the_excluded_commit(self):
        finding = classify_issue(
            issue(), MANIFEST, TARGET, [commit("a"), commit("b", in_target=False)]
        )
        self.assertEqual("confirmed-fixed", finding["applicability"])
        self.assertIn("Other fix commit", finding["reason"])

    def test_backported_commit_is_inclusion_only(self):
        finding = classify_issue(
            issue(),
            MANIFEST,
            TARGET,
            [commit("c", branches=["11.4.x", "main"])],
        )
        self.assertEqual("confirmed-fixed", finding["applicability"])
        self.assertTrue(finding["fix_included_in_target"])
        self.assertFalse(finding["verification"]["behavioural"] == "reproduced")

    def test_closed_without_commit_remains_unknown(self):
        finding = classify_issue(issue(), MANIFEST, TARGET, [])
        self.assertEqual("unknown", finding["applicability"])
        self.assertEqual("tracker-closed-without-commit", finding["basis"])
        self.assertEqual("not-identified", finding["verification"]["code_inclusion"])


if __name__ == "__main__":
    unittest.main()
