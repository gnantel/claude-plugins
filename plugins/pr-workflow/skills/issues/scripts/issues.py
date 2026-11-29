"""Command-line helper for issue-first work: shows an issue with all its comments and sub-issues, finds the issue a branch implements, creates issues, links sub-issues, and renders the brief for a child session. Requires gh 2.104 or later for sub-issue support."""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from cli_tools import gh, git
from cli_tools.command import CommandFailed

_BRANCH_ISSUE_NUMBER = re.compile(r"(?:^|/)(\d+)-[^/]*$")
_TRUSTED_ASSOCIATIONS = {"OWNER", "MEMBER", "COLLABORATOR"}
_BRIEF_TEMPLATE = Path(__file__).resolve().parent.parent / "brief-template.md"
_ISSUE_FIELDS = "number,title,state,url,body,parent,subIssues"


def main() -> None:
    args = _parse_arguments()
    try:
        output = args.command(args)
    except CommandFailed as failure:
        sys.exit(str(failure))
    print(output if isinstance(output, str) else json.dumps(output, indent=2))


def _parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    show = commands.add_parser("show", help="Show an issue, all its comments, its parent and sub-issues.")
    show.add_argument("number", type=int)
    show.set_defaults(command=lambda args: _issue(args.number))
    branch = commands.add_parser("for-branch", help="Find the issue the current branch implements.")
    branch.set_defaults(command=lambda args: _issue_for_branch())
    create = commands.add_parser("create", help="Create an issue, optionally as a sub-issue.")
    create.add_argument("--title", required=True)
    create.add_argument("--body-file", required=True)
    create.add_argument("--parent", type=int, help="Parent issue number.")
    create.add_argument("--label", action="append", default=[])
    create.set_defaults(command=lambda args: _create_issue(args.title, args.body_file, args.parent, args.label))
    link = commands.add_parser("link", help="Make an existing issue a sub-issue of another.")
    link.add_argument("parent", type=int)
    link.add_argument("child", type=int)
    link.set_defaults(command=lambda args: _link_sub_issue(args.parent, args.child))
    brief = commands.add_parser("brief", help="Print the brief for a child session implementing an issue.")
    brief.add_argument("number", type=int)
    brief.set_defaults(command=lambda args: _brief_for_issue(args.number))
    return parser.parse_args()


def _issue(number: int) -> dict:
    found = gh.read_json("issue", "view", str(number), "--json", _ISSUE_FIELDS)
    sub_issues = [{"number": sub["number"], "title": sub["title"], "state": sub["state"]}
                  for sub in (found.get("subIssues") or {}).get("nodes", [])]
    return {
        "number": found["number"],
        "title": found["title"],
        "state": found["state"],
        "url": found["url"],
        "is_leaf": not sub_issues,
        "parent": (found.get("parent") or {}).get("number"),
        "sub_issues": sub_issues,
        "body": found["body"],
        "comments": _all_comments(number),
    }


def _all_comments(number: int) -> list[dict]:
    comments = gh.paginate(f"repos/{_repository()}/issues/{number}/comments")
    return [{"author": (comment.get("user") or {}).get("login"),
             "trusted": comment.get("author_association") in _TRUSTED_ASSOCIATIONS,
             "body": comment["body"]}
            for comment in comments]


def _issue_for_branch() -> dict:
    pull = gh.read_json("pr", "view", "--json", "closingIssuesReferences,baseRefName", allow_failure=True)
    references = (pull or {}).get("closingIssuesReferences", [])
    if len(references) > 1:
        return {"error": "The PR closes several issues; it must close exactly one leaf issue."}
    if references and _reference_repository(references[0]) != _repository():
        return {"error": f"The PR closes an issue in another repository ({_reference_repository(references[0])})."}
    if references:
        return _issue(references[0]["number"])
    return _issue_from_branch_name(stacked=_is_stacked(pull))


def _reference_repository(reference: dict) -> str:
    return f"{reference['repository']['owner']['login']}/{reference['repository']['name']}"


def _issue_from_branch_name(stacked: bool) -> dict:
    branch_number = _BRANCH_ISSUE_NUMBER.search(git.read("branch", "--show-current", allow_failure=True))
    if branch_number is None:
        return {"error": "No issue found: the branch has no PR closing an issue, and the last segment of its name doesn't start with one."}
    found = _issue(int(branch_number.group(1)))
    return {**found, "stacked": True} if stacked else found


def _is_stacked(pull: dict | None) -> bool:
    return bool(pull) and pull.get("baseRefName") != _default_branch()


def _default_branch() -> str:
    return gh.read_json("repo", "view", "--json", "defaultBranchRef")["defaultBranchRef"]["name"]


def _create_issue(title: str, body_file: str, parent: int | None, labels: list[str]) -> dict:
    arguments = ["issue", "create", "--title", title, "--body-file", body_file]
    if parent is not None:
        arguments += ["--parent", str(parent)]
    for label in labels:
        arguments += ["--label", label]
    url = gh.read(*arguments)
    return {"number": int(url.rsplit("/", 1)[1]), "url": url, "parent": parent}


def _link_sub_issue(parent: int, child: int) -> dict:
    gh.run("issue", "edit", str(parent), "--add-sub-issue", str(child))
    return {"parent": parent, "child": child}


def _brief_for_issue(number: int) -> str:
    issue_summary = gh.read_json("issue", "view", str(number), "--json", "number,title")
    return _render_brief(_BRIEF_TEMPLATE.read_text(), issue_summary["number"], issue_summary["title"], _repository())


def _render_brief(template: str, number: int, title: str, repository_name: str) -> str:
    return template.format(number=number, title=title, repository=repository_name)


def _repository() -> str:
    return gh.read_json("repo", "view", "--json", "nameWithOwner")["nameWithOwner"]


if __name__ == "__main__":
    main()
