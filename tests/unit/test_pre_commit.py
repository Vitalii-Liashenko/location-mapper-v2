import subprocess

import pre_commit
import pytest


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        (".env", True),
        ("config/.env.local", True),
        ("prod.env", True),
        (".ENV", True),
        (".env.example", False),
        ("environment.py", False),
    ],
)
def test_recognises_env_files(path: str, expected: bool) -> None:
    assert pre_commit.is_env_file(path) is expected


def fake_git(
    monkeypatch: pytest.MonkeyPatch,
    tracked: list[str] | None = None,
    unstaged: list[str] | None = None,
    staged: list[str] | None = None,
) -> list[list[str]]:
    """Replace git and the checks; return the commands that would have run."""
    calls: list[list[str]] = []

    def git_files(command: str, *args: str) -> list[str]:
        if command == "ls-files":
            return [] if "--others" in args else tracked or []
        return (staged if "--cached" in args else unstaged) or []

    def fake_run(args: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        calls.append(args)
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(pre_commit, "git_files", git_files)
    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr("sys.argv", ["pre_commit.py"])
    return calls


def test_runs_all_checks_and_restages_formatted_files(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = fake_git(monkeypatch, staged=["a.py"])

    pre_commit.main()

    assert calls == [
        ["uv", "run", "--locked", "ruff", "format", "--", "a.py"],
        ["git", "add", "--", "a.py"],
        ["uv", "run", "--locked", "ruff", "check", "."],
        ["uv", "run", "--locked", "ruff", "format", "--check", "."],
        ["uv", "run", "--locked", "mypy"],
        ["uv", "run", "--locked", "pytest", "-q", "tests/unit"],
    ]


@pytest.mark.parametrize(
    ("tracked", "unstaged"), [([".env"], []), ([], ["a.py"])], ids=["env file", "unstaged"]
)
def test_refuses_to_run_checks(
    monkeypatch: pytest.MonkeyPatch, tracked: list[str], unstaged: list[str]
) -> None:
    calls = fake_git(monkeypatch, tracked=tracked, unstaged=unstaged)

    with pytest.raises(SystemExit):
        pre_commit.main()

    assert calls == []


def test_env_only_skips_the_checks(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = fake_git(monkeypatch, staged=["a.py"])
    monkeypatch.setattr("sys.argv", ["pre_commit.py", "--env-only"])

    pre_commit.main()

    assert calls == []
