# Smell Baseline

A fixed set of code smells from Martin Fowler's *Refactoring* (chapter 3)
that the reviewer checks against the diff even when the project documents
no coding standards. Adapted from the Standards axis of the `code-review`
skill in [mattpocock/skills](https://github.com/mattpocock/skills) at commit
`9169c92`, MIT License, Copyright (c) 2026 Matt Pocock.

## Rules

- **The project overrides.** A documented project standard (Coding
  Standards in the reviewer profile) always wins. Where it endorses
  something listed here, suppress the smell.
- **Always a judgement call.** Report a smell as a labelled heuristic
  ("Possible Feature Envy"), never as a violation. Severity LOW or
  MEDIUM, never blocking.
- **Skip what tooling enforces.** Linters, formatters, and type checkers
  in the profile's quality gates already cover their rules.
- **Report under Design.** Start the finding title with
  "Possible {smell}:" and quote the hunk as evidence.

## Smells

Each entry reads *what it is* → *how to fix*.

- **Mysterious Name:** a function, variable, or type whose name does not
  reveal what it does or holds. → Rename it; if no honest name comes,
  the design is unclear.
- **Duplicated Code:** the same logic shape appears in more than one hunk
  or file of the change. → Extract the shared shape and call it from
  both places.
- **Feature Envy:** a method that reaches into another object's data more
  than its own. → Move the method onto the data it uses.
- **Data Clumps:** the same few fields or parameters keep travelling
  together. → Bundle them into one type and pass that.
- **Primitive Obsession:** a primitive or string stands in for a domain
  concept that deserves its own type. → Give the concept a small type.
- **Repeated Switches:** the same `switch` or `if` cascade on the same
  type recurs across the change. → Replace it with polymorphism or one
  shared map.
- **Shotgun Surgery:** one logical change forces scattered edits across
  many files in the diff. → Gather what changes together into one
  module.
- **Divergent Change:** one file or module is edited for several
  unrelated reasons. → Split it so each module changes for one reason.
- **Speculative Generality:** abstractions, parameters, or hooks added
  for needs the change does not have. → Delete them; inline until a real
  need appears.
- **Message Chains:** long `a.b().c().d()` navigation the caller should
  not depend on. → Hide the walk behind one method on the first object.
- **Middle Man:** a class or function that mostly delegates onward. → Cut
  it and call the real target directly.
- **Refused Bequest:** a subclass or implementer that ignores or overrides
  most of what it inherits. → Drop the inheritance and use composition.
