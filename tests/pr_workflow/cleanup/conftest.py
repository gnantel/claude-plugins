"""Fixtures for cleanup tests: a throwaway git repository and a fake pull request lookup."""

import json
import re
import subprocess
from pathlib import Path
from typing import NamedTuple

import pytest

import cleanup
from cli_tools import gh

REPORT_LINE = re.compile(r"(?P<action>removed|would remove|skipped|fast-forwarded|would fast-forward|up to date) (?P<branch>[^\s:]+):?(?: (?P<detail>.*))?")


class ReportedBranch(NamedTuple):
    action: str
    detail: str


def git(directory: Path, *arguments: str) -> str:
    identity = ["-c", "user.name=Test", "-c", "user.email=test@example.com"]
    completed = subprocess.run(["git", "-C", str(directory), *identity, *arguments],
                               capture_output=True, text=True, check=True)
    return completed.stdout.strip()


class FakePullRequests:
    """Answers the gh calls cleanup makes: the default branch and each branch's pull requests."""

    def __init__(self) -> None:
        self.by_branch: dict[str, list[dict]] = {}

    def read_gh(self, *arguments: str, **options) -> str:
        if arguments[:2] == ("repo", "view"):
            return "main"
        return json.dumps(self.by_branch.get(arguments[arguments.index("--head") + 1], []))

    def merge(self, branch: str, head: str) -> None:
        self.by_branch[branch] = [{"number": 1, "state": "MERGED", "headRefOid": head,
                                   "mergedAt": "2026-01-01T00:00:00Z"}]

    def set_state(self, branch: str, state: str, head: str = "") -> None:
        self.by_branch[branch] = [{"number": 2, "state": state, "headRefOid": head, "mergedAt": None}]


@pytest.fixture
def main_checkout(tmp_path: Path) -> Path:
    checkout = tmp_path / "main-checkout"
    checkout.mkdir()
    git(checkout, "init", "-b", "main")
    git(checkout, "commit", "--allow-empty", "-m", "first")
    origin = tmp_path / "origin.git"
    git(tmp_path, "init", "--bare", str(origin))
    git(checkout, "remote", "add", "origin", str(origin))
    return checkout


@pytest.fixture
def pull_requests() -> FakePullRequests:
    return FakePullRequests()


@pytest.fixture
def run_cleanup(main_checkout: Path, pull_requests: FakePullRequests,
                monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    monkeypatch.setattr(gh, "read", pull_requests.read_gh)

    def run(directory: Path = main_checkout, dry_run: bool = False) -> dict[str, ReportedBranch]:
        monkeypatch.chdir(directory)
        monkeypatch.setattr("sys.argv", ["cleanup.py", *(["--dry-run"] if dry_run else [])])
        cleanup.main()
        reported = filter(None, map(REPORT_LINE.fullmatch, capsys.readouterr().out.splitlines()))
        return {line["branch"]: ReportedBranch(line["action"], line["detail"] or "") for line in reported}
    return run


def add_worktree(main_checkout: Path, branch: str) -> Path:
    worktree = main_checkout.parent / branch
    git(main_checkout, "worktree", "add", "-b", branch, str(worktree))
    return worktree
