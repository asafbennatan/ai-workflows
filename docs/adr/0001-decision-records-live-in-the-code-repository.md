---
applies-to:
  - "_shared/decision-records.md"
  - "skills/adr/**"
  - "design/skills/**"
  - "design/templates/**"
---

# Decision records live in the code repository and only the adr skill writes them

Designs are reviewed in a separate docs repository, but the code they govern, and the people who implement and review it, live in the product repository. The design workflow therefore never writes ADRs: it lists its decisions in §10 of the design, and after the design merges `adr from-design` records the entries that pass the bar as ADRs in the code repository, while `adr capture` records decisions made during implementation.

## Considered Options

- **Design `/draft` or `/publish` writes the ADRs.** Puts ADR files in front of the design reviewer, but needs a status lifecycle for decisions not yet approved and a second copy of every decision the design changes during review.
- **ADRs in the docs repository, mirrored into the code repository.** Keeps them beside the design, but needs a sync job and gives every ADR two editable copies.
