---
applies-to:
  - "_shared/review-protocol.md"
  - "_shared/recipes/self-review-gate.md"
  - "implement/skills/validate.md"
  - "ui-implement/skills/validate.md"
---

# ADR conformance is checked at validate, not in the shared review protocol

Implement and ui-implement pass the Conformance Review rules from `_shared/decision-records.md` to the self-review gate at `/validate` as supplementary criteria, together with an ADR digest for the branch's changed files; the shared review protocol has no ADR criterion. The check runs where the story and design context already are, once per branch rather than at every gate, and bugfix, cve-fix, and e2e, which carry no decision context, are not touched.

## Considered Options

- **A criterion in `_shared/review-protocol.md`.** Every gate would load it, including the per-task gates in `/code` and workflows with no ADR context, and every protocol consumer would take a version bump; dropped for cost and blast radius.
