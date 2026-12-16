---
applies-to:
  - "_shared/decision-records.md"
  - "_shared/scripts/adr.py"
  - "skills/adr/**"
---

# ADRs have no status field and a superseded ADR is deleted

A record in `docs/adr/` on the default branch is in force and a record in an open pull request is a proposal, so a status field would only ever say "accepted". When a decision changes, a new ADR supersedes the old one and the old file is deleted in the same change; git keeps the history and `adr.py` never reuses a number. This keeps `docs/adr/` a list of decisions that bind today rather than an archive every reader has to filter.

## Considered Options

- **Status lifecycle with superseded files kept.** Common in ADR templates; dropped because every reader and tool must filter dead records and the directory only grows.
- **Tombstone rows in the index.** Dropped because the index is generated from the files, so tombstones would need hand maintenance; the new ADR's `supersedes` and git history already answer what happened to an old number.
