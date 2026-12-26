# Rust Standards

Extends `general.md`. Tooling: `cargo`, `rustfmt`, `clippy`, `cargo test`
(or `cargo nextest`), toolchain pinned with `rust-toolchain.toml`.

## RS1. `//!` file header (G6a)

Every source file starts with an inner doc comment stating the module's
purpose. Rationale that G6a allows, such as why a domain rule makes the module
treat some input as opaque, goes in the same `//!` block; a walkthrough of its
functions doesn't belong there.

```rust
//! Resolves wiktionary page redirects into canonical entry titles.
```

`///` doc comments on items follow G6b: only on the public API of a library
crate. In binaries and internal modules, do not add them.

## RS2. Function length (G3)

Hard max 100 lines, allowed because large `match` expressions are idiomatic.
A long function that is *not* mostly a `match` should stay near 50. Long
`match` arms are themselves candidates for extraction: each arm should
ideally be a single call or expression.

```rust
// Good
match command {
    Command::Add(item) => add_item(&mut store, item),
    Command::Remove(id) => remove_item(&mut store, id),
    Command::List => print_items(&store),
}
```

## RS3. Predicates (G7)

Extract to small `fn is_*` / `fn has_*` / `fn can_*` functions or methods,
including multi-clause match guards and `filter` closures.

```rust
// Bad
if token.kind == Kind::Ident && token.text.len() > 1 && token.text.chars().all(char::is_alphanumeric) {

// Good
if is_plain_identifier(&token) {
```

## RS4. Tests live in a `tests/` folder inside the feature (G8)

Unit tests do **not** go inline in the implementation file, and not in a
`foo_tests.rs` or `tests.rs` beside it. Each feature directory has a `tests/`
folder, so its source files read without the tests mixed in. The
implementation file only declares the test module:

```rust
// src/browser/commands.rs  ->  tests in src/browser/tests/commands.rs
#[cfg(test)]
#[path = "tests/commands.rs"]
mod tests;
```

- A leaf module `foo.rs` loads `tests/foo.rs` with `#[path]` as above. When
  its tests need several files, load `tests/foo/mod.rs` instead
  (`#[path = "tests/foo/mod.rs"]`) and declare the files there with `mod`.
- A `mod.rs` (or `lib.rs`/`main.rs`) declares `#[cfg(test)] mod tests;`,
  which loads `tests/mod.rs`.
- Fixtures and helpers used only by tests go under `tests/` too. A helper
  shared by several test files is declared in `tests/mod.rs` as
  `pub(super) mod helpers;`, and its items are `pub(in crate::feature)`.
  The feature's `mod.rs` then declares `mod tests;` even if it has no tests
  of its own, because the other test modules reach the helper through it. A
  plain `mod helpers;` fails with E0603. This is test code, not visibility
  widened for a test (G9).
- As a child module, a test module can `use super::*;` and reach private
  items, so no visibility changes are ever needed.
- The crate's top-level `tests/` directory is not for unit tests: it holds
  integration tests that use only the public API.
- An inline `#[cfg(test)] mod tests { ... }` with a body is a violation, and
  so is a new `foo_tests.rs` or `tests.rs` beside the code.

## RS5. No test-only code in implementation (G9)

- `#[cfg(test)]` appears in production files only on test module
  declarations (`mod tests;`). Never on functions, impls, fields or branches.
- Do not widen visibility (`pub`, `pub(crate)`, `pub(super)`) for tests; the
  child test module already sees private items.
- Test doubles come from traits: depend on a trait and implement it in the
  test module.

## RS6. No `pub` unless used outside the module (G14)

- Items, fields and methods start private. Add `pub(super)` or `pub(crate)`
  when other modules of the crate use them, and `pub` only for what other
  crates use. Prefer the narrower form.
- Never widen an item so a test can reach it (G9, RS5).
