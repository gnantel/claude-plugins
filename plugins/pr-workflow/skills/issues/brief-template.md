Implement GitHub issue #{number} in `{repository}`: {title}.

The issue is the spec and its Done when is the bar. Lines marked `<<FILL: ...>>` are for the planning session to fill in before the session starts; delete a line that does not apply.

COMMON RULES
- You are the child session for this issue: implement it yourself and start no further child session. You own your PR until it merges, including the user's review comments.
- Read issue #{number} in full, including its comments: they hold scope decisions (`gh issue view {number} --comments`).
- Run `git fetch origin` first, then `pr-workflow:cleanup`, and base your branch on the latest `origin/<default>` in your own worktree at `.claude/worktrees/<issue-id>-<description>`, with your session's folder inside it (enter it with `EnterWorktree` if you started on the main checkout; never `cd` into a worktree elsewhere).
- Load the `coding-standards` skill before writing code.
- One PR, closing #{number} only. Anything out of scope becomes a new issue (use the `issues` skill), never part of this branch.
- Docs describe what is true now: no changelog wording, and no counts of growing lists (reviewers, skills, rules) or version numbers.
- Keep exactly one commit on the branch: amend every later fix into it with `git commit --amend`, including `review-branch` fixes, and update the message when a fix changes what the commit does. If you end up with several, squash them into one curated commit before the review is recorded.
- Compare the added lines with the estimate in the issue's `## Size` section before opening the PR (PR2). If you are well past it, stop and propose a split to the user instead of opening the PR.
- Verify Done when for real, not by reading the code.
- Ship with `pr-workflow:submit-pr`: local review, PR with `Closes #{number}`, Copilot loop, re-review, conflict check and rebase. Report whether Copilot reviewed the final head and how many threads are open.
- Record the review only with `review-branch` step 7, once its conditions hold: run its command, which writes the review marker, on its own, before the command that creates the PR. Never write the marker any other way. Never merge.
- Ask the user only when a decision is genuinely theirs.

THIS ISSUE
- Area: <<FILL: the files or area this issue touches>>
- Verify Done when by: <<FILL: the commands to run and what they must show>>
- Sibling sessions: <<FILL: sessions running in parallel and the files to stay out of, or "none running">>
- Version bumps: <<FILL: "skip, one follow-up bumps the whole batch", or "bump as usual">>
- Extra context: <<FILL: name translations for issues written before a reorganisation, the threat model, known tooling problems, or delete>>
