"""Works out where a pull request stands in the Copilot review loop: reports whether its head is reviewed with no open threads, waits for Copilot's review of the current head, then reports whether the loop is done, blocked, or has threads to address, the issue that bounds their scope, and how to commit the fixes. Comments in an unsubmitted review are the signed-in user's draft and are left out everywhere."""

import time

import github
import local_git
import pr_issue

_POLL_SECONDS = 30
_DECISIVE_REVIEW_STATES = {"APPROVED", "CHANGES_REQUESTED", "DISMISSED"}


def next_round(number: int | None, timeout: int) -> dict:
    pull = github.pull_request(number)
    review, head = _wait_for_review_of_current_head(pull, timeout)
    if review is None:
        return {"state": "timed_out", "head": head}
    if local_git.head() != head:
        return {"state": "sync_needed", "head": head, "local_head": local_git.head()}
    if local_git.is_dirty():
        return {"state": "dirty_worktree", "head": head}
    return _review_outcome(pull, review, head)


def _wait_for_review_of_current_head(pull: dict, timeout: int) -> tuple[dict | None, str]:
    head = github.current_head(pull["repo"], pull["number"])
    if _copilot_review_of(pull, head) is None:
        github.request_copilot_review(pull["number"])
    return _poll_for_review(pull, timeout)


def _poll_for_review(pull: dict, timeout: int) -> tuple[dict | None, str]:
    deadline = time.monotonic() + timeout
    while True:
        head = github.current_head(pull["repo"], pull["number"])
        review = _copilot_review_of(pull, head)
        if review is not None or time.monotonic() >= deadline:
            return review, head
        time.sleep(_POLL_SECONDS)


def _copilot_review_of(pull: dict, head: str) -> dict | None:
    matching = [review for review in github.reviews(pull["repo"], pull["number"])
                if review["user"]["login"] == github.COPILOT_REST_LOGIN and review["commit_id"] == head]
    return matching[-1] if matching else None


def _review_outcome(pull: dict, review: dict, head: str) -> dict:
    fetched_threads = github.review_threads(pull["repo"], pull["number"])
    open_threads = _open_threads_with_submitted_comments(fetched_threads)
    user_login = github.viewer_login()
    copilot_threads = [_describe(thread) for thread in open_threads if _is_started_by_copilot(thread)]
    user_threads = [_describe(thread) for thread in open_threads if _is_started_by(thread, user_login)]
    new_comments = github.review_comment_count(pull["repo"], pull["number"], review["id"])
    outcome = _outcome_details(pull, review, head, fetched_threads, open_threads, user_login)
    if _has_nothing_to_address(new_comments, copilot_threads, user_threads):
        return {"state": "clean", **outcome}
    return {"state": "address", "commit_mode": commit_mode(pull), "issue": pr_issue.pr_issue(pull),
            "copilot_threads": copilot_threads, "user_threads": user_threads, **outcome}


def _outcome_details(pull: dict, review: dict, head: str, fetched_threads: list[dict],
                     open_threads: list[dict], user_login: str) -> dict:
    return {
        "head": head,
        "review_url": review["html_url"],
        "draft_pending": _has_pending_comment(fetched_threads) or github.has_pending_review(pull["repo"], pull["number"]),
        "other_people_threads": _other_people_thread_urls(open_threads, user_login),
    }


def _open_threads_with_submitted_comments(threads: list[dict]) -> list[dict]:
    return [thread for thread in _threads_with_submitted_comments(threads) if _is_unresolved(thread)]


def _is_unresolved(thread: dict) -> bool:
    return not thread["isResolved"]


def _threads_with_submitted_comments(threads: list[dict]) -> list[dict]:
    submitted = [_without_pending_comments(thread) for thread in threads]
    return [thread for thread in submitted if thread["comments"]["nodes"]]


def _without_pending_comments(thread: dict) -> dict:
    comments = [comment for comment in thread["comments"]["nodes"] if comment.get("state") != "PENDING"]
    return {**thread, "comments": {**thread["comments"], "nodes": comments}}


def _describe(thread: dict) -> dict:
    return {
        "id": thread["id"],
        "path": thread["path"],
        "line": thread["line"],
        "outdated": thread["isOutdated"],
        "url": _thread_url(thread),
        "comments": [{"author": (comment.get("author") or {}).get("login"), "body": comment["body"]}
                     for comment in thread["comments"]["nodes"]],
    }


def _thread_url(thread: dict) -> str | None:
    comments = thread["comments"]["nodes"]
    return comments[0]["url"] if comments else None


def _is_started_by_copilot(thread: dict) -> bool:
    return _is_started_by(thread, github.COPILOT_GRAPHQL_LOGIN)


def _is_started_by(thread: dict, login: str) -> bool:
    return _first_author(thread).get("login") == login


def _has_pending_comment(threads: list[dict]) -> bool:
    return any(comment.get("state") == "PENDING" for thread in threads for comment in thread["comments"]["nodes"])


def _other_people_thread_urls(threads: list[dict], user_login: str) -> list[str | None]:
    return [_thread_url(thread) for thread in threads if _is_started_by_another_person(thread, user_login)]


def _is_started_by_another_person(thread: dict, user_login: str) -> bool:
    author = _first_author(thread)
    return author.get("__typename") == "User" and author.get("login") != user_login


def _has_nothing_to_address(new_comments: int, copilot_threads: list[dict], user_threads: list[dict]) -> bool:
    return new_comments == 0 and not copilot_threads and not user_threads


def commit_mode(pull: dict) -> str:
    if local_git.has_merge_commits(local_git.branch_base(pull["base"])):
        return "new-commit"
    return "new-commit" if _human_reviewed(pull["repo"], pull["number"]) else "rewrite"


def _human_reviewed(repo: str, number: int) -> bool:
    return (
        any(_is_decisive_or_written_by_person(review) for review in github.reviews(repo, number))
        or any(_is_started_by_person(thread) for thread in _threads_with_submitted_comments(github.review_threads(repo, number)))
        or any(comment["user"]["type"] == "User" for comment in github.conversation_comments(repo, number))
    )


def _is_decisive_or_written_by_person(review: dict) -> bool:
    by_person = review["user"]["type"] == "User" and review["state"] != "PENDING"
    return by_person and (review["state"] in _DECISIVE_REVIEW_STATES or bool(review["body"].strip()))


def _is_started_by_person(thread: dict) -> bool:
    return _first_author(thread).get("__typename") == "User"


def _first_author(thread: dict) -> dict:
    comments = thread["comments"]["nodes"]
    return (comments[0].get("author") or {}) if comments else {}


def head_status(number: int | None) -> dict:
    pull = github.pull_request(number)
    head = github.current_head(pull["repo"], pull["number"])
    head_reviewed = _copilot_review_of(pull, head) is not None
    open_threads = len(_open_threads_with_submitted_comments(github.review_threads(pull["repo"], pull["number"])))
    return {"head": head, "head_reviewed": head_reviewed, "open_threads": open_threads,
            "ready": head_reviewed and open_threads == 0}
