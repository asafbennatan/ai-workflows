# Capture

Record a decision made during implementation, review, or design
discussion. Two modes share the same contract and the same write step.

## Detect mode (default)

Use when a workflow recommends capture, or when the user asks to record
what was just decided.

1. **Gather candidates** from the current context: the conversation, the
   implementation plan's locked decisions, a review finding, or the
   branch diff (`git diff {base}...HEAD --stat`, then the relevant hunks
   only). A topic argument narrows the search.
2. **Apply the four tests** from the contract to each candidate. Most
   work produces zero or one ADR. Drop candidates that fail a test and
   say which test failed. A review thread that ends on a proposal is
   settled if the code adopted it: check the branch or the base for the
   proposed shape before dropping it as unsettled. For test 4, name the
   later work that must keep the decision; a constraint on a shared
   path, such as "this request adds no store reads", binds every change
   to that path, not only the handler where it was first stated.
3. **Deduplicate.** Run `adr.py applies --paths {paths the decision
   governs}`. If an ADR already covers the decision, stop. If the
   candidate contradicts an ADR in force, the new ADR supersedes it:
   confirm that with the user explicitly.
4. **Draft, confirm, write** as in [Write](#write).

## Grill mode (`--grill`)

Use when the user knows they are making a decision and wants to test it
before recording it.

1. **Find the decision.** Take it from the first that applies:
   - the topic argument (`/adr capture --grill "{topic}"`);
   - an open `**Decision needed:**` or `**ADR conflict:**` entry in the
     current implementation plan (`.artifacts/implement/*/02-plan.md`
     or `.artifacts/ui-implement/*/02-plan.md`); if there are several,
     ask which one;
   - otherwise ask the user "What decision are you making?" Do not
     guess from the code or the conversation.

   State it in one line ("Deciding: {A} vs {B} for {what}") and let the
   user correct it before the first question.
2. Interview the user one question at a time. For each question, give
   your recommended answer and why. When the code can answer a
   question, read it instead of asking.
3. Walk the decision's branches until each is settled: the options, the
   reason the chosen option wins, what it costs, what it rules out, and
   which code it governs.
4. Check each settled claim against the code and the loaded ADRs, and
   surface any contradiction immediately.
5. When the decision is settled, apply the four tests. If it fails one,
   tell the user it does not need an ADR and why. Otherwise draft,
   confirm, and write.

## Write

Implement and ui-implement `/revise` also run this section directly for
a decision the user has just settled. They supply the decision, the
options, and the story key, so Detect and Grill do not run.

1. Draft: a title that states the decision; a 1–3 sentence body with the
   context, the decision, and the reason; Considered Options and
   Consequences only when they carry weight. `applies-to`: globs for
   every path the decision binds, no wider: the code that made the
   decision and any code the body or Consequences say must follow it.
   Where that code does not exist yet, scope the directory it will live
   in. Check each glob against the repository.
   `source`: the story key, or the feature key and design entry when the
   decision refines a design. When superseding, list the old approach
   under Considered Options with the reason it was dropped.
2. Show the draft. Apply the user's edits. Write nothing until the user
   confirms.
3. Put the body in a temporary file outside the repository and run:

   ```bash
   python3 {adr.py} new --title "{title}" --applies-to "{glob}" \
     [--source "{source}"] [--supersedes {NNNN}] --body-file {tmp-file}
   ```

4. Run `adr.py lint` and fix any error it reports.
5. Report the file written and any file deleted. If the ADR overrides a
   decision in a design that is still in delivery, recommend the design
   workflow's `/revise`. When the capture happened inside an
   implementation branch, the ADR belongs in that branch's pull request.
