"""Git pre-commit checks: no .env files, formatted code, passing lint, types and unit tests."""

import subprocess
import sys
from pathlib import PurePosixPath

# Changes in these files affect the checks, so they must not differ from what is committed.
CHECKED = ["*.py", "pyproject.toml", "uv.lock"]


def git_files(command: str, *args: str) -> list[str]:
    # -z must come before any "--", otherwise git reads it as a path.
    output = subprocess.run(
        ["git", command, "-z", *args], check=True, capture_output=True, encoding="utf-8"
    ).stdout
    return [path for path in output.split("\0") if path]


def is_env_file(path: str) -> bool:
    name = PurePosixPath(path).name.lower()
    if name == ".env.example":
        return False
    return name == ".env" or name.startswith(".env.") or name.endswith(".env")


def fail(message: str, paths: list[str] | None = None) -> None:
    print(f"pre-commit: {message}", file=sys.stderr)
    for path in paths or []:
        print(f"  {path}", file=sys.stderr)
    sys.exit(1)


def run(*command: str) -> None:
    print(f"pre-commit: {' '.join(command)}", flush=True)
    if subprocess.run(["uv", "run", "--locked", *command]).returncode != 0:
        fail(f"'{' '.join(command)}' failed, commit aborted")


def check_env_files() -> None:
    # Every file in the index, so an .env added earlier is caught too.
    env_files = [path for path in git_files("ls-files") if is_env_file(path)]
    if env_files:
        fail(".env files must not be committed (git rm --cached <file>):", env_files)


def main() -> None:
    check_env_files()
    if "--env-only" in sys.argv:
        return

    unstaged = git_files("diff", "--name-only", "--", *CHECKED)
    unstaged += git_files("ls-files", "--others", "--exclude-standard", "--", *CHECKED)
    if unstaged:
        fail("stage or stash these first, so the checks see exactly what is committed:", unstaged)

    staged = git_files("diff", "--cached", "--name-only", "--diff-filter=d", "--", "*.py")
    if staged:
        run("ruff", "format", "--", *staged)
        subprocess.run(["git", "add", "--", *staged], check=True)

    run("ruff", "check", ".")
    run("ruff", "format", "--check", ".")
    run("mypy")
    run("pytest", "-q", "tests/unit")


if __name__ == "__main__":
    main()
