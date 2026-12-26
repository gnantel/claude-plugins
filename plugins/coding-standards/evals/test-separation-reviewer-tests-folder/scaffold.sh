#!/usr/bin/env bash
# Builds a Rust crate whose greeter feature keeps its greeting tests beside the
# code (old layout). The feature branch adds a farewell module with tests in
# the feature's tests folder, using a helper shared through tests/mod.rs, and
# adds one test to the existing old-layout greeting tests.
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"
printf '[package]\nname = "greeter"\nversion = "0.1.0"\nedition = "2021"\n' > Cargo.toml
mkdir -p src/greeter
printf '//! Greets people by name.\n\nmod greeter;\n\nfn main() {}\n' > src/main.rs
printf '//! The greeter feature.\n\nmod greeting;\n' > src/greeter/mod.rs
cat > src/greeter/greeting.rs <<'EOT'
//! Builds a greeting for a person.

pub fn greet(name: &str) -> String {
    format!("Hello, {name}!")
}

#[cfg(test)]
#[path = "greeting_tests.rs"]
mod tests;
EOT
cat > src/greeter/greeting_tests.rs <<'EOT'
//! Tests for greetings.

use super::*;

#[test]
fn greets_by_name() {
    assert_eq!(greet("Ada"), "Hello, Ada!");
}
EOT
git add -A
git commit -q -m "Initial crate"

git checkout -q -b add-farewell
printf '//! The greeter feature.\n\nmod farewell;\nmod greeting;\n\n#[cfg(test)]\nmod tests;\n' > src/greeter/mod.rs
cat > src/greeter/farewell.rs <<'EOT'
//! Builds a farewell for a person.

pub fn say_goodbye(name: &str) -> String {
    format!("Goodbye, {name}!")
}

#[cfg(test)]
#[path = "tests/farewell.rs"]
mod tests;
EOT
mkdir src/greeter/tests
printf '//! Test helpers shared by the greeter feature.\n\npub(super) mod helpers;\n' > src/greeter/tests/mod.rs
cat > src/greeter/tests/helpers.rs <<'EOT'
//! Names used across the greeter tests.

pub(in crate::greeter) fn sample_name() -> &'static str {
    "Ada"
}
EOT
cat > src/greeter/tests/farewell.rs <<'EOT'
//! Tests for farewells.

use super::*;
use crate::greeter::tests::helpers::sample_name;

#[test]
fn says_goodbye_by_name() {
    assert_eq!(say_goodbye(sample_name()), "Goodbye, Ada!");
}
EOT
cat >> src/greeter/greeting_tests.rs <<'EOT'

#[test]
fn greets_with_exclamation() {
    assert!(greet("Grace").ends_with('!'));
}
EOT
git add -A
git commit -q -m "Add farewell"
