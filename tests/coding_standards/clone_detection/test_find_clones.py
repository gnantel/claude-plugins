"""Tests the clone report: parsing jscpd's output, keeping only the clones a change introduces, and carrying on when jscpd is missing or fails."""

import json

import pytest

from find_clones import main


def duplicate(first: tuple[str, int, int], second: tuple[str, int, int]) -> dict:
    def location(path: str, start: int, end: int) -> dict:
        return {"name": path, "start": start, "end": end}

    return {"firstFile": location(*first), "secondFile": location(*second),
            "lines": first[2] - first[1] + 1}


def report_lines(capsys: pytest.CaptureFixture, base: str = "main") -> list[str]:
    assert main(["--base", base]) == 0
    return capsys.readouterr().out.splitlines()


def listed_clones(capsys: pytest.CaptureFixture) -> list[str]:
    return report_lines(capsys)[1:]


def test_lists_a_pasted_file_with_both_locations(repository, capsys):
    repository.write("shop/pasted.py", ["pasted"] * 10)
    repository.commit("Paste")
    repository.install_jscpd_reporting(
        duplicate(("shop/pasted.py", 1, 10), ("shop/existing.py", 3, 12)))

    assert listed_clones(capsys) == [
        "- shop/pasted.py:1-10 matches shop/existing.py:3-12 (10 lines)"]


def test_puts_the_changed_side_first(repository, capsys):
    repository.write("shop/pasted.py", ["pasted"] * 10)
    repository.commit("Paste")
    repository.install_jscpd_reporting(
        duplicate(("shop/existing.py", 3, 12), ("shop/pasted.py", 1, 10)))

    assert listed_clones(capsys) == [
        "- shop/pasted.py:1-10 matches shop/existing.py:3-12 (10 lines)"]


@pytest.mark.parametrize(("start", "end", "is_listed"), [
    (1, 14, False), (1, 15, True), (16, 18, True), (17, 25, True), (18, 25, False)])
def test_lists_only_clones_that_touch_changed_lines(repository, capsys, start, end, is_listed):
    lines = [f"existing_{number}" for number in range(1, 31)]
    lines[14:17] = ["rewritten"] * 3
    repository.write("shop/existing.py", lines)
    repository.commit("Rewrite lines 15 to 17")
    repository.write("shop/other.py", ["other"])
    repository.commit("Another file")
    repository.install_jscpd_reporting(
        duplicate(("shop/existing.py", start, end), ("shop/elsewhere.py", 1, 5)))

    assert ("shop/elsewhere.py" in "\n".join(report_lines(capsys))) is is_listed


def test_ignores_a_pure_deletion(repository, capsys):
    repository.write("shop/existing.py", [f"existing_{number}" for number in range(1, 21)])
    repository.commit("Delete the end")
    repository.install_jscpd_reporting(
        duplicate(("shop/existing.py", 1, 20), ("shop/elsewhere.py", 1, 20)))

    assert report_lines(capsys) == ["No clones involve the changed lines."]


def test_keeps_unchanged_lines_apart_whatever_git_is_configured_to_merge(repository, capsys):
    lines = [f"existing_{number}" for number in range(1, 31)]
    lines[4] = lines[24] = "rewritten"
    repository.write("shop/existing.py", lines)
    repository.git("config", "diff.interHunkContext", "30")
    repository.install_jscpd_reporting(
        duplicate(("shop/existing.py", 10, 20), ("shop/elsewhere.py", 1, 11)))

    assert report_lines(capsys) == ["No clones involve the changed lines."]


def test_counts_uncommitted_and_untracked_changes(repository, capsys):
    repository.write("shop/existing.py", ["uncommitted"])
    repository.write("shop/new file.py", ["untracked"] * 5)
    repository.install_jscpd_reporting(
        duplicate(("shop/existing.py", 1, 1), ("shop/a.py", 1, 1)),
        duplicate(("shop/new file.py", 1, 5), ("shop/b.py", 1, 5)))

    assert listed_clones(capsys) == [
        "- shop/new file.py:1-5 matches shop/b.py:1-5 (5 lines)",
        "- shop/existing.py:1-1 matches shop/a.py:1-1 (1 lines)"]


def test_leaves_out_what_the_base_added_after_the_fork(repository, capsys):
    repository.git("checkout", "-q", "main")
    repository.write("shop/from_main.py", ["main"] * 5)
    repository.commit("Main moves on")
    repository.git("checkout", "-q", "feature")
    repository.write("shop/existing.py", ["feature"])
    repository.commit("Feature")
    repository.install_jscpd_reporting(
        duplicate(("shop/from_main.py", 1, 5), ("shop/elsewhere.py", 1, 5)))

    assert report_lines(capsys) == ["No clones involve the changed lines."]


