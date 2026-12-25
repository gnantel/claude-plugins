---
name: issues
description: Issue-first work - every change starts from a leaf GitHub issue written before the work, and each pull request closes exactly one leaf issue. Use before starting any change (find or open its issue, split it into sub-issues if it needs several PRs), when new work comes up while a PR is open, and when recording follow-ups or scope decisions.
---

# Issues

Helper: `python3 ${CLAUDE_SKILL_DIR}/scripts/issues.py <command>` (prints JSON,
needs gh 2.104 or later for sub-issues):

| Command | Does |
|---|---|
| `show <n>` | The issue's body, comments (each marked `trusted` when written by the repository's owner, a member or a collaborator), state, parent, sub-issues and `is_leaf` |
| `for-branch` | The issue the current branch implements: its PR's closing issue (refused if it's in another repository), or the `<issue-id>-` branch name, marked `stacked` when the PR isn't based on the default branch |
| `create --title <t> --body-file <path> [--parent <n>] [--label <l>]` | Creates an issue, as a sub-issue if `--parent` is given |
| `link <parent> <child>` | Makes an existing issue a sub-issue |
| `brief <n>` | Prints the brief for a child session implementing the issue: the fixed rules filled in with the issue number, title and repository, and the parts that vary marked `<<FILL: ...>>` (plain text, not JSON) |

## Before starting a change

1. Find its issue, or create one from the user's request **before** writing
   code. The body has `## Scope` (the purpose, one or two sentences), `## Out
   of scope` (related work left for other issues), `## Size` (the estimate,
   see "Sizing and splitting") and `## Done when`.
2. If it needs more than one PR, it is a parent: split it into sub-issues,
   one per PR, and work on a leaf. Only leaves get PRs. See "Sizing and
   splitting".
3. The issue is implemented in a child session of its own, not in the
   session the user is planning with (rule PR9, which also gives the
   exceptions). When the user says to start it, follow "Delegating to child
   sessions", even for a single issue. A child session implements its issue
   itself and starts no further child session.
4. The implementing session works in a git worktree of its own at
   `.claude/worktrees/<issue-id>-<description>` (Claude Code's own
   convention), on a branch named `<issue-id>-<description>` (for example
   `6-issue-linked-prs`), cut from the freshly fetched remote default
   branch: `git fetch origin`, then
   `git worktree add -b <branch> .claude/worktrees/<issue-id>-<description> origin/<default>`.
   The session's folder must be that worktree: a child session starts in
   it, or enters it with `EnterWorktree` if it started on the main
   checkout. Don't create a worktree elsewhere and `cd` into it: the
   branch-review hook, the review marker and the session folder must be the
   same place. Right after the
   fetch, run `pr-workflow:cleanup` to remove local branches and worktrees
   whose PRs merged; it never touches the current worktree or its branch.
   Never cut from a
   local default branch that may be stale. When the change deliberately
   stacks on an open PR (rule PR3), cut from that PR's freshly fetched
   branch (`origin/<parent-branch>`) instead.
5. If the session is already in a worktree, run `git fetch origin` (then
   `pr-workflow:cleanup`) and check
   that the branch contains its base, `origin/<default>` or the parent
   branch it stacks on
   (`git merge-base --is-ancestor origin/<base> HEAD`). If it doesn't and
   the branch has no commits of its own yet, recut it from that base.

## Sizing and splitting

- **A leaf is one concern, reviewable in one sitting** (PR2). Split shared
  groundwork from its first use, two features from each other, and a
  refactoring from the behaviour that needs it. If the scope needs "and" to
  describe it, split it.
- **Estimate each leaf** in its `## Size` section: added lines, production
  and test separately. Show every estimate to the user with the issue. About
  400 added lines, tests included, is a prompt to think, not a limit: for a
  leaf expected to be clearly more than that, say how it could be split and
  wait for the user's decision before any code exists. Other leaves need no
  wait.
- **A leaf well past its estimate stops before its PR is opened** (PR2): propose
  which part ships first and which becomes a new sub-issue.
- **Order sub-issues by dependency.** Each sub-issue body has a `## Depends
  on` section naming the sub-issues it needs merged first (`None` when it
  needs nothing). Prefer splits where as many sub-issues as possible are
  independent, so they run in parallel, each cut from the latest default
  branch.
- **A dependent sub-issue waits for its dependency to merge.** Stacking a PR
  on an open PR (rule PR3) is the exception, for a long dependent chain
  when review is slow.
- **State a threat model when the code guards, validates or hardens
  something.** Under `## Scope`, say what it defends against and what it
  deliberately does not. A hook that stops Claude forgetting a review is a
  guard rail, not a security boundary. Reviewers then judge the change
  against that, instead of arguing edge cases the issue ruled out.

## While working

- **New work that comes up** (a new request, a problem noticed in passing)
  becomes a new issue, with `--parent` when it belongs to a larger goal. It
  does not go into the current branch unless the user explicitly says so.
- **Scope decisions made during discussion** go on the issue as a comment,
  so the issue stays the true record of what the PR should contain.
- **Follow-ups** are new issues, not notes in a PR description.

## Opening the PR

The description includes `Closes #<n>` for exactly one leaf issue.

## Delegating to child sessions

The session the user plans with writes leaf issues and, when the user says to
start one (rule PR9), starts a child session for it, usually on a cheaper
model. The child starts with a fresh context, so its brief is the strongest
lever for getting it to follow the rules.

1. Run `brief <n>` for the issue. The fixed rules (implement the issue
   yourself and start no further child session, own the PR until it merges,
   read the issue and its comments, fetch and branch from
   `origin/<default>`, load `coding-standards`, one PR per leaf issue, docs describe what is true,
   one commit amended in place, compare its size with the issue's estimate
   before the PR, verify Done when for real, ship with
   `pr-workflow:submit-pr`, record the review only with `review-branch` step
   7, never merge, ask only for the user's decisions) live in
   `brief-template.md` next to this file.
   Edit the template to change them for every brief.

   If the issue isn't on GitHub, fill in the template by hand: `{number}`,
   `{title}` and `{repository}`, with `GitHub issue` in the first line
   becoming `issue`. The child can't look the issue up, so end the brief
   with a `THE ISSUE` section holding its full text and any comments you
   were given. The read-the-issue rule is never dropped: it becomes this
   line, as written, even when there are no comments.

   `- Read issue #{number} in full under THE ISSUE below, including any comments there: they hold scope decisions. It isn't on GitHub: use that text as the issue, also in review-branch, and look nothing up.`

   Keep every other fixed rule as it is.
2. Replace each `<<FILL: ...>>` line, or delete it when it doesn't apply:
   the files or area, how to verify Done when for this issue, sibling
   sessions and the files to stay out of, whether to skip version bumps
   while a batch runs, and extra context (name translations for issues
   written before a reorganisation, the threat model, known tooling
   problems). Fill in only what the request or the issue states. A part
   nobody has decided, such as the version-bump policy, stays marked and is
   put to the user, never guessed.
3. Start the child session with the finished brief, tell the user and link
   the session. Write no code in the planning session.
4. While the child works, it owns its PR, including the user's review
   comments: forward them to it instead of fixing them. After the merge, run
   `pr-workflow:cleanup` and offer to archive the child session.

Running several child sessions at once:

- Each needs its own worktree under `.claude/worktrees/`, and its session
  runs in that worktree. Starting them from a session opened on a
  folder that isn't a git repository (such as `~/work`) makes them share
  one checkout.
- Group issues so that no two running sessions touch the same files, and
  order the rest by dependency (see "Sizing and splitting").
- Keep only a few sessions running at once, to stay within usage limits.
