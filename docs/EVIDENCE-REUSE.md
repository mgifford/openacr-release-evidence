# Downstream evidence reuse

A downstream Drupal product may reuse upstream evidence. It must not inherit an
upstream conformance decision.

## Classification

| Class | Meaning |
| --- | --- |
| Directly applicable | Same component revision, configuration, workflow and environment; still needs a downstream review record |
| Applicable with limitations | Relevant, but stated differences remain |
| Requires revalidation | Same component or scenario, different revision, configuration or environment |
| Contextual only | Informs the downstream review but cannot support a claim |
| Inapplicable | The component or feature is absent or disabled |
| Insufficiently documented | The upstream record lacks the fields needed to decide |

## Compatibility checklist

- exact upstream component revision;
- installed dependency set and Composer lock;
- enabled modules and themes;
- template, CSS and JavaScript overrides;
- configuration and recipes;
- plugin availability;
- representative workflows and content;
- user roles and permissions;
- assessment scope and standards edition;
- browser, assistive technology and user preferences;
- test scenario and assertion version.

A matching version number is not enough. A shared component's successful test
reduces duplicated testing only where the integration and product-specific
behaviour are also examined.

## Worked example (not executed)

A Drupal Core claim about dialog focus restoration could be reused by Drupal CMS
only if:

- the dialog implementation and JavaScript are the same revision;
- the Drupal CMS theme does not override the dialog template or focus code;
- the same modules and configuration are enabled;
- the workflow, role and content are equivalent;
- the browser and assistive-technology coverage matches.

Otherwise the claim is `requires-revalidation` or `contextual-only`. It is never
copied as `Supports`.

## Boundary

This project does not implement a general inheritance engine. Start with one
component and one downstream release, record the classification and the
limitations, and add another case only when the first proves useful.
