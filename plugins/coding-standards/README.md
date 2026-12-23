# coding-standards

Personal coding style standards for Java, Python, Rust and TypeScript, with
narrow style reviewers that join `/pr-workflow:review-branch`.

## Install

```
/plugin marketplace add gnantel/claude-plugins
/plugin install coding-standards@personal
```

| Path | Purpose |
|---|---|
| `skills/coding-standards/standards/` | The rules: `general.md` plus one file per language |
| `skills/coding-standards/SKILL.md` | Loads the standards before Claude writes code |
| `agents/*-reviewer.md` | Style reviewers (Sonnet), each checking a narrow set of rule IDs |
| `clone_detection/` | Finds the copy-pasted code a change introduces, with [jscpd](https://github.com/kucherenko/jscpd) |
| `summary.md` | Short version to import into `~/.claude/CLAUDE.md` |

## Reviewers

| Reviewer | Checks |
|---|---|
| `comments-reviewer` | Comments, file headers and API docs |
| `docs-reviewer` | Markdown docs and manifest and skill descriptions: clear, not exhaustive, nothing that goes stale |
| `duplication-reviewer` | Logic that already exists in the repository, the standard library or a dependency |
| `naming-reviewer` | Function names, extraction quality and variable names |
| `organization-reviewer` | Feature-based organization, narrow visibility and static methods without instance state |
| `structure-reviewer` | Orchestrators, function and file length, predicates, negation operators, call order, constructor field order and nesting depth |
| `test-separation-reviewer` | Separate tests and no test-only code in implementations |

## Clone detection

`duplication-reviewer` runs `clone_detection/find_clones.py` and judges the
clones it lists. The script compares the whole repository and lists only the
clones that involve lines the change adds or rewrites.

It needs Python and jscpd, either the project's own
(`npm install --save-dev jscpd`) or one on the `PATH`
(`npm install -g jscpd`). Without jscpd it says so and the review carries on.

The defaults, in `clone_detection/default.jscpd.json`, set the smallest clone
worth reporting and skip dependencies, test fixtures and generated code. A
project with its own jscpd config, such as `.jscpd.json` or the `jscpd` key
of `package.json`, replaces them all. The whole repository is scanned either
way, whatever paths that config names.

To run the same check in CI, make this plugin's directory available to the
job, install jscpd, fetch enough history to reach where the branch forked,
and run this from the repository under check:

```bash
python3 <plugin-directory>/clone_detection/find_clones.py --base origin/main
```

It lists the clones in the job's log and doesn't fail the job when it finds
some, or when jscpd is missing or fails.

## Use

- Writing code: the `coding-standards` skill loads automatically.
- Reviewing: the reviewers run as part of `/pr-workflow:review-branch`, which comes
  from the [pr-workflow](../pr-workflow) plugin. Install it too for the issue,
  PR and review workflow.
