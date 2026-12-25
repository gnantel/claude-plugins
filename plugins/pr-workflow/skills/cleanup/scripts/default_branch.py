"""Fast-forwards the local default branch to origin's; never merges, rebases or resets, and leaves the branch alone when that could lose work."""

from git_repository import GitRepository, Worktree
from cli_tools.command import CommandFailed


def update_default_branch(repository: GitRepository, branch: str, dry_run: bool) -> str:
    try:
        return _fast_forward_report(repository, branch, f"origin/{branch}", dry_run)
    except CommandFailed as failure:
        return _skipped(branch, f"git failed: {' '.join(failure.stderr.split())}")


def _fast_forward_report(repository: GitRepository, branch: str, remote_branch: str, dry_run: bool) -> str:
    local_head = repository.ref_head(f"refs/heads/{branch}")
    remote_head = repository.ref_head(f"refs/remotes/{remote_branch}")
    if local_head is None:
        return _skipped(branch, "no local branch")
    if remote_head is None:
        return _skipped(branch, f"{remote_branch} not found")
    if local_head == remote_head:
        return f"up to date {branch}"
    if _has_own_commits(repository, local_head, remote_head):
        return _skipped(branch, f"has commits that are not on {remote_branch}")
    checkouts = repository.checkouts_of(branch)
    skip_reason = _checkout_skip_reason(checkouts, repository)
    if skip_reason:
        return _skipped(branch, skip_reason)
    if dry_run:
        return f"would fast-forward {branch} to {remote_branch}"
    _fast_forward(repository, branch, local_head, remote_head, checkouts)
    return f"fast-forwarded {branch} to {remote_branch}"


def _skipped(branch: str, reason: str) -> str:
    return f"skipped {branch}: {reason}"


def _has_own_commits(repository: GitRepository, local_head: str, remote_head: str) -> bool:
    return not repository.is_ancestor(local_head, remote_head)


def _checkout_skip_reason(checkouts: list[Worktree], repository: GitRepository) -> str | None:
    if len(checkouts) > 1:
        return "checked out in several worktrees"
    if checkouts and repository.has_tracked_changes(checkouts[0].path):
        return f"worktree {checkouts[0].path} has uncommitted changes to tracked files"
    return None


def _fast_forward(repository: GitRepository, branch: str, local_head: str, remote_head: str,
                  checkouts: list[Worktree]) -> None:
    if checkouts:
        repository.fast_forward_worktree(checkouts[0].path, remote_head)
    else:
        repository.fast_forward_branch(branch, remote_head, local_head)

