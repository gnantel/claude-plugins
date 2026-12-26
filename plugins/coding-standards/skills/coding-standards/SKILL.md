---
name: coding-standards
description: The user's personal coding standards for Java, Python, Rust and TypeScript - short well-named functions, orchestrator methods, length limits, near-zero comments with a required file header, extracted predicates, tests kept separate and no test-only code in implementations. Use before writing, modifying or refactoring code in any of these languages, and when reviewing code against the user's standards.
---

# Coding Standards

The full standards are in the `standards/` directory next to this file:

- `standards/general.md`: rules for every language, thresholds and rule IDs.
- `standards/python.md`, `standards/rust.md`, `standards/typescript.md`,
  `standards/java.md`: language specifics.

Before writing or changing code, read `general.md` and the file for the
language you are working in. Apply the rules as you write, not afterwards.

The ones most often missed:

1. **G2/G3:** split work into many short, well-named functions. Orchestrators
   only decide and delegate. Hard max 50 lines (Rust 100).
2. **G6:** don't write comments; make the code clearer instead. The one
   required comment is the file header (G6a).
3. **G7:** extract hard-to-read or compound conditions into named predicates.
4. **G8/G9:** tests in separate files (Rust and TypeScript: a `tests/`
   folder inside the feature unless the TypeScript project does otherwise;
   layout in the language file). Never widen
   visibility or add test-only code for testability.
5. **G10:** organize by feature, never by layer. Put new code in the
   feature it belongs to; no top-level `services/`, `models/` or `utils/`.
6. **G11:** write idiomatic code for the language; when unsure, work out the
   idiomatic way first. The explicit rules above win over idiom.
7. **G12:** docs and descriptions say what is true: purpose, usage and key
   decisions, not a walkthrough of the code. No changelog wording, specific
   versions (a minimum requirement is fine) or counts of things that grow.
8. **G13:** order code top-down in call order: public functions in the
   order a caller uses them, each followed by the private helpers it calls
   that aren't already above it, depth first. A second public function goes
   after the first one's whole helper tree. Each helper's complete subtree
   precedes the next sibling helper, branches in written order. A private
   leaf utility called by three or more functions goes at the bottom. In test
   files, tests come first, a helper used by one test goes right below it and
   helpers used by several tests go at the bottom or in their own file.
9. **G14:** narrowest visibility by default: private unless something
   outside the module or class uses it, through the construct or, in
   Python, a leading `_`. Tests are not users.
10. **G15:** don't duplicate logic. Before writing a helper, search the
    repository, the standard library and the existing dependencies for what
    it does, not just its name. Share between features as G10 says, never
    through a `utils` grab bag. Look-alike code with different rules is fine.
11. **G16:** keep nesting shallow: at most two levels of nested blocks inside
    a function, preferably one in a longer function. Flatten with guard
    clauses, then extraction, then idioms. A third level is fine only when
    every fix would make the code harder to follow.
12. **G17:** don't negate with `!` or `not`. Call a negatively named
    predicate instead (`isUnsupported(x)`, not `!isSupported(x)`). The
    operator belongs only inside a small named predicate whose whole body is
    the negation.
13. **G18:** fields set from constructor parameters come first, in
    parameter order, and the constructor assigns them first in that order.
    Other fields and assignments come after, and so do parameters that are
    not stored. Static fields and constants are exempt.
14. **G19:** a method that uses no instance state and calls no instance
    method is static, private helpers included. Exempt: overrides,
    interface implementations, methods meant to be overridden, methods a
    framework calls on an instance, and public methods of an injected
    service.

When you finish a change, check your own diff against these rules before
reporting it done. For a full review, the user runs `/pr-workflow:review-branch`.
