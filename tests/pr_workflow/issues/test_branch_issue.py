"""Tests for finding an issue from a branch name: an optional path prefix, then the issue number at the start of the last segment."""

import json

import pytest

import issues
from cli_tools import gh, git


def found_issue_number(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], branch: str) -> int | None:
    def read_json(*arguments: str, **options):
        if arguments[:2] == ("issue", "view"):
            return {"number": int(arguments[2]), "title": "Found", "state": "OPEN", "url": "url", "body": ""}
        return {"nameWithOwner": "owner/repo"} if arguments[:2] == ("repo", "view") else None

    monkeypatch.setattr(git, "read", lambda *arguments, **options: branch)
    monkeypatch.setattr(gh, "read_json", read_json)
    monkeypatch.setattr(gh, "paginate", lambda path: [])
    monkeypatch.setattr("sys.argv", ["issues.py", "for-branch"])
    issues.main()
    return json.loads(capsys.readouterr().out).get("number")


@pytest.mark.parametrize("branch", ["22-review-branch-submit-pr", "claude/22-review-branch-submit-pr-247cb5", "feature/22-x"])
def test_the_issue_number_starts_the_last_segment(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], branch: str) -> None:
    assert found_issue_number(monkeypatch, capsys, branch) == 22


@pytest.mark.parametrize("branch", ["main", "claude/fix-the-thing", "22/fix", "feature/22-x/other", "fix-22-thing"])
def test_a_last_segment_without_a_leading_issue_number_has_no_issue(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], branch: str) -> None:
    assert found_issue_number(monkeypatch, capsys, branch) is None
