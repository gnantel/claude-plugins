#!/usr/bin/env bash
# Builds a Rust application whose feature branch adds a module with a long
# header that only narrates the implementation: which function calls which,
# and what happens to the cursor, the stack and the vector.
set -euo pipefail

git init -q -b main
git config user.name "Eval"
git config user.email "eval@example.com"

cat > Cargo.toml <<'EOF'
[package]
name = "wiki-extract"
version = "0.1.0"
edition = "2021"
EOF
mkdir -p src
cat > src/main.rs <<'EOF'
//! Command-line tool that lists the template expansions in a wiki page.

fn main() {}
EOF
git add -A
git commit -q -m "Initial application"

git checkout -q -b add-expansion-scanner
cat > src/main.rs <<'EOF'
//! Command-line tool that lists the template expansions in a wiki page.

mod expansions;

fn main() -> std::io::Result<()> {
    let page = std::io::read_to_string(std::io::stdin())?;
    for expansion in expansions::find_expansions(&page) {
        println!("{:?} {}", expansion.kind, &page[expansion.span]);
    }
    Ok(())
}
EOF
cat > src/expansions.rs <<'EOF'
//! Finds the template calls and parameter references in a page of wiki markup.
//!
//! `find_expansions` walks the page's bytes with a `position` cursor. At each
//! step it first asks `opaque_block_length` whether a tag from `OPAQUE_TAGS`
//! starts here and, if so, jumps past the whole block. Otherwise a run of
//! opening braces is measured with `run_length` and pushed onto the
//! `open_runs` stack as a `BraceRun`, and a run of closing braces is handed to
//! `close_runs`. Any other byte just advances the cursor by one.
//!
//! `close_runs` loops while at least two closing braces are left. It takes the
//! run on top of the stack, calls `widest_expansion` to pick a width of three
//! or two, subtracts that width from both counts, appends an `Expansion` to
//! the vector, and pops the run once fewer than two of its braces remain.
//! When the scan ends, `find_expansions` returns the vector.

use std::ops::Range;

const OPAQUE_TAGS: [(&str, &str); 2] = [("<nowiki>", "</nowiki>"), ("<pre>", "</pre>")];

#[derive(Debug, Clone, Copy)]
pub enum Kind {
    TemplateCall,
    Parameter,
}

pub struct Expansion {
    pub kind: Kind,
    pub span: Range<usize>,
}

struct BraceRun {
    start: usize,
    unmatched: usize,
}

pub fn find_expansions(page: &str) -> Vec<Expansion> {
    let mut open_runs = Vec::new();
    let mut expansions = Vec::new();
    let mut position = 0;
    while position < page.len() {
        let rest = &page.as_bytes()[position..];
        if let Some(block_length) = opaque_block_length(rest) {
            position += block_length;
        } else if rest.starts_with(b"{{") {
            let length = run_length(rest, b'{');
            open_runs.push(BraceRun { start: position, unmatched: length });
            position += length;
        } else if rest.starts_with(b"}}") {
            let length = run_length(rest, b'}');
            close_runs(&mut open_runs, position, length, &mut expansions);
            position += length;
        } else {
            position += 1;
        }
    }
    expansions
}

fn opaque_block_length(rest: &[u8]) -> Option<usize> {
    OPAQUE_TAGS.iter().find_map(|(opening, closing)| {
        let body = rest.strip_prefix(opening.as_bytes())?;
        let body_length = body
            .windows(closing.len())
            .position(|window| window == closing.as_bytes())?;
        Some(opening.len() + body_length + closing.len())
    })
}

fn run_length(rest: &[u8], brace: u8) -> usize {
    rest.iter().take_while(|&&byte| byte == brace).count()
}

fn close_runs(
    open_runs: &mut Vec<BraceRun>,
    mut position: usize,
    mut unmatched_closing_braces: usize,
    expansions: &mut Vec<Expansion>,
) {
    while unmatched_closing_braces >= 2 {
        let Some(run) = open_runs.last_mut() else {
            return;
        };
        let (kind, width) = widest_expansion(run.unmatched.min(unmatched_closing_braces));
        run.unmatched -= width;
        unmatched_closing_braces -= width;
        position += width;
        expansions.push(Expansion {
            kind,
            span: run.start + run.unmatched..position,
        });
        if run.unmatched < 2 {
            open_runs.pop();
        }
    }
}

fn widest_expansion(braces: usize) -> (Kind, usize) {
    if braces >= 3 {
        (Kind::Parameter, 3)
    } else {
        (Kind::TemplateCall, 2)
    }
}
EOF
git add -A
git commit -q -m "List the template expansions in a page"
