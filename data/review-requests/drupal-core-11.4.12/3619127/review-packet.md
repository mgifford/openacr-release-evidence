# Review request: Drupal Core 11.4.12

**Target:** `drupal-core-11.4.12`  
**Claim count:** 2  
**Status:** review requested — no decision recorded  
**Conformance result:** none

Review request only. No decision is recorded, no reviewer is named and no conformance result is assigned. The decision template is invalid until a named human edits it and binds it to the listed evidence digests.

## Claims to review

| Claim | Criterion | Scope | Narrow observation | Review state |
| --- | --- | --- | --- | --- |
| `ife-sidebar-scenario-001` | 3.3.3 | authoring-tool | In the imported Drupal Core Lab configuration (Drupal 12.0-dev, core commit d29add7e, Default Admin theme, 480 by 900 viewport, Chromium), using the Inline Form Errors link for the URL alias field opened the sidebar, placed the field in the viewport and moved focus to it, for both mouse and keyboard runs. | unreviewed |
| `ife-sidebar-target-evidence-002` | 3.3.3 | authoring-tool | The available executed evidence does not establish that the Inline Form Errors sidebar focus behaviour is corrected on Drupal Core 11.4.12, because the imported scenario tested a different core commit, release line and installation configuration. | unreviewed |

## Evidence

### `core-lab:3619127:20261125T182406:chromium:480x900`

- Cited by: `ife-sidebar-scenario-001` (supports), `ife-sidebar-target-evidence-002` (insufficient-evidence)
- Issue: [drupal:3619127](https://www.drupal.org/project/drupal/issues/3619127)
- Source: `https://github.com/mgifford/drupal-core-lab` at `528734178bdd528f4ea6acb40e3f46918219872d`
- Tested commit: `d29add7ebc18954dcb88877ed38b5bd88cdbf967`
- Outcome: `reproduced-and-fixed`
- Target compatibility: `requires-revalidation`
- Target verified: `false`
- Material digest: `22a7a5a5960a640db6de1842e2eec29f3a0c81b4dbf562500ad7f8757572a305`
- Content digest: `e72c8e4fdbf24f47908ed74f0667e1b78d204a8cd4c2758535031bf2c691382a`
- Limitations: The result was executed by Drupal Core Lab, not by OpenACR Release Evidence.; The tested stack is the MR plus patch-0 and patch-1, not the merge-request head alone.; Only Chromium-class automation and one narrow viewport are recorded in this machine-readable result; no real VoiceOver or NVDA pass was done.; Only the Default Admin theme and the Article URL alias field scenario were exercised.; The source report is a DRAFT until a person reviews it; the issue remains Needs review and the MR has changes requested.; The tested commit d29add7e is a 12.0-dev commit, not the exact commit of any declared 11.4.x or 12.0.x release target.; No real screen-reader pass is recorded in the machine-readable result.

## Questions for the reviewer

- Are the limitations complete enough for a reader who will not open the source artifact?
- Does the claim state exactly what the cited evidence established, without widening it to the criterion?
- Evidence core-lab:3619127:20261125T182406:chromium:480x900 is classified requires-revalidation for this target. Is that acceptable for the claim as worded, or must the scenario be re-executed?
- Evidence core-lab:3619127:20261125T182406:chromium:480x900 records no real assistive-technology session. Does the claim rely only on browser automation or a virtual screen reader?
- Is the declared coverage sufficient for the wording, including browser, assistive technology and user preference?
- What evidence would be needed before this claim could become a positive observation?

## How to record a decision

Copy `decision-template.json`, replace every `REPLACE-*` value and `YYYY-MM-DD`, then add the completed decision to the target's claims document. Do not change the binding digests unless the evidence or claim changed.

Allowed decisions: `reviewed`, `rejected`, `contested`, `insufficient-evidence`.

A decision that the evidence is insufficient is still a review. It does not become `Supports`, and it does not make the report publishable by itself.
