---
name: adr
version: 0.1.0
description: >-
  Records and translates architecture decision records (ADRs) in a code
  repository's docs/adr/. Use when a merged design's decisions need ADRs,
  or when implementation or review made a decision worth recording.
  Commands: from-design, capture.
---

# ADR

Write short, durable decision records in the code repository the decision
governs. First read [decision-records.md](../../_shared/decision-records.md):
it owns the format, the recording bar, the lifecycle, and the authority rules.

Deterministic operations (`next-id`, `new`, `index`, `lint`, `applies`) use
[adr.py](../../_shared/scripts/adr.py), resolved relative to this file.
In an installed copy where that path does not exist, use
`${HOME}/.ai-workflows/_shared/scripts/adr.py` and
`${HOME}/.ai-workflows/_shared/decision-records.md`.

- **from-design** `{design path or feature key}`: follow
  [references/from-design.md](references/from-design.md).
- **capture** `[--grill] [topic]`: follow
  [references/capture.md](references/capture.md).

Never write an ADR the user has not confirmed. Never edit the docs repository:
when an ADR overrides a design that is still in delivery, recommend the
design workflow's `/revise`.
