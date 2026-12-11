# OLN lesson candidates (draft, not submitted)

These are candidate attributed-learning records for the Open Learning Network.
They are **draft** and have not been submitted for review. They summarise what
this project learned; they are not claims about other projects.

Attribution: OpenACR Release Evidence, with methodological inspiration from Dan
Goodwin's Research Archive (`540083ad`, MIT). See `docs/ATTRIBUTION.md`.

## 1. Fix inclusion is not behavioural verification

**Observation:** a commit contained in a release tag proves that code is present,
not that the user barrier is gone. A reported barrier can persist with the fix
included, and a fix can be reverted later.

**Practice:** label the state "fix code included — behavioural correction not
verified". Record code inclusion, behavioural observation, regression sensitivity
and installation enablement separately.

**Limitation:** a reproduction on one configuration does not generalise to every
installation of that release.

## 2. Release applicability needs an exact target

**Observation:** the same issue can affect one release line and not another, and
a fix on a development branch is not a release claim.

**Practice:** bind every finding to product, release, ref, commit and declared
installation. Prefer `unknown` when the target is not established.

**Limitation:** a tag commit identifies source, not the installed configuration.

## 3. A source can be accurate without supporting the conclusion

**Observation:** an issue description, test report or comment can be quoted
correctly and still not establish a WCAG criterion result.

**Practice:** separate source accuracy, release applicability, behavioural
verification, criterion coverage, conformance assessment and publication
approval. A narrow claim names exactly what was observed.

**Limitation:** the separation adds reviewer work; it does not remove judgment.

## 4. Keep contradictory evidence visible

**Observation:** Chromium and Firefox, automated and manual, or two
configurations can produce different results. Dropping the inconvenient record
produces false confidence.

**Practice:** attach a stance to every evidence reference. Check whether
observations concern equivalent conditions before calling them a conflict.

**Limitation:** a stance is not a resolution. A reviewer must decide.

## 5. Bind review to the evidence revision

**Observation:** "reviewed" without a revision cannot tell whether the reviewer
saw the current evidence.

**Practice:** bind a decision to a claim digest and the material digest of each
cited record. Recompute status; do not rewrite the historical decision.

**Limitation:** a hash proves bytes, not reviewer identity or authority.

## 6. Revalidate selectively

**Observation:** invalidating every conclusion on every collection run trains
reviewers to stop recording decisions.

**Practice:** differentiate unchanged, formatting-only, material, contradictory,
temporary-outage, source-removal, new-release and method-change events. Mark only
dependent claims.

**Limitation:** a digest cannot detect evidence that was never imported.

## 7. Reuse evidence without inheriting conformance

**Observation:** downstream products share upstream code but not necessarily the
same enabled modules, theme, configuration or content.

**Practice:** classify reuse as directly applicable, applicable with limitations,
requires revalidation, contextual only, inapplicable or insufficiently
documented. Never copy an upstream criterion result.

**Limitation:** the classification is a review input, not proof of equivalence.

## 8. Mechanical validation is not semantic verification

**Observation:** checking that a number appears somewhere in the evidence does
not show it is the right number for the right denominator.

**Practice:** recompute declared counts from structured data; require quotations
to appear in the cited record; reject synthetic or inapplicable support. State
that the check is mechanical.

**Limitation:** a human still has to decide whether the number means what the
sentence says.

## 9. Evidence quality is not product quality

**Observation:** a well-documented record can describe a failure, and a
poorly-documented record can assert success.

**Practice:** audit provenance, target specificity, review attribution,
methodological clarity, citation integrity and limitations separately from any
conformance value. Do not combine them into a score.

**Limitation:** quality metadata can be gamed; it is a triage aid.

## Submission status

Not submitted. OLN publication requires review, attribution and permission for
any private material. No private Sprint Kit material is included.