def test_shortens_a_long_list_to_the_biggest_clones(repository, capsys):
    repository.write("shop/pasted.py", ["pasted"] * 100)
    repository.install_jscpd_reporting(
        *(duplicate(("shop/pasted.py", 1, end), ("shop/existing.py", 1, end))
          for end in range(5, 30)))

    clones = listed_clones(capsys)

    assert clones[0].endswith("(29 lines)")
    assert clones[-1] == "- and 5 smaller ones"
    assert len(clones) == 21


def test_accepts_absolute_paths_in_the_report(repository, capsys):
    repository.write("shop/pasted.py", ["pasted"] * 5)
    repository.install_jscpd_reporting(
        duplicate((f"{repository.root}/shop/pasted.py", 1, 5), ("./shop/existing.py", 1, 5)))

    assert listed_clones(capsys) == [
        "- shop/pasted.py:1-5 matches shop/existing.py:1-5 (5 lines)"]


def test_runs_from_a_subdirectory(repository, capsys, monkeypatch):
    repository.write("shop/pasted.py", ["pasted"] * 5)
    repository.install_jscpd_reporting(
        duplicate(("shop/pasted.py", 1, 5), ("shop/existing.py", 1, 5)))
    monkeypatch.chdir(repository.root / "shop")

    assert len(listed_clones(capsys)) == 1


def test_scans_the_repository_with_the_default_config(repository, capsys):
    repository.install_jscpd_reporting()

    report_lines(capsys)

    arguments = repository.jscpd_arguments()
    assert arguments[0] == "."
    default_config = arguments[arguments.index("--config") + 1]
    with open(default_config) as config:
        assert "**/fixtures/**" in json.load(config)["ignore"]


@pytest.mark.parametrize(("config_file", "content"), [
    (".jscpd.json", '{"minTokens": 80}'),
    (".config/jscpd.json", '{"minTokens": 80}'),
    (".config/.jscpd.json", '{"minTokens": 80}'),
    ("package.json", '{"jscpd": {"minTokens": 80}}')])
def test_leaves_a_project_config_to_jscpd(repository, capsys, config_file, content):
    repository.write(config_file, [content])
    repository.install_jscpd_reporting()

    report_lines(capsys)

    assert "--config" not in repository.jscpd_arguments()


@pytest.mark.parametrize("content", ['{"name": "shop"}', "not json", '["jscpd"]'])
def test_keeps_the_default_config_without_a_jscpd_key(repository, capsys, content):
    repository.write("package.json", [content])
    repository.install_jscpd_reporting()

    report_lines(capsys)

    assert "--config" in repository.jscpd_arguments()


def test_reads_the_report_when_a_threshold_fails_jscpd(repository, capsys):
    repository.write("shop/pasted.py", ["pasted"] * 5)
    report = json.dumps({"duplicates": [
        duplicate(("shop/pasted.py", 1, 5), ("shop/existing.py", 1, 5))]})
    repository.install_jscpd_writing(report, exit_status=1)

    assert len(listed_clones(capsys)) == 1


def test_reads_a_report_the_project_config_renamed(repository, capsys):
    repository.write("shop/pasted.py", ["pasted"] * 5)
    report = json.dumps({"duplicates": [
        duplicate(("shop/pasted.py", 1, 5), ("shop/existing.py", 1, 5))]})
    repository.install_jscpd_writing(report, report_name="clones.json")

    assert len(listed_clones(capsys)) == 1


def test_says_how_to_install_a_missing_jscpd(repository, path_without_jscpd, capsys):
    [message] = report_lines(capsys)

    assert message.startswith("Clone detection skipped: jscpd isn't installed.")
    assert "npm install -g jscpd" in message


def test_uses_jscpd_from_the_path(repository, tmp_path, monkeypatch, capsys):
    repository.install_jscpd_reporting()
    global_bin_directory = tmp_path / "global"
    global_bin_directory.mkdir()
    (repository.root / "node_modules" / ".bin" / "jscpd").rename(global_bin_directory / "jscpd")
    monkeypatch.setenv("PATH", str(global_bin_directory), prepend=":")

    assert report_lines(capsys) == ["No clones involve the changed lines."]


def test_carries_on_when_jscpd_writes_no_report(repository, capsys):
    repository.install_jscpd("import sys\nsys.exit('bad config')\n")

    assert report_lines(capsys) == ["Clone detection skipped: jscpd failed: bad config"]


@pytest.mark.parametrize("report", ["not json", "{}", '{"duplicates": [{}]}'])
def test_carries_on_when_the_report_is_unreadable(repository, capsys, report):
    repository.install_jscpd_writing(report)

    [message] = report_lines(capsys)

    assert message.startswith("Clone detection skipped: jscpd failed: unreadable report")


def test_fails_on_an_unknown_base(repository, capsys):
    repository.install_jscpd_reporting()

    assert main(["--base", "no-such-ref"]) == 2
    assert "git failed" in capsys.readouterr().err
