"""The rules that tie a branch or its pull request to an issue: the repository of
an issue a pull request closes, and the issue number a branch name carries."""

import re

_BRANCH_ISSUE_NUMBER = re.compile(r"(?:^|/)(\d+)-[^/]*$")


def closes_in_other_repository(reference: dict, repository: str) -> bool:
    return closing_reference_repository(reference) != repository


def closing_reference_repository(reference: dict) -> str:
    return f"{reference['repository']['owner']['login']}/{reference['repository']['name']}"


def issue_number_in_branch_name(branch: str) -> int | None:
    found = _BRANCH_ISSUE_NUMBER.search(branch)
    return int(found.group(1)) if found else None
