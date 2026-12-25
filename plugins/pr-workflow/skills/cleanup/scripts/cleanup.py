"""Fast-forwards the local default branch, then removes local branches whose pull request merged, and their clean worktrees, skipping anything that could lose work."""

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from cli_tools.command import CommandFailed
from default_branch import update_default_branch
from git_repository import GitRepository, Worktree
from pull_requests import GitHubPullRequests, PullRequest

_REMOVED = "removed"
_WOULD_REMOVE = "would remove"
_SKIPPED = "skipped"


@dataclass(frozen=True)
class _Outcome:
    branch: str
    action: str
    detail: str = ""


def main() -> None:
    arguments = _parse_arguments()
    repository = GitRepository(Path.cwd())
    repository.fetch_prune()
    pull_requests = GitHubPullRequests(Path.cwd())
    default_branch = pull_requests.default_branch()
    print(update_default_branch(repository, default_branch, arguments.dry_run))
    outcomes = _clean_branches(repository, pull_requests, default_branch, arguments.dry_run)
    print(_report(outcomes))


def _parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Only report what would be removed.")
    return parser.parse_args()


def _clean_branches(repository: GitRepository, pull_requests, default_branch: str,
                    dry_run: bool) -> list[_Outcome]:
    checkouts = _checkouts_by_branch(repository)
    return [_clean_branch(branch, checkouts.get(branch, []), repository, pull_requests, dry_run)
            for branch in repository.local_branches() if branch != default_branch]


def _checkouts_by_branch(repository: GitRepository) -> dict[str, list[Worktree]]:
    checkouts: dict[str, list[Worktree]] = {}
    for worktree in repository.worktrees():
        if worktree.branch:
            checkouts.setdefault(worktree.branch, []).append(worktree)
    return checkouts


def _clean_branch(branch: str, checkouts: list[Worktree], repository: GitRepository,
                  pull_requests, dry_run: bool) -> _Outcome:
    if len(checkouts) > 1:
        return _Outcome(branch, _SKIPPED, "checked out in several worktrees")
    worktree = checkouts[0] if checkouts else None
    try:
        checked_head = repository.branch_head(branch)
        reason = _reason_to_keep(branch, checked_head, worktree, repository, pull_requests)
    except CommandFailed as failure:
        return _Outcome(branch, _SKIPPED, f"check failed: {failure.stderr.strip()}")
    if reason:
        return _Outcome(branch, _SKIPPED, reason)
    if dry_run:
        return _Outcome(branch, _WOULD_REMOVE, _worktree_detail(worktree))
    return _remove_branch_and_worktree(branch, checked_head, worktree, repository)


def _reason_to_keep(branch: str, checked_head: str, worktree: Worktree | None,
                    repository: GitRepository, pull_requests) -> str | None:
    return (_worktree_in_use_reason(worktree, repository)
            or _pull_request_reason(branch, checked_head, pull_requests)
            or _dirty_reason(worktree, repository))


def _worktree_in_use_reason(worktree: Worktree | None, repository: GitRepository) -> str | None:
    if worktree is None:
        return None
    if worktree.path == repository.current_worktree():
        return "current worktree"
    if worktree.path == repository.main_worktree():
        return "checked out in the main worktree"
    if worktree.locked:
        return f"worktree {worktree.path} is locked"
    return None


def _pull_request_reason(branch: str, checked_head: str, pull_requests) -> str | None:
    branch_pull_requests = pull_requests.for_branch(branch)
    open_pull = next((pull for pull in branch_pull_requests if pull.state == "OPEN"), None)
    if open_pull:
        return f"PR #{open_pull.number} is open"
    last_merged = _latest_merged(branch_pull_requests)
    if last_merged is None:
        return _closed_or_missing_reason(branch_pull_requests)
    return _unpushed_commits_reason(checked_head, last_merged)


def _latest_merged(branch_pull_requests: list[PullRequest]) -> PullRequest | None:
    merged = [pull for pull in branch_pull_requests if pull.state == "MERGED"]
    return max(merged, key=lambda pull: pull.merged_at or "", default=None)


def _closed_or_missing_reason(branch_pull_requests: list[PullRequest]) -> str:
    if branch_pull_requests:
        return f"PR #{branch_pull_requests[0].number} was closed without merging"
    return "no pull request found"


def _unpushed_commits_reason(checked_head: str, last_merged: PullRequest) -> str | None:
    if checked_head == last_merged.head:
        return None
    return f"local head differs from PR #{last_merged.number}'s final head (unpushed commits)"


def _dirty_reason(worktree: Worktree | None, repository: GitRepository) -> str | None:
    if worktree and not repository.is_clean(worktree.path):
        return f"worktree {worktree.path} has uncommitted or untracked changes"
    return None


def _worktree_detail(worktree: Worktree | None) -> str:
    return f"with worktree {worktree.path}" if worktree else ""


def _remove_branch_and_worktree(branch: str, checked_head: str, worktree: Worktree | None,
                                repository: GitRepository) -> _Outcome:
    try:
        if worktree:
            repository.remove_worktree(worktree.path)
    except CommandFailed as failure:
        return _Outcome(branch, _SKIPPED, f"git failed: {failure.stderr.strip()}")
    try:
        repository.delete_branch_at(branch, checked_head)
    except CommandFailed as failure:
        return _Outcome(branch, _SKIPPED, f"git failed: {failure.stderr.strip()}{_removed_worktree_note(worktree)}")
    return _Outcome(branch, _REMOVED, _worktree_detail(worktree))


def _removed_worktree_note(worktree: Worktree | None) -> str:
    return f" (worktree {worktree.path} was already removed)" if worktree else ""


def _report(outcomes: list[_Outcome]) -> str:
    if not outcomes:
        return "No local branches other than the default branch."
    return "\n".join(_describe(outcome) for outcome in outcomes)


def _describe(outcome: _Outcome) -> str:
    summary = f"{outcome.action} {outcome.branch}"
    if not outcome.detail:
        return summary
    return f"{summary}{_detail_separator(outcome)}{outcome.detail}"


def _detail_separator(outcome: _Outcome) -> str:
    return ": " if outcome.action == _SKIPPED else " "


if __name__ == "__main__":
    main()
