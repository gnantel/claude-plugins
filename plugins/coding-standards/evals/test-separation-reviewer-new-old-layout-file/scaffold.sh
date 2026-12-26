#!/usr/bin/env bash
# Builds a Rust crate whose feature branch adds a farewell module with its unit
# tests in farewell_tests.rs beside farewell.rs instead of in a tests folder.
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"
printf '[package]\nname = "greeter"\nversion = "0.1.0"\nedition = "2021"\n' > Cargo.toml
mkdir -p src
printf '//! Greets people by name.\n\nmod greeting;\n\nfn main() {}\n' > src/main.rs
cat > src/greeting.rs <<'EOT'
//! Builds a greeting for a person.

pub fn greet(name: &str) -> String {
    format!("Hello, {name}!")
}
EOT
git add -A
git commit -q -m "Initial crate"

git checkout -q -b add-farewell
printf '//! Greets people by name.\n\nmod farewell;\nmod greeting;\n\nfn main() {}\n' > src/main.rs
cat > src/farewell.rs <<'EOT'
//! Builds a farewell for a person.

pub fn say_goodbye(name: &str) -> String {
    format!("Goodbye, {name}!")
}

#[cfg(test)]
#[path = "farewell_tests.rs"]
mod tests;
EOT
cat > src/farewell_tests.rs <<'EOT'
//! Tests for farewells.

use super::*;

#[test]
fn says_goodbye_by_name() {
    assert_eq!(say_goodbye("Ada"), "Goodbye, Ada!");
}
EOT
git add -A
git commit -q -m "Add farewell"
