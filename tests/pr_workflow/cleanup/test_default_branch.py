"""Tests for fast-forwarding the local default branch, and for when it is left alone and why."""

from pathlib import Path

import pytest

from cli_tools import git as git_cli
from conftest import add_worktree, git


def test_a_behind_default_branch_checked_out_in_the_current_worktree_is_fast_forwarded(
        main_checkout: Path, run_cleanup) -> None:
    remote_head = push_main_then_advance_origin(main_checkout)

    outcomes = run_cleanup()

    assert outcomes["main"].action == "fast-forwarded"
    assert git(main_checkout, "rev-parse", "main") == remote_head
    assert (main_checkout / "remote.txt").read_text() == "from origin"
    assert git(main_checkout, "status", "--porcelain") == ""


def test_a_behind_default_branch_in_the_main_checkout_is_fast_forwarded_when_cleanup_runs_from_a_linked_worktree(
        main_checkout: Path, run_cleanup) -> None:
    remote_head = push_main_then_advance_origin(main_checkout)
    linked = add_worktree(main_checkout, "7-work")

    outcomes = run_cleanup(directory=linked)

    assert outcomes["main"].action == "fast-forwarded"
    assert git(main_checkout, "rev-parse", "main") == remote_head
    assert (main_checkout / "remote.txt").read_text() == "from origin"
    assert git(main_checkout, "status", "--porcelain") == ""


def test_a_behind_default_branch_checked_out_in_another_worktree_is_fast_forwarded_with_its_files(
        main_checkout: Path, run_cleanup) -> None:
    remote_head = push_main_then_advance_origin(main_checkout)
    git(main_checkout, "checkout", "-b", "work")
    other = main_checkout.parent / "other"
    git(main_checkout, "worktree", "add", str(other), "main")

    outcomes = run_cleanup()

    assert outcomes["main"].action == "fast-forwarded"
    assert git(main_checkout, "rev-parse", "main") == remote_head
    assert (other / "remote.txt").read_text() == "from origin"
    assert git(other, "status", "--porcelain") == ""


def test_a_behind_default_branch_checked_out_nowhere_is_fast_forwarded(
        main_checkout: Path, run_cleanup) -> None:
    remote_head = push_main_then_advance_origin(main_checkout)
    git(main_checkout, "checkout", "-b", "work")

    outcomes = run_cleanup()

    assert outcomes["main"].action == "fast-forwarded"
    assert git(main_checkout, "rev-parse", "main") == remote_head


def test_a_diverged_default_branch_is_left_untouched(main_checkout: Path, run_cleanup) -> None:
    push_main_then_advance_origin(main_checkout)
    git(main_checkout, "commit", "--allow-empty", "-m", "own")
    own = git(main_checkout, "rev-parse", "main")

    outcomes = run_cleanup()

    assert outcomes["main"].action == "skipped"
    assert "commits that are not on origin/main" in outcomes["main"].detail
    assert git(main_checkout, "rev-parse", "main") == own


def test_a_default_branch_ahead_of_origin_is_left_untouched(main_checkout: Path, run_cleanup) -> None:
    git(main_checkout, "push", "origin", "main")
    git(main_checkout, "commit", "--allow-empty", "-m", "own")
    own = git(main_checkout, "rev-parse", "main")

    outcomes = run_cleanup()

    assert "commits that are not on origin/main" in outcomes["main"].detail
    assert git(main_checkout, "rev-parse", "main") == own


def test_uncommitted_changes_to_tracked_files_block_the_update(main_checkout: Path, run_cleanup) -> None:
    (main_checkout / "notes.txt").write_text("v1")
    git(main_checkout, "add", "notes.txt")
    git(main_checkout, "commit", "-m", "notes")
    push_main_then_advance_origin(main_checkout)
    (main_checkout / "notes.txt").write_text("v2")
    before = git(main_checkout, "rev-parse", "main")

    outcomes = run_cleanup()

    assert outcomes["main"].action == "skipped"
    assert f"checkout {main_checkout.resolve()} has uncommitted changes to tracked files" in outcomes["main"].detail
    assert git(main_checkout, "rev-parse", "main") == before
    assert (main_checkout / "notes.txt").read_text() == "v2"


def test_an_untracked_file_does_not_block_the_update(main_checkout: Path, run_cleanup) -> None:
    push_main_then_advance_origin(main_checkout)
    (main_checkout / "scratch.txt").write_text("mine")

    outcomes = run_cleanup()

    assert outcomes["main"].action == "fast-forwarded"
    assert (main_checkout / "scratch.txt").read_text() == "mine"


def test_an_untracked_file_the_update_would_overwrite_is_kept_and_reported(
        main_checkout: Path, run_cleanup) -> None:
    push_main_then_advance_origin(main_checkout)
    (main_checkout / "remote.txt").write_text("mine")
    before = git(main_checkout, "rev-parse", "main")

    outcomes = run_cleanup()

    assert outcomes["main"].action == "skipped"
    assert "git failed" in outcomes["main"].detail
    assert (main_checkout / "remote.txt").read_text() == "mine"
    assert git(main_checkout, "rev-parse", "main") == before


