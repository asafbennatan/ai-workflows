# From Design

Find the decisions in an approved design and record them as ADRs in the code
repository.
Run this in the code repository, after the design pull request has merged. Writing
an ADR here never changes the design document.

## Inputs

- The design document: a path, or a feature key. For a feature key, read
  `docs_repo_path` from the workspace config `.artifacts/config.json`
  and find the feature directory with
  `find "{docs_repo_path}" -type d -name "*{feature-key}*"`; the design is
  `design.md` in that directory. If the config is missing, no directory
  matches, or several do, ask the user for the path.
- The existing ADRs: `adr.py applies --source {feature-key}` plus
  `adr.py applies --paths` for the code areas the decisions govern.

## Select Decisions

1. **Find the decisions.** The design has no list of them; find them in
   the text. Read the section headings first, then these sections in full:
   - **§6 Alternatives Considered:** each row is a choice with the
     alternative it beat.
   - **§4 Design:** each subsection. A decision is a statement that fixes
     a shape later code must keep: who owns a resource or check, which
     store or scope a component uses, a transaction, ordering, or retry
     boundary, a protocol or format, a validation or security rule, or a
     deliberate departure from the existing pattern. Look for "must",
     "never", "only", "instead of", and rules stated as facts.
   - **§5 Interface Changes:** only entries that state a behavior rule,
     such as a scope, guard, exclusion, or validation bypass. Skip
     entries that only list endpoints or fields.
   - **Any text naming an ADR** (grep `ADR-[0-9]`): it follows,
     narrows, or supersedes that ADR.

   Do not list restated requirements, naming, or choices that had no
   real alternative. Merge a §6 row with the §4
   text that states the same decision. Give each candidate a number
   (`C1`, `C2`, ...), a one-line statement as a present-tense fact, and
   the section that states it, e.g. `§4.3`; that section is its
   `source`.
2. **Skip what is already recorded.** An ADR whose `source` names this
   feature key and states the same decision already covers it. Report
   it as recorded and move on.
3. **Apply the four tests** from the contract to each remaining
   candidate. Record a one-line reason for each candidate that fails a
   test.
4. **Confirm the list.** Show the candidates that pass, each with its
   section, and the ones that fail, each with its reason. Ask the user
   to add, drop, or merge entries. Continue only with the list the user
   confirms.
5. **Check for conflicts.** For each confirmed candidate, compare it with
   the loaded ADRs for the same area:
   - Same decision already recorded under another source: skip it and
     name the existing ADR.
   - The design says it supersedes or replaces an ADR: design review
     approved the replacement. Confirm it with the user and record it
     with `--supersedes {NNNN}`.
   - Contradicts an ADR in force and the design does not say so: present
     both to the user. The user either keeps the existing ADR (the
     candidate is not recorded; report the design as out of step) or
     supersedes it with this candidate.

## Record Decisions

1. **Draft each ADR.** Title states the decision. Body is 1–3 sentences
   condensed from the design text that states it: context, decision, reason. Keep
   the design's scope in the title and first sentence: if the decision
   covers one kind of resource or excludes cases ("OCI Repositories";
   "Git and HTTP Repositories are out of scope"), say so. Condensing
   "an OCI Repository" to "a Repository" makes the ADR bind work the
   design excluded. Add
   Considered Options only when the design names a rejected alternative
   whose rejection is not obvious, and Consequences only for non-obvious
   effects. Do not add facts the design does not state; if the reason is
   missing from the design, ask the user rather than inventing one.
   `applies-to`: globs for every path the decision binds, no wider,
   including code the decision says must follow it; confirm each against
   the repository with a glob or `git ls-files`.
   `source`: `{feature-key} design §{x.y}`.
2. **Confirm.** Show every drafted ADR and every confirmed candidate that
   did not become one, with its reason. Apply the user's edits. Write nothing
   until the user confirms.
3. **Write.** For each confirmed ADR, put the body in a temporary file
   outside the repository and run:

   ```bash
   python3 {adr.py} new --title "{title}" --applies-to "{glob}" \
     --source "{feature-key} design §{x.y}" [--supersedes {NNNN}] \
     --body-file {tmp-file}
   ```

   Then run `adr.py lint` and fix any error it reports.
4. **Report.** List the files written and deleted, the candidates not
   recorded with their reasons, and any conflict the user resolved.
   When an ADR superseded or contradicted the design and the feature is
   still in delivery (open stories remain), recommend the design
   workflow's `/revise` to update the design. Recommend committing the
   ADRs as their own small pull request.
