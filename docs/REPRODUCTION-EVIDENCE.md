# Reproduction evidence

This layer keeps documented reproductions separate from active issue reports and
from conformance results.

## Imported Core Lab evidence

Drupal Core Lab already publishes a machine-readable result beside each issue
report: `reports/issues/<nid>/playwright/<run>/results.json`, schema 2. The
adapter reads that file plus the issue `status.json`; it does not define a
competing test format and does not copy screenshots, traces or raw issue text.

The curated import manifest is
`data/evidence-imports/core-lab/<nid>.json`. It records:

- source repository, immutable revision and retrieval date;
- artifact paths and SHA-256 digests;
- the reviewed documents that describe scope and limitations;
- expected behaviour, criterion candidates and regression-sensitivity results;
- the import review state.

`acr-evidence evidence-import` validates the manifest and result, verifies the
declared digests when a source checkout is supplied, and writes a deterministic
import artifact. The artifact preserves the source identity, tested commit,
patch stack, profile, theme, enabled modules, browser, viewport, colour scheme,
scenario, observed before/after state, axe totals, limitations and review state.

### Target compatibility

A result is resolved against every declared target:

| Classification | Meaning |
| --- | --- |
| `directly-applicable` | Exact commit and compatible configuration, still pending review |
| `applicable-with-limitations` | Exact commit, declared limits remain |
| `requires-revalidation` | Relevant scenario, different commit, release line or configuration |
| `contextual-only` | Related evidence that cannot be applied to this target |
| `inapplicable` | Tested theme or component is not enabled in the target |
| `insufficiently-documented` | Target has no resolved commit or usable configuration |

Even `directly-applicable` keeps `target_verified: false` and
`target_applicability: not-established`. Only an explicit, bound reviewer
decision may promote a record to target verification, and that decision is
separate from conformance.

The older `config/reproduction-sources.json` curated list is retained for
compatibility. Its records remain `not-established` and
`insufficiently-documented`.

`reproduction-evidence.json` holds the classification; the separate
`claims.html` review appendix renders it for the selected target. See [`PILOT-3619127.md`](PILOT-3619127.md) for the first case.

## Example record

Drupal Core Lab issue **#3619127** has a documented end-to-end reproduction:

- pinned Drupal Core commit;
- PHPUnit;
- Playwright mouse and keyboard walkthrough;
- axe-core;
- virtual screen reader;
- served-file diff;
- explicit limitations: no real VoiceOver/NVDA pass, one theme, Firefox
  unavailable, draft pending human review.

The imported result is classified as `requires-revalidation` for 11.4.12 because
it was executed on a different release line and commit. It is `inapplicable` for
10.6.21, where Default Admin is not enabled in the declared configuration. It
does **not** prove that the same behavior occurs on `11.4.12` or `12.0.0-alpha1`.

## Target reproduction record

A target-specific record must establish the following, and is still not a
conformance result:

- exact release and target commit;
- Drupal installation profile;
- enabled modules and themes;
- browser and screen reader versions;
- user task and reproduction steps;
- expected and observed behavior;
- axe/ACT rule results, if any;
- Guidepup or other screen-reader automation output;
- screenshot/trace/test artifact;
- test date and identity;
- result and limitations;
- reviewer and review date.

Automated tools provide partial evaluation coverage. They do not establish a
complete WCAG criterion result.

## Guidepup

Guidepup can exercise keyboard and screen-reader interaction. A Guidepup run is
target-specific behavioral evidence; it is not an ACT/axe rule and is not assumed
for every criterion. No Guidepup run is claimed until its environment, task,
output and review are recorded.

## Boundaries

- No external record is target verification.
- No reproduction record is automatically a conformance result.
- No fix commit is behavioural verification.
- No issue creation date proves when a barrier was introduced.
- No source reference is invented.