def test_an_ignored_file_the_update_would_overwrite_is_kept_and_reported(
        main_checkout: Path, run_cleanup) -> None:
    (main_checkout / ".gitignore").write_text("remote.txt\n")
    git(main_checkout, "add", ".gitignore")
    git(main_checkout, "commit", "-m", "ignore")
    push_main_then_advance_origin(main_checkout)
    (main_checkout / "remote.txt").write_text("mine")

    outcomes = run_cleanup()

    assert outcomes["main"].action == "skipped"
    assert (main_checkout / "remote.txt").read_text() == "mine"


def test_a_squash_merge_option_in_the_config_does_not_stop_the_branch_advancing(
        main_checkout: Path, run_cleanup) -> None:
    remote_head = push_main_then_advance_origin(main_checkout)
    git(main_checkout, "config", "branch.main.mergeoptions", "--squash")

    outcomes = run_cleanup()

    assert outcomes["main"].action == "fast-forwarded"
    assert git(main_checkout, "rev-parse", "main") == remote_head


def test_an_up_to_date_default_branch_is_left_as_it_is(main_checkout: Path, run_cleanup) -> None:
    git(main_checkout, "push", "origin", "main")
    before = git(main_checkout, "rev-parse", "main")

    outcomes = run_cleanup()

    assert outcomes["main"].action == "up to date"
    assert git(main_checkout, "rev-parse", "main") == before


def test_dry_run_reports_the_update_of_a_checked_out_branch_and_changes_nothing(
        main_checkout: Path, run_cleanup) -> None:
    push_main_then_advance_origin(main_checkout)
    before = git(main_checkout, "rev-parse", "main")

    outcomes = run_cleanup(dry_run=True)

    assert outcomes["main"].action == "would fast-forward"
    assert git(main_checkout, "rev-parse", "main") == before
    assert git(main_checkout, "status", "--porcelain") == ""


def test_dry_run_reports_the_update_of_a_branch_checked_out_nowhere_and_changes_nothing(
        main_checkout: Path, run_cleanup) -> None:
    push_main_then_advance_origin(main_checkout)
    git(main_checkout, "checkout", "-b", "work")
    before = git(main_checkout, "rev-parse", "main")

    outcomes = run_cleanup(dry_run=True)

    assert outcomes["main"].action == "would fast-forward"
    assert git(main_checkout, "rev-parse", "main") == before


def test_a_missing_local_default_branch_is_reported_and_cleanup_goes_on(
        main_checkout: Path, run_cleanup) -> None:
    git(main_checkout, "push", "origin", "main")
    git(main_checkout, "checkout", "-b", "work")
    git(main_checkout, "branch", "-D", "main")

    outcomes = run_cleanup()

    assert outcomes["main"].action == "skipped"
    assert "no local branch" in outcomes["main"].detail
    assert "work" in outcomes


def test_a_missing_origin_default_branch_is_reported_and_cleanup_goes_on(
        main_checkout: Path, run_cleanup) -> None:
    git(main_checkout, "branch", "7-spare")

    outcomes = run_cleanup()

    assert "origin/main not found" in outcomes["main"].detail
    assert "7-spare" in outcomes


def test_a_default_branch_that_moved_since_it_was_checked_is_not_overwritten(
        main_checkout: Path, run_cleanup, monkeypatch: pytest.MonkeyPatch) -> None:
    remote_head = push_main_then_advance_origin(main_checkout)
    git(main_checkout, "checkout", "-b", "work")
    run_git = git_cli.run

    def run_after_new_commit(*arguments: str, **options) -> str:
        if arguments[0] == "update-ref":
            git(main_checkout, "commit", "--allow-empty", "-m", "late")
            git(main_checkout, "branch", "-f", "main", "work")
        return run_git(*arguments, **options)

    monkeypatch.setattr(git_cli, "run", run_after_new_commit)

    outcomes = run_cleanup()

    assert outcomes["main"].action == "skipped"
    assert git(main_checkout, "rev-parse", "main") == git(main_checkout, "rev-parse", "work")
    assert git(main_checkout, "rev-parse", "main") != remote_head


def push_main_then_advance_origin(main_checkout: Path) -> str:
    git(main_checkout, "push", "origin", "main")
    clone = main_checkout.parent / "advancer"
    git(main_checkout.parent, "clone", "--branch", "main", str(main_checkout.parent / "origin.git"), str(clone))
    (clone / "remote.txt").write_text("from origin")
    git(clone, "add", "--force", "remote.txt")
    git(clone, "commit", "-m", "remote")
    git(clone, "push", "origin", "main")
    return git(clone, "rev-parse", "HEAD")
