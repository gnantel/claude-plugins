"""GitHub access for the Copilot review loop through the gh CLI: the signed-in user, pull request state, reviews, review threads (comments carry PENDING when they belong to an unsubmitted review), and thread replies."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from cli_tools import gh
from cli_tools.command import CommandFailed

COPILOT_REST_LOGIN = "copilot-pull-request-reviewer[bot]"
COPILOT_GRAPHQL_LOGIN = "copilot-pull-request-reviewer"

_COMMENT_FIELDS = "pageInfo { hasNextPage endCursor } nodes { author { login __typename } body url state }"

_THREADS_QUERY = """
query($owner: String!, $name: String!, $number: Int!, $after: String) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) {
      reviewThreads(first: 100, after: $after) {
        pageInfo { hasNextPage endCursor }
        nodes { id isResolved isOutdated path line comments(first: 100) { %s } }
      }
    }
  }
}
""" % _COMMENT_FIELDS

_THREAD_COMMENTS_QUERY = """
query($thread: ID!, $after: String) {
  node(id: $thread) {
    ... on PullRequestReviewThread { comments(first: 100, after: $after) { %s } }
  }
}
""" % _COMMENT_FIELDS

_THREAD_ROOT_QUERY = """
query($thread: ID!) {
  node(id: $thread) {
    ... on PullRequestReviewThread {
      pullRequest { number repository { nameWithOwner } }
      comments(first: 1) { nodes { databaseId: fullDatabaseId } }
    }
  }
}
"""

_RESOLVE_MUTATION = """
mutation($thread: ID!) {
  resolveReviewThread(input: {threadId: $thread}) { thread { isResolved } }
}
"""


def pull_request(number: int | None) -> dict:
    selector = [] if number is None else [str(number)]
    pull = gh.read_json("pr", "view", *selector, "--json", "number,headRefOid,headRefName,baseRefName,isCrossRepository")
    repository = gh.read_json("repo", "view", "--json", "nameWithOwner")
    return {
        "repo": repository["nameWithOwner"],
        "number": pull["number"],
        "head": pull["headRefOid"],
        "head_ref": pull["headRefName"],
        "base": pull["baseRefName"],
        "from_fork": pull["isCrossRepository"],
    }


def viewer_login() -> str:
    return gh.graphql("query { viewer { login } }")["viewer"]["login"]


def current_head(repo: str, number: int) -> str:
    return gh.read_json("api", f"repos/{repo}/pulls/{number}")["head"]["sha"]


def reviews(repo: str, number: int) -> list[dict]:
    return gh.paginate(f"repos/{repo}/pulls/{number}/reviews")


def has_pending_review(repo: str, number: int) -> bool:
    return any(review["state"] == "PENDING" for review in reviews(repo, number))


def review_comment_count(repo: str, number: int, review_id: int) -> int:
    return len(gh.paginate(f"repos/{repo}/pulls/{number}/reviews/{review_id}/comments"))


def conversation_comments(repo: str, number: int) -> list[dict]:
    return gh.paginate(f"repos/{repo}/issues/{number}/comments")


def request_copilot_review(number: int) -> None:
    gh.run("pr", "edit", str(number), "--add-reviewer", "@copilot")


def review_threads(repo: str, number: int) -> list[dict]:
    threads, cursor = [], None
    while True:
        page = gh.graphql(_THREADS_QUERY, owner=repo.split("/")[0], name=repo.split("/")[1],
                       number=number, after=cursor)["repository"]["pullRequest"]["reviewThreads"]
        threads.extend(page["nodes"])
        if not page["pageInfo"]["hasNextPage"]:
            return [_with_all_comments(thread) for thread in threads]
        cursor = page["pageInfo"]["endCursor"]


def _with_all_comments(thread: dict) -> dict:
    comments = thread["comments"]
    while comments["pageInfo"]["hasNextPage"]:
        page = gh.graphql(_THREAD_COMMENTS_QUERY, thread=thread["id"],
                       after=comments["pageInfo"]["endCursor"])["node"]["comments"]
        comments = {"pageInfo": page["pageInfo"], "nodes": comments["nodes"] + page["nodes"]}
    return {**thread, "comments": comments}


class DraftReviewPending(Exception):
    pass


def reply(thread_id: str, body: str) -> str:
    reply_endpoint, repo, number = _reply_endpoint(thread_id)
    try:
        return gh.read_json("api", reply_endpoint, "-f", f"body={body}")["html_url"]
    except CommandFailed as failure:
        if has_pending_review(repo, number):
            raise DraftReviewPending("The signed-in user has a pending review on this pull request, and GitHub refuses "
                                     "a direct reply while it exists. Nothing was posted: leave the thread unanswered "
                                     "and unresolved, and tell the user.") from failure
        raise


def _reply_endpoint(thread_id: str) -> tuple[str, str, int]:
    root = gh.graphql(_THREAD_ROOT_QUERY, thread=thread_id)["node"]
    repo = root["pullRequest"]["repository"]["nameWithOwner"]
    number = root["pullRequest"]["number"]
    first_comment = root["comments"]["nodes"][0]["databaseId"]
    return f"repos/{repo}/pulls/{number}/comments/{first_comment}/replies", repo, number


def resolve(thread_id: str) -> bool:
    return gh.graphql(_RESOLVE_MUTATION, thread=thread_id)["resolveReviewThread"]["thread"]["isResolved"]
