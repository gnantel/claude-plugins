"""Fixtures for clone detection tests: a throwaway repository with a branch, and a stand-in jscpd that writes a canned report."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


class Repository:
    def __init__(self, root: Path) -> None:
        self.root = root

    def git(self, *arguments: str) -> None:
        identity = ["-c", "user.name=Test", "-c", "user.email=test@example.com"]
        subprocess.run(["git", *identity, *arguments], cwd=self.root, capture_output=True, check=True)

    def write(self, path: str, lines: list[str]) -> None:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("".join(f"{line}\n" for line in lines))

    def commit(self, message: str) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def install_jscpd(self, script: str) -> None:
        executable = self.root / "node_modules" / ".bin" / "jscpd"
        executable.parent.mkdir(parents=True, exist_ok=True)
        executable.write_text(f"#!{sys.executable}\n{script}")
        executable.chmod(0o755)

    def install_jscpd_reporting(self, *duplicates: dict) -> None:
        report = json.dumps({"duplicates": list(duplicates)})
        self.install_jscpd_writing(report)

    def install_jscpd_writing(self, report: str, exit_status: int = 0,
                              report_name: str = "jscpd-report.json") -> None:
        self.install_jscpd(
            "import json, pathlib, sys\n"
            "arguments = sys.argv[1:]\n"
            "pathlib.Path('node_modules/arguments.json').write_text(json.dumps(arguments))\n"
            "output = pathlib.Path(arguments[arguments.index('--output') + 1])\n"
            f"(output / {report_name!r}).write_text({report!r})\n"
            f"sys.exit({exit_status})\n")

    def jscpd_arguments(self) -> list[str]:
        return json.loads((self.root / "node_modules" / "arguments.json").read_text())


@pytest.fixture
def repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Repository:
    root = tmp_path / "project"
    root.mkdir()
    project = Repository(root)
    project.git("init", "-q", "-b", "main")
    project.write(".gitignore", ["node_modules/"])
    project.write("shop/existing.py", [f"existing_{number}" for number in range(1, 31)])
    project.commit("Initial")
    project.git("checkout", "-q", "-b", "feature")
    monkeypatch.chdir(root)
    return project


@pytest.fixture
def path_without_jscpd(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    tools = tmp_path / "tools"
    tools.mkdir()
    os.symlink(shutil.which("git"), tools / "git")
    monkeypatch.setenv("PATH", str(tools))
