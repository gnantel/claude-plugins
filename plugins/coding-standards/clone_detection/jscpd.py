"""Runs the jscpd clone detector over a whole repository, with the project's own configuration or the default one, and reads the clones from its JSON report."""

import json
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

_DEFAULT_CONFIG = Path(__file__).with_name("default.jscpd.json")
_OWN_CONFIG_FILES = (".jscpd.json", ".config/jscpd.json", ".config/.jscpd.json")


@dataclass(frozen=True)
class Fragment:
    path: str
    start: int
    end: int


@dataclass(frozen=True)
class Clone:
    first: Fragment
    second: Fragment
    line_count: int


class DetectionFailed(Exception):
    pass


def locate_jscpd(repository: Path) -> str | None:
    project_bin_directory = repository / "node_modules" / ".bin"
    return shutil.which("jscpd", path=str(project_bin_directory)) or shutil.which("jscpd")


def detect_clones(executable: str, repository: Path) -> list[Clone]:
    with tempfile.TemporaryDirectory() as report_directory:
        console_output = _run_jscpd(executable, repository, report_directory)
        # Looked up by extension because a project's config can rename it.
        report = next(Path(report_directory).glob("*.json"), None)
        # A project's threshold makes jscpd exit non-zero after a complete scan,
        # so the report, not the exit status, tells whether it worked.
        if report is None:
            raise DetectionFailed(console_output)
        return _read_clones(report, repository)


def _run_jscpd(executable: str, repository: Path, report_directory: str) -> str:
    # The explicit "." keeps ignore globs relative to the repository: without
    # it they also match the directories the repository sits in.
    command = [executable, ".", *_config_arguments(repository),
               "--reporters", "json", "--output", report_directory, "--silent"]
    try:
        completed = subprocess.run(command, cwd=repository, capture_output=True,
                                   encoding="utf-8", errors="replace")
    except OSError as failure:
        raise DetectionFailed(str(failure)) from failure
    return completed.stderr.strip() or completed.stdout.strip()


def _config_arguments(repository: Path) -> list[str]:
    if _has_own_config(repository):
        return []
    return ["--config", str(_DEFAULT_CONFIG)]


def _has_own_config(repository: Path) -> bool:
    has_config_file = any((repository / name).is_file() for name in _OWN_CONFIG_FILES)
    return has_config_file or _has_package_json_config(repository)


def _has_package_json_config(repository: Path) -> bool:
    try:
        manifest = json.loads((repository / "package.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(manifest, dict) and "jscpd" in manifest


def _read_clones(report: Path, repository: Path) -> list[Clone]:
    try:
        duplicates = json.loads(report.read_text(encoding="utf-8"))["duplicates"]
        return [_parse_clone(duplicate, repository) for duplicate in duplicates]
    except (ValueError, KeyError, TypeError) as failure:
        raise DetectionFailed(f"unreadable report: {failure!r}") from failure


def _parse_clone(duplicate: dict, repository: Path) -> Clone:
    return Clone(first=_parse_fragment(duplicate["firstFile"], repository),
                 second=_parse_fragment(duplicate["secondFile"], repository),
                 line_count=duplicate["lines"])


def _parse_fragment(location: dict, repository: Path) -> Fragment:
    path = (repository / location["name"]).relative_to(repository)
    return Fragment(path=path.as_posix(), start=location["start"], end=location["end"])
