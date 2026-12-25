# Capability comparison: OpenACR Release Evidence, Research Archive and the Sprint Kit

This comparison records what already exists, what was extended, and what should
stay outside this repository. It deliberately does **not** recreate a feature
because another project uses a different name for it.

## Revisions reviewed

| Repository | Revision | Date | Access |
| --- | --- | --- | --- |
| `mgifford/openacr-release-evidence` | `e2023ac52d3c58fba65ee509796d1b81005d98dc` | 2026-12-09 | Full working tree |
| `dcgoodwin2112/research-archive-template` | `540083ad27bf6714876650100b4e146f596f823e` | 2026-12-09 | Public clone |
| `mgifford/drupal-core-lab` | `528734178bdd528f4ea6acb40e3f46918219872d` | 2026-12-09 | Public clone, sparse issue folder |
| `CivicActions/drupal-ai-sprint-kit` | none | — | Private; not accessed |
| GSA/CivicActions OpenACR | pinned `d6d18a9` | vendored | Public |

The working tree also contained a concurrent weekly-snapshot regeneration when
this review ran. The reviewed commit is the one above; generated report files
were updated separately.

## Comparison

| Capability | Research Archive | Sprint Kit | OpenACR Release Evidence before this work | Decision |
| --- | --- | --- | --- | --- |
| Immutable source capture with exact reference | Saved copies plus URL and capture date | Pinned source revisions and patches | Issue URL, comments, MR heads and commit SHAs; raw snapshots private | Keep; add imported artifact digests |
| Claim-level provenance | Points quote a source and feed facts | Evidence tied to an executed check | Issue tag to criterion, but no narrow behavioural claim | **Extended**: criterion claims with typed evidence references |
| Observation versus conclusion | Points, facts and reports are separate layers | Acceptance criteria and review verdicts are separate | Applicability versus conformance separated | Keep and make explicit in claims |
| Supporting and contradictory evidence | Conflicts link points that cannot both hold | Before/after and negative controls | Only one evidence state per issue | **Extended**: `supports`, `challenges`, `informs`, `not-applicable`, `insufficient-evidence` |
| Independent verification | A different reader checks; self-check is not a check | Independent reviewer and CI reconciliation | Applicability overrides may name a reviewer; no bound decision | **Extended**: review decision bound to claim and evidence digests |
| Revalidation after source change | `recapture.py` marks affected points stale | Re-runs after baseline change | Weekly snapshot, artifact digests | **Extended**: material-digest comparison, selective stale status |
| Report validation against sources | `check_reports.py` checks every number and quotation against cited items | Evidence-backed conclusions | AI summary checks numbers anywhere in supplied text | **Extended**: declared derivations, cited quotations, inapplicable-support rejection |
| Known-answer evaluation | Retrieval evaluation fixtures | Controlled evidence cases | Unit tests for applicability and reports | **Extended**: negative evidence tests, but no model evaluation claim |
| Public/private boundary | `privacy_scan.py`, saved-copy policy | Private repository boundary | Pages allowlist, private raw evidence | Keep |
| Baseline reproduction | Not its scope | Executed contribution evidence | External Core Lab records; all `not-established` | **Extended** with a validated import contract |
| Reverse-mutation evidence | Not its scope | Core methodology | Mentioned in documentation only | **External**: executed in Core Lab; referenced here |
| Executable acceptance criteria | Not its scope | Core methodology | Not implemented | **External** |
| Component invariants | Not its scope | Component contracts | Component inventory and lineage only | **External** to Core Lab and the Observatory; referenced here |
| Browser/scanner execution | Not its scope | Some execution harnesses | None | **External** to Core Lab, Open Scans and the Observatory |
| Historical fix evidence | Not its scope | Patch history | Separate `release-ledger` for closed-fixed issues; never changes active counts | Keep as a distinct view |
| Formal conformance reporting | Not its scope | Not its scope | Draft OpenACR and narrative | Keep OpenACR authoritative |
| Universal evidence schema | No | No | Deliberately no | **Do not build**; use small adapters |
| Metadata-quality auditing | Partial record checks | Review quality controls | None | **Deferred**; see DKAN opportunity |

## What was extended, not duplicated

1. **Criterion claims** live in the existing criterion-evidence ledger. There is
   no second claims database.
2. **Review decisions** are companion records, not a new review application.
   The existing `review_status` vocabulary is reused and extended with `stale`,
   `contested` and `superseded`.
3. **Revalidation** reuses artifact and content digests. It does not re-fetch
   sources or run a scheduler.
4. **Core Lab import** reads the existing machine-readable
   `playwright/*/results.json`, schema 2. It does not define a competing test
   format and does not copy the raw screenshots or traces.
5. **Publication readiness** is a separate command and result. `--strict` keeps
   its existing structural meaning.

## What remains external

- Executing a browser, screen reader or mutation experiment.
- A component-invariant registry.
- A full research archive or general-purpose evidence database.
- A scanner, crawler or representative-sampling engine.
- A general AI evaluation platform.
- An approval service, blockchain or signing authority.

## Potential reciprocal contributions

| To | Candidate contribution | Status |
| --- | --- | --- |
| Research Archive | Release-specific evidence provenance and a formal accessibility claim example | Proposed; not sent |
| Research Archive | Dependency-aware revalidation cases for test results, not only documents | Proposed; not sent |
| Research Archive | Evidence-integrity fixtures for inapplicable or synthetic citations | Proposed; not sent |
| Sprint Kit | Accessibility-specific regression and component-invariant examples | Proposed; needs permission |
| Core Lab | A small `evidence.json` index that lists the chosen result, patches and coverage matrix | Proposed; not sent |
| OpenACR upstream | Clearer draft/reviewed/approved states and evidence references | Proposed; not sent |
| DKAN | Explicit assessment scope, behavioural scenarios and theme/preference evidence | Future |

No external repository was modified, and no issue, comment or pull request was
created.
