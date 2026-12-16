---
name: decision-records
version: 0.1.0
---
# Decision Records

Contract for architecture decision records (ADRs) across workflows. The
`adr` skill is the only writer. Design, implement, ui-design,
ui-implement, and code-review read ADRs under the rules below. The format
and the recording bar are adapted from Matt Pocock's `domain-modeling`
skill (MIT); see `../skills/adr/ATTRIBUTION.md`.

## What an ADR Is

A short record that a decision was made and why. The code says what the
system does and stays the source of truth for it. An ADR adds why, so the
next engineer does not "fix" something that was deliberate.

## Where ADRs Live

- In the code repository the decision governs, under `docs/adr/` at the
  repository root. Never in the docs repo: a design is reviewed there,
  but its decisions become ADRs in the code repo.
- If the project's `AGENTS.md` or `CLAUDE.md` names another ADR
  directory, use it (pass `--dir` to the script).
- Create `docs/adr/` lazily, with the first ADR.

## When to Record One

<!-- rules:tests:start -->
Record an ADR only when all four are true:

1. **Hard to reverse.** Changing your mind later has a meaningful cost,
   or breaking it later costs something that tests and review are
   unlikely to catch: a hot-path performance budget, a security or
   tenancy boundary, a data-integrity rule.
2. **Surprising without context.** A future reader would ask "why on
   earth is it done this way?" A reviewer having to correct a change
   toward it is evidence that it is not obvious.
3. **A real trade-off.** There were genuine alternatives and one was
   picked for specific reasons.
4. **Binds beyond the change that made it.** Later work must follow it,
   including work in other files or components that touch the same
   request path, resource, or invariant. Judge by what later work must
   preserve, not by how many files the deciding change touched. A
   library picked for one module or a pattern local to one function,
   which nothing else must keep, is a code comment, not an ADR. A bug
   fix is not a decision.
<!-- rules:tests:end -->

Typical ADRs: architectural shape, integration patterns between
components, technology choices with lock-in, ownership and boundary
rules, deliberate deviations from the obvious path, constraints not
visible in the code, and rejected alternatives whose rejection is not
obvious.

Before recording a new ADR, read the existing ADRs for the same area.
Supersede one that covers the decision rather than adding a second.
There is no quota and no category that forces an ADR.

## File Format

One decision per file: `docs/adr/NNNN-kebab-slug.md`.

```markdown
---
applies-to:
  - "internal/service/enrollment/**"
source: "EDM-4868 design §4.5"
supersedes: ["0004"]
---

# {Short title that states the decision}

{1–3 sentences: the context, what was decided, and why.}

## Considered Options

{Optional. Only when a rejected alternative is worth remembering.}

## Consequences

{Optional. Only for non-obvious downstream effects.}
```

| Field | Required | Meaning |
|-------|----------|---------|
| `applies-to` | Yes | Repo-relative path globs the decision governs (`**` spans directories, `*` stays in one). A directory path covers everything under it. Cover every path the decision binds, including code the body or Consequences say must follow it, such as a sibling component that must take the same shape; an ADR loads only for the paths it names. `"**"` alone marks a cross-cutting decision that every change loads; use it only for decisions that bind the whole repository. |
| `source` | No | Where the decision came from: `{feature-key} design §{x.y}` (the section that states it) for a design decision, or the story key for a decision captured during implementation. |
| `supersedes` | No | ADR numbers this record replaces. |

There is no status, owner, or date field. A record in `docs/adr/` on the
default branch is in force; a record in an open pull request is
proposed; git records who decided and when.

## Lifecycle

- **Change:** write a new ADR with `supersedes`, list the old approach
  under Considered Options ("we did this, and dropped it, because…"), and
  delete the superseded file in the same change. Git keeps it.
- **Rescope:** when code an ADR governs moves, update its `applies-to`
  in place in the same change. The decision is unchanged, so this is not
  a supersede.
- **Retire:** delete an ADR that no longer meets the bar, or whose
  `applies-to` no longer matches any file.
