---
name: adr
version: 0.1.0
description: >-
  Records, translates, and lints architecture decision records (ADRs) in a
  code repository's docs/adr/. Use when a design's Decisions list needs ADRs,
  when implementation or review made a decision worth recording, or to check
  ADR hygiene. Commands: from-design, capture, lint.
---

# ADR

Write short, durable decision records in the code repository the decision
governs. First read [decision-records.md](../../_shared/decision-records.md):
it owns the format, the recording bar, the lifecycle, and the authority rules.

Deterministic operations (`next-id`, `new`, `index`, `lint`, `applies`) use
[adr.py](../../_shared/scripts/adr.py), resolved relative to this file.

- **from-design** `{design path or feature key}`: follow
  [references/from-design.md](references/from-design.md).
- **capture** `[--grill] [topic]`: follow
  [references/capture.md](references/capture.md).
- **lint**: run `adr.py lint`. Report errors before warnings and propose a
  fix for each; apply fixes only after the user approves them.

Never write an ADR the user has not confirmed. Never edit the docs repository:
when an ADR overrides a design that is still in delivery, recommend the
design workflow's `/revise`.
