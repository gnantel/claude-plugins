"""Tests for the command-line handling of the Copilot review loop's message file."""

import pytest

import copilot_review
import round_push


@pytest.fixture
def push_round_with(monkeypatch: pytest.MonkeyPatch):
    def run(*options: str) -> str | None:
        messages = []
        monkeypatch.setattr(round_push, "push_round",
                            lambda number, round_number, message: messages.append(message) or {})
        monkeypatch.setattr("sys.argv", ["copilot_review.py", "push-round", "1", *options])
        copilot_review.main()
        return messages[0]
    return run


def test_a_message_file_outside_the_working_tree_is_read(repository, push_round_with) -> None:
    message_file = repository.path.parent / "message.txt"
    message_file.write_text("Add parser\n\nCloses #5\n")
    assert push_round_with("--message-file", str(message_file)) == "Add parser\n\nCloses #5"


def test_a_message_file_inside_the_working_tree_is_refused(repository, push_round_with) -> None:
    repository.write("message.txt", "Add parser")
    with pytest.raises(SystemExit, match="outside the working tree"):
        push_round_with("--message-file", str(repository.path / "message.txt"))


def test_no_message_file_means_no_message(repository, push_round_with) -> None:
    assert push_round_with() is None
