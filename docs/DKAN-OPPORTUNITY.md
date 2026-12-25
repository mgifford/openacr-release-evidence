# DKAN as a future assessment target

DKAN is a Drupal distribution for open-data catalogues. It is a downstream
product: it shares Drupal Core components but adds its own modules, theme,
configuration and content workflows. It must not inherit a Drupal Core
conformance result.

This is an opportunity note, not an assessment.

## Candidate repositories

- `GetDKAN/dkan_catalog_ui`
- `GetDKAN/dkan_base_theme`
- `drupal.org/project/dkan_metadata_quality`

## Candidate assessment areas

- dataset discovery and catalogue search;
- filters and faceted search;
- data tables and dataset previews;
- metadata presentation and dataset tabs;
- keyboard navigation and focus order;
- API documentation pages;
- SVG icons and decorative graphics;
- progressive enhancement and no-JavaScript behaviour;
- theme overrides and design tokens;
- forced-colors and high-contrast behaviour;
- AI-assisted dataset querying, where such a feature exists.

These are candidate areas, not a scope decision. A DKAN ACR requires a declared
product, release, exact commit, Composer lock, profile, enabled modules, theme,
configuration and assessment scope.

## What could be reused

A Drupal Core claim might be reusable when:

- the tested component is present at the same revision;
- the DKAN theme does not override the relevant template, CSS or JavaScript;
- the same module and configuration are enabled;
- the workflow, user role and content are equivalent;
- the claim's browser, assistive-technology and preference coverage matches.

Reuse is classified as directly applicable, applicable with limitations,
requires revalidation, contextual only, inapplicable or insufficiently
documented. None of these copies an upstream criterion result.

## What must be DKAN-specific

- catalogue and dataset workflows;
- DKAN metadata display and dataset tabs;
- the DKAN theme's layout, tokens and forced-colors behaviour;
- search and filter behaviour;
- data-table and preview interactions;
- any AI query interface and its error states.

## Boundary

OpenACR Release Evidence is not the DKAN test runner. Execution belongs in
Drupal Core Lab, Open Scans, the Observatory or a DKAN-specific harness. This
project would import the resulting evidence through a small adapter and record
the target applicability.

## Next step

Pick one DKAN release, record its Composer lock and enabled components, and
evaluate one existing upstream claim for reuse. Do not create a DKAN ACR before
that case is documented.
