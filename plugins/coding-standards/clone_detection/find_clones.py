"""Lists the copy-pasted code that a change introduces, each clone with both of its locations, as evidence for a duplication review or a CI log."""

import argparse
import subprocess
import sys
from pathlib import Path

from changed_lines import ChangedLines, changed_lines_since, repository_root
from jscpd import Clone, DetectionFailed, Fragment, detect_clones, locate_jscpd

_MAX_LISTED_CLONES = 20
_INSTALL_HINT = ("Clone detection skipped: jscpd isn't installed. Install it with "
                 "`npm install -g jscpd`, or add it to the project with "
                 "`npm install --save-dev jscpd`.")


def main(arguments: list[str] | None = None) -> int:
    base = _parse_arguments(arguments).base
    try:
        print(_clone_report(repository_root(Path.cwd()), base))
    except DetectionFailed as failure:
        print(f"Clone detection skipped: jscpd failed: {failure}")
    except subprocess.CalledProcessError as failure:
        print(f"git failed: {failure.stderr.strip()}", file=sys.stderr)
        return 2
    return 0


def _parse_arguments(arguments: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True,
                        help="ref the change is compared with, from where the branch forked")
    return parser.parse_args(arguments)


def _clone_report(repository: Path, base: str) -> str:
    executable = locate_jscpd(repository)
    if executable is None:
        return _INSTALL_HINT
    changes = changed_lines_since(repository, base)
    return _format_clones(_introduced_clones(detect_clones(executable, repository), changes))


def _introduced_clones(clones: list[Clone], changes: ChangedLines) -> list[Clone]:
    oriented_clones = (_put_changed_side_first(clone, changes) for clone in clones)
    introduced = [clone for clone in oriented_clones if _touches_changed_lines(clone.first, changes)]
    return sorted(introduced, key=lambda clone: (-clone.line_count, clone.first.path, clone.first.start))


def _put_changed_side_first(clone: Clone, changes: ChangedLines) -> Clone:
    if _touches_changed_lines(clone.first, changes):
        return clone
    return Clone(first=clone.second, second=clone.first, line_count=clone.line_count)


def _touches_changed_lines(fragment: Fragment, changes: ChangedLines) -> bool:
    return any(fragment.start < added.stop and added.start <= fragment.end
               for added in changes.get(fragment.path, []))


def _format_clones(clones: list[Clone]) -> str:
    if not clones:
        return "No clones involve the changed lines."
    report_entries = [f"- {_location(clone.first)} matches {_location(clone.second)} "
                      f"({clone.line_count} lines)" for clone in clones[:_MAX_LISTED_CLONES]]
    unlisted_count = len(clones) - len(report_entries)
    if unlisted_count:
        report_entries.append(f"- and {unlisted_count} smaller ones")
    return "\n".join(["Clones involving changed lines (a changed side comes first):", *report_entries])


def _location(fragment: Fragment) -> str:
    return f"{fragment.path}:{fragment.start}-{fragment.end}"


if __name__ == "__main__":
    sys.exit(main())
