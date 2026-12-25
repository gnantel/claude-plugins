"""Tests for the GitHub access behind the Copilot review loop: paging through review threads and their comments, with the gh CLI replaced by stand-ins."""

import pytest

import github
from cli_tools import gh
from cli_tools.command import CommandFailed


def comment_page(bodies: list[str], next_cursor: str | None = None) -> dict:
    return {"pageInfo": {"hasNextPage": next_cursor is not None, "endCursor": next_cursor},
            "nodes": [{"author": {"login": "copilot-pull-request-reviewer"}, "body": body, "url": "u"} for body in bodies]}


def thread_page(threads: list[dict], next_cursor: str | None = None) -> dict:
    return {"repository": {"pullRequest": {"reviewThreads": {
        "pageInfo": {"hasNextPage": next_cursor is not None, "endCursor": next_cursor}, "nodes": threads}}}}


def test_review_threads_follow_every_page(monkeypatch: pytest.MonkeyPatch) -> None:
    pages = {None: thread_page([{"id": "A", "comments": comment_page(["a"])}], next_cursor="page-2"),
             "page-2": thread_page([{"id": "B", "comments": comment_page(["b"])}])}
    monkeypatch.setattr(gh, "graphql", lambda query, **variables: pages[variables.get("after")])
    assert [thread["id"] for thread in github.review_threads("owner/repo", 1)] == ["A", "B"]


def test_a_long_thread_has_all_its_comments(monkeypatch: pytest.MonkeyPatch) -> None:
    later_pages = {"c1": comment_page(["second"], next_cursor="c2"), "c2": comment_page(["third"])}
    first_page = thread_page([{"id": "T", "comments": comment_page(["first"], next_cursor="c1")}])
    monkeypatch.setattr(gh, "graphql", lambda query, **variables: (
        {"node": {"comments": later_pages[variables["after"]]}} if "thread" in variables else first_page))
    [thread] = github.review_threads("owner/repo", 1)
    assert [comment["body"] for comment in thread["comments"]["nodes"]] == [
        "first", "second", "third"]


def test_paginated_rest_results_are_flattened(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gh, "read_json", lambda *arguments: [[{"id": 1}, {"id": 2}], [{"id": 3}]])
    assert [item["id"] for item in gh.paginate("repos/owner/repo/pulls/1/reviews")] == [1, 2, 3]


def test_review_comments_are_counted_across_pages(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gh, "read_json", lambda *arguments: [[{"id": n} for n in range(30)], [{"id": 30}]])
    assert github.review_comment_count("owner/repo", 1, 99) == 31


def reply_stand_in(monkeypatch: pytest.MonkeyPatch, refused: bool, pending_reviews: int = 0) -> list[list[str]]:
    posted = []

    def read_json(*arguments: str) -> dict:
        posted.append(list(arguments))
        if refused:
            raise CommandFailed("gh api", "gh: Validation Failed (HTTP 422)")
        return {"html_url": "reply-url"}

    def graphql(query: str, **variables) -> dict:
        return {"node": {"pullRequest": {"number": 7, "repository": {"nameWithOwner": "owner/repo"}},
                         "comments": {"nodes": [{"databaseId": 99}]}}}

    monkeypatch.setattr(gh, "graphql", graphql)
    monkeypatch.setattr(gh, "read_json", read_json)
    monkeypatch.setattr(github, "reviews", lambda repo, number: [{"state": "PENDING"}] * pending_reviews)
    return posted


def test_a_reply_goes_to_the_rest_reply_endpoint_of_the_threads_first_comment(monkeypatch: pytest.MonkeyPatch) -> None:
    posted = reply_stand_in(monkeypatch, refused=False)
    assert github.reply("T", "Done") == "reply-url"
    assert posted == [["api", "repos/owner/repo/pulls/7/comments/99/replies", "-f", "body=Done"]]


def test_a_refused_reply_with_a_pending_review_is_reported_as_a_draft(monkeypatch: pytest.MonkeyPatch) -> None:
    reply_stand_in(monkeypatch, refused=True, pending_reviews=1)
    with pytest.raises(github.DraftReviewPending):
        github.reply("T", "Done")


def test_a_refused_reply_without_a_pending_review_is_passed_on(monkeypatch: pytest.MonkeyPatch) -> None:
    reply_stand_in(monkeypatch, refused=True)
    with pytest.raises(CommandFailed):
        github.reply("T", "Done")