- **Numbering:** never reuse a number. The script counts numbers deleted
  in git history as used.
- **Index:** `docs/adr/README.md` holds a generated index block. Never
  edit the block by hand; regenerate it with the script.
- **Legacy ADRs:** records without frontmatter, or with keys such as
  `status`, are read as they are. Add `applies-to` and drop unused keys
  when the record is next touched.

## Authority

1. **ADR in force.** Binding. Only a superseding ADR changes it.
2. **Design document.** Context, and the fallback where no ADR covers an
   area. When an ADR supersedes a design decision while the feature is
   still in delivery, the design is updated through the design
   workflow's `/revise`. After delivery, the ADR is the record and the
   design is left as written.
3. **Story.** Delivery scope. A story cannot override an ADR. It can
   surface the need for a new ADR.
4. **Code.** Conforms to 1 and delivers 3.

## Reading ADRs

Load the ADRs for the area a change touches with the shared script,
using a path relative to the calling file. `--rules reading` prints the
rules below above the digest, so a caller does not need to open this
file:

```bash
python3 {path-to}/_shared/scripts/adr.py applies --rules reading \
  --paths {repo-relative paths} [--source {feature-key}]
```

<!-- rules:reading:start -->
The digest contains every ADR whose `applies-to` matches a path, every
ADR whose `source` contains the `--source` text, and every cross-cutting
ADR, with their full text. Legacy ADRs without `applies-to` are listed by
title only; open one only when its title is relevant.

- **No `docs/adr/`:** proceed silently. Do not flag the absence and do
  not suggest creating ADRs upfront.
- **Respect the ADRs you loaded.** Follow them in plans, designs, and
  code. An ADR outranks the design document and the story.
- **Flag conflicts explicitly.** When a requirement or a planned approach
  contradicts an ADR, say so in the output: "Contradicts ADR-0007
  ({title}), because…". Never override an ADR silently, and never conform
  silently when a requirement demands the opposite. Read a requirement by
  its plain words: if it fits the ADR only under a reading you have to
  argue for, that is a conflict. The user decides: conform, or supersede
  the ADR with `/adr capture`.
- **Design fallback.** Workflows that load a design document use it only
  for areas no ADR covers.
<!-- rules:reading:end -->

## Conformance Review

`--rules conformance` prints this section and the four tests above
the digest, for a reviewer that does not read this file.

<!-- rules:conformance:start -->
Review callers apply this criterion to every change. When the digest
lists no ADR and the caller supplies no design context, only
Undocumented decision findings are possible. Report findings under the
category **Decision records**.

- **Deviation.** The change contradicts a decision in force: an ADR in
  the digest that no ADR added in the same change supersedes or, where
  no ADR covers the area, a decision stated in the supplied design
  context. Severity HIGH, blocking. Evidence quotes the decision and the
  conflicting code. Suggested fix: conform, or record a superseding ADR
  with `/adr capture` in the same change.
- **Undocumented decision.** The change makes a decision that passes all
  four tests in [When to Record One](#when-to-record-one) and no ADR
  records it. Severity MEDIUM, nonblocking. Suggested fix: `/adr capture`.
  In a repository without `docs/adr/`, report at most one, titled "First
  ADR candidate": the decision that most clearly passes all four tests.
  Its record starts the repository's ADRs.
- **Not findings:** choices that fail any of the four tests, and ADRs
  the change does not touch.
<!-- rules:conformance:end -->

## Recording ADRs

Only the `adr` skill writes ADR files. Invoke it as `/adr`:

- `/adr from-design` finds the decisions in a merged design and records
  the ones you confirm as ADRs.
- `/adr capture` records a decision made during implementation or review.

`adr.py lint` checks the ADR directory. Every write runs it, and
implement and ui-implement `/validate` run it when a branch changes
`docs/adr/` or renames or deletes files. It is not a command of its own.

Other workflows recommend these commands, with one exception: when the
user settles a decision in implement or ui-implement `/revise`, that
phase runs the capture Write step itself, so the user does not switch
commands. The user still confirms the draft before anything is written.
