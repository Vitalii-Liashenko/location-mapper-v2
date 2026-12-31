import io
import json
import subprocess
from pathlib import Path

import format_python
import pytest


def run_hook(
    monkeypatch: pytest.MonkeyPatch, project: Path, file: Path, returncode: int = 0
) -> list[list[str]]:
    calls: list[list[str]] = []

    def fake_run(args: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        calls.append(args)
        return subprocess.CompletedProcess(args, returncode, stdout="broken", stderr="")

    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(project))
    monkeypatch.setattr(
        "sys.stdin", io.StringIO(json.dumps({"tool_input": {"file_path": str(file)}}))
    )
    monkeypatch.setattr(subprocess, "run", fake_run)
    format_python.main()
    return calls


def test_sorts_imports_and_formats_a_project_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    file = tmp_path / "module.py"
    file.touch()

    calls = run_hook(monkeypatch, tmp_path, file)

    path = str(file.resolve())
    assert calls == [
        ["uv", "run", "--locked", "ruff", "check", "--select", "I", "--fix", path],
        ["uv", "run", "--locked", "ruff", "format", path],
    ]


@pytest.mark.parametrize("name", ["project/notes.md", "project/missing.py", "outside.py"])
def test_ignores_other_files(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, name: str) -> None:
    project = tmp_path / "project"
    project.mkdir()
    (project / "notes.md").touch()
    (tmp_path / "outside.py").touch()

    assert run_hook(monkeypatch, project, tmp_path / name) == []


def test_reports_ruff_failure(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    file = tmp_path / "module.py"
    file.touch()

    with pytest.raises(SystemExit) as exit_:
        run_hook(monkeypatch, tmp_path, file, returncode=1)

    assert exit_.value.code == 2
    assert "broken" in capsys.readouterr().err
