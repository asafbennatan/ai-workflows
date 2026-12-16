---
applies-to:
  - "_shared/decision-records.md"
  - "skills/adr/**"
  - "design/skills/**"
  - "design/templates/**"
---

# Decision records live in the code repository and only the adr skill writes them

Designs are reviewed in a separate docs repository, but the code they govern, and the people who implement and review it, live in the product repository. The design workflow therefore never writes ADRs: after the design merges, `/adr from-design` finds its decisions, and records those that pass the bar and that the user confirms as ADRs in the code repository, while `/adr capture` records decisions made during implementation. Implement and ui-implement `/revise` run the same capture Write step when the user settles a decision there.

## Considered Options

- **Design `/draft` or `/publish` writes the ADRs.** Puts ADR files in front of the design reviewer, but needs a status lifecycle for decisions not yet approved and a second copy of every decision the design changes during review.
- **ADRs in the docs repository, mirrored into the code repository.** Keeps them beside the design, but needs a sync job and gives every ADR two editable copies.
