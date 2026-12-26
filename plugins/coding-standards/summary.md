# Coding standards (summary)

Full rules: the `coding-standards` skill from the coding-standards plugin.
Load it before writing or changing Java, Python, Rust or TypeScript code.

- Many very short functions with clear names. Multi-step functions are
  orchestrators that only decide and delegate; each step is its own function.
- Hard max function length: 50 lines (Rust 100). Files over 300 lines are
  refactoring targets: split by concept.
- Clear, domain-specific variable names. No `data`, `tmp`, `res`.
- Comments almost never: make the code clearer instead. Every file starts
  with a purpose comment: short, plus any rationale needed to change it safely
  that the code can't say. API doc comments only in libraries.
- Extract hard-to-read or compound conditions into named predicates.
- Keep nesting shallow: at most two levels of nested blocks inside a
  function, preferably one in a longer function. Flatten with guard clauses,
  then extraction, then idioms. A third level is fine only when every fix
  would make the code harder to follow.
- Organize code by feature, never by layer (no top-level `services/`,
  `controllers/`, `models/`, `utils/`). A feature keeps its own code,
  config and tests together and exposes a small surface.
- Tests live in separate files. Rust and TypeScript keep them in a `tests/`
  folder inside the feature (TypeScript unless the project does otherwise).
  Rust: `#[cfg(test)] #[path = "tests/foo.rs"] mod tests;` beside `foo.rs`; a
  `mod.rs` loads `tests/mod.rs`. Never widen visibility or add test-only code
  for testability; interfaces/traits and injection are fine.
- Docs (READMEs, other Markdown, manifest and skill descriptions) are
  clear, not exhaustive: purpose, usage and key decisions, not the code in
  words. Detail goes close to the code. Never a changelog, and no specific
  versions (a minimum requirement is fine) or counts of things that grow.
- Order code top-down in call order: public functions in the order a
  caller uses them, each followed by the private helpers it calls that
  aren't already above it, depth first: each helper's whole subtree
  precedes the next sibling, branches in written order, any visibility
  (the second public function goes after the first one's whole helper
  tree); a private leaf utility called by three or more functions goes at the
  bottom. In test files, tests come first, a helper used by one test goes
  right below it and helpers used by several tests go at the bottom or in
  their own file.
- Write idiomatic code for each language (its standard library and
  established idioms); when unsure, work out the idiomatic way first. These
  explicit rules win where an idiom conflicts with them.
- Narrowest visibility by default: private unless used outside the module
  or class, through the construct (`private`, no `pub`, no `export`) or the
  convention (Python's leading `_`). Tests are not users.
- Don't duplicate logic: before writing it, search the repository, the
  standard library and existing dependencies for what it does, not just its
  name. Share between features through one feature's small surface or a
  concept-named feature, never a `utils` grab bag. Look-alike code with
  different rules is not duplication.
- Don't negate with `!` or `not`: call a negatively named predicate
  (`isUnsupported(x)`, not `!isSupported(x)`). The operator belongs only
  inside a small named predicate whose whole body is the negation. Fine
  where the language has no cleaner form: `instanceof`, `!=`, `is not None`,
  `not in`.
- Fields set from constructor parameters come first, in parameter order, and
  are assigned first in that order; other fields and assignments, and
  parameters that are not stored, come after. Statics are exempt.
- A method that uses no instance state and calls no instance method is
  static, private helpers included. Exempt: overrides, interface
  implementations, methods meant to be overridden, framework-called
  methods, and public methods of an injected service.
