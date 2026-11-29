"""Finds the lines a change adds or rewrites, compared with where it forked from a base ref, including uncommitted and untracked files."""

import re
import subprocess
import sys
from pathlib import Path

ChangedLines = dict[str, list[range]]

_HUNK_HEADER = re.compile(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@")


def repository_root(directory: Path) -> Path:
    return Path(_git(directory, "rev-parse", "--show-toplevel").strip())


def changed_lines_since(repository: Path, base: str) -> ChangedLines:
    fork_point = _git(repository, "merge-base", "HEAD", base).strip()
    return _tracked_changes(repository, fork_point) | _untracked_changes(repository)


def _tracked_changes(repository: Path, fork_point: str) -> ChangedLines:
    diff = _git(repository, "-c", "core.quotePath=false", "diff", "--unified=0", "--inter-hunk-context=0", "--no-color",
                "--no-ext-diff", "--find-renames", "--src-prefix=a/", "--dst-prefix=b/",
                fork_point, "--")
    return _parse_added_ranges(diff)


def _parse_added_ranges(diff: str) -> ChangedLines:
    changes: ChangedLines = {}
    path = None
    in_file_header = False
    for line in diff.split("\n"):
        if line.startswith("diff --git "):
            in_file_header = True
        elif in_file_header and line.startswith("+++ "):
            path = line.removeprefix("+++ ").removeprefix("b/").rstrip("\t")
        elif hunk := _HUNK_HEADER.match(line):
            in_file_header = False
            start, length = int(hunk[1]), int(hunk[2] or 1)
            if length:
                changes.setdefault(path, []).append(range(start, start + length))
    return changes


def _untracked_changes(repository: Path) -> ChangedLines:
    listing = _git(repository, "ls-files", "-z", "--others", "--exclude-standard")
    return {path: [range(1, sys.maxsize)] for path in listing.split("\0") if path}


def _git(directory: Path, *arguments: str) -> str:
    completed = subprocess.run(["git", *arguments], cwd=directory, capture_output=True,
                               encoding="utf-8", errors="replace", check=True)
    return completed.stdout
