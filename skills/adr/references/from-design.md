# From Design

Turn an approved design's Decisions list into ADRs in the code repository.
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

1. **Read the Decisions list.** Grep the design for the `# 10. Decisions`
   heading and read that section only. Each entry is one line:
   `- **DD-{N}** — {decision}. ({§ refs})`, optionally ending with
   `Supersedes ADR-{NNNN}: {reason}`. For each entry, read only the cited
   sections (grep the heading, then read that range) to get the reason and
   the rejected alternatives.
   - No §10 (a design written before the list existed): list candidate
     decisions from §4 and §6, numbered `C1`, `C2`, and ask the user to
     confirm the list before continuing. Use `{feature-key} design §{x.y}`
     as their source.
2. **Skip what is already recorded.** An ADR whose `source` names this
   design entry (`{feature-key} design DD-{N}`) already covers it. Report
   it as recorded and move on.
3. **Apply the four tests** from the contract to each remaining entry.
   The design author enumerated decisions; this step decides which ones
   become ADRs. Record a one-line reason for each entry that fails a test.
4. **Check for conflicts.** For each entry that passes, compare it with
   the loaded ADRs for the same area:
   - Same decision already recorded under another source: skip it and
     name the existing ADR.
   - Marked `Supersedes ADR-{NNNN}`: design review approved the
     replacement. Confirm it with the user and record it with
     `--supersedes {NNNN}`.
   - Contradicts an ADR in force without that mark: present both to the
     user. The user either keeps the existing ADR (the design entry is
     not recorded; report the design as out of step) or supersedes it
     with this entry.

## Record Decisions

1. **Draft each ADR.** Title states the decision. Body is 1–3 sentences
   condensed from the cited design text: context, decision, reason. Keep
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
   `source`: `{feature-key} design DD-{N}`.
2. **Confirm.** Show every drafted ADR and every entry that did not
   become one, with its reason. Apply the user's edits. Write nothing
   until the user confirms.
3. **Write.** For each confirmed ADR, put the body in a temporary file
   outside the repository and run:

   ```bash
   python3 {adr.py} new --title "{title}" --applies-to "{glob}" \
     --source "{feature-key} design DD-{N}" [--supersedes {NNNN}] \
     --body-file {tmp-file}
   ```

   Then run `adr.py lint` and fix any error it reports.
4. **Report.** List the files written and deleted, the entries not
   recorded with their reasons, and any conflict the user resolved.
   When an ADR superseded or contradicted the design and the feature is
   still in delivery (open stories remain), recommend the design
   workflow's `/revise` to update the design. Recommend committing the
   ADRs as their own small pull request.
