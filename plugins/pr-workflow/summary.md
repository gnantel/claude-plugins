# Pull requests (summary)

Full rules: `standards/pull-requests.md` in the pr-workflow plugin.

- Every change starts from a leaf GitHub issue written before the work
  (scope, out of scope, done when); use the `issues` skill. Work needing
  several PRs is a parent issue split into sub-issues first.
- Each leaf is one concern (shared groundwork and its first use are
  separate leaves) with an estimate of added lines in its `## Size`
  section. A leaf well past its estimate stops, and a split is proposed,
  before its PR is opened (PR2).
- One PR closes exactly one leaf issue (`Closes #<n>`). In scope: the
  issue, fixes to its own changes within that scope, and minimal
  supporting changes.
- Anything else that comes up while a PR is open, including a new request
  from the user, becomes a new issue and its own branch and PR, unless the
  user explicitly says to include it. Never add it to the branch that
  happens to be checked out.
- Problems noticed in passing and follow-ups become issues. Scope decisions
  made in discussion go on the issue as a comment.
- Review locally with `review-branch` (it never creates a PR); use
  `submit-pr` to go from a reviewed branch to a PR ready for human review.
- A PR reaches human review as one commit. Amend every later fix into the
  branch's commit with `git commit --amend`, including fixes before review,
  from `review-branch` and from Copilot, and update the message when a fix
  changes what it does. Squash only as a backstop, before the review is
  recorded. Once a person has reviewed, fixes are new commits.
- Answer the user's review on GitHub (the user is the account `gh` is
  signed in as): reply to every submitted thread they started after the
  fix is pushed, naming the commit. Implemented suggestion or question:
  reply, resolve. Disagreement or their decision: reply, leave open.
- Post with the loop's `copilot_review.py reply` and `resolve`. Ignore the
  user's pending (unsubmitted) review and leave threads unanswered while a
  draft exists. Other people's threads stay theirs: report them.
- Implement each leaf issue in its own child session (PR9): when the user
  says to start an issue, start one with the brief from the `issues` skill,
  tell the user and link it. The child owns its PR until it merges, so
  forward review comments to it. A child implements its issue itself and
  starts no child. Exceptions: the user asks to do it in the current
  session, or no tool can start sessions; then say so.
