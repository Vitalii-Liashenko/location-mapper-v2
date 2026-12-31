import io
import json
import subprocess

import guard_commit
import pytest


@pytest.mark.parametrize(
    "command",
    [
        # The four bypasses of the previous version.
        'git commit "--no-verify" -m x',
        "git commit --no-verif -m x",
        'git -c "core.hooksPath=/dev/null" commit -m x',
        "git config core.hooksPath /dev/null && git commit -m x",
        # Other forms.
        "git commit --no-verify",
        "git commit '-n' -m x",
        "git commit -anm x",
        "git commit -m x -n",
        "git commit -m fix#12 -n",
        "git commit -m '#12' --no-verify",
        "git commit 2>&1 --no-verify",
        "git commit -m x \\\n  --no-verify",
        "git commit -m x `\n  --no-verify",
        "git -C repo commit -n",
        "git.exe commit -n",
        "/usr/bin/git commit -n",
        "cd repo\ngit commit -n",
        "true;git commit -n",
        "echo $(git commit -n)",
        "git commit -m x && git config --unset core.hooksPath",
        "git config --local core.hooksPath other; git commit -m x",
        "GIT_CONFIG_PARAMETERS=\"'core.hooksPath=x'\" git commit -m x",
        "bash <<'EOF'\ngit commit -n\nEOF",
        "git commit -F - <<'EOF'\nfix: x\nEOF\ngit commit --amend -n",
        # Text that only looks like a here-document must not hide the next command.
        'echo "a <<x"\ngit commit -n\nx',
        "# <<x\ngit commit -n\nx",
        "echo $((1<<n))\ngit commit -n\nn",
        "cat <<'EOF' | bash\ngit commit -n\nEOF",
        "/bin/sh <<EOF\ngit commit -n\nEOF",
        # Unquoted Windows paths.
        "C:\\Git\\git.exe commit -n",
        ".\\git.exe commit -n",
        'git commit -m "unterminated',
    ],
)
def test_blocks_commands_that_skip_the_hook(command: str) -> None:
    commits, problem = guard_commit.commit_problem(command)

    assert commits
    assert problem


@pytest.mark.parametrize(
    "command",
    [
        "git commit --amend --no-edit",
        "git commit -m 'docs: explain --no-verify'",
        'git commit -m "--no-verify"',
        'git commit --message "-n"',
        "git commit -mn",
        "git commit -am x",
        "git commit --no-verbose -m x",
        "git commit -m x # not --no-verify",
        "git commit -m x && git log -n 5",
        "git commit -m x -- -n",
        "git config core.hooksPath .githooks && git commit -m x",
        "git config --get core.hooksPath 2>/dev/null; git commit -m x",
        "git commit -m \"$(cat <<'EOF'\nfix: don't use --no-verify\n\ngit commit -n\nEOF\n)\"",
        "git commit -F - <<'EOF'\nfix: don't use git commit --no-verify\nEOF",
        "git commit -m @'\nfix: don't use --no-verify\n'@",
        "git commit -F - <<'END-MSG'\nfix: don't use git commit -n\nEND-MSG",
        "git commit -F - <<-EOF\n\tdon't\n\tEOF",
        "git add build.sh && git commit -F - <<'EOF'\ndon't\nEOF",
        "git commit -F - <<\\EOF\ndon't\nEOF",
        'git commit -m "$(cat <<\'EOF\'\nsay "hi" (#1) <<x\nEOF\n)"',
    ],
)
def test_allows_commits_that_run_the_hook(command: str) -> None:
    assert guard_commit.commit_problem(command) == (True, None)


@pytest.mark.parametrize(
    "command",
    [
        "git log --grep commit -n 5",
        "git log -n 5 --grep='git commit --no-verify'",
        "git config core.hooksPath /dev/null",
        "git commit-graph write",
        "echo 'git commit -n'",
        "ls -n",
        "",
    ],
)
def test_ignores_commands_that_do_not_commit(command: str) -> None:
    assert guard_commit.commit_problem(command) == (False, None)


def run_hook(monkeypatch: pytest.MonkeyPatch, command: str, hooks_path: str) -> int:
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps({"tool_input": {"command": command}})))
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda args, **kwargs: subprocess.CompletedProcess(args, 0, stdout=f"{hooks_path}\n"),
    )
    try:
        guard_commit.main()
    except SystemExit as exit_:
        assert isinstance(exit_.code, int)
        return exit_.code
    return 0


@pytest.mark.parametrize(
    ("command", "hooks_path", "code"),
    [
        ("git commit -m x", ".githooks", 0),
        ("git commit -m x", "", 2),
        ("git commit -n", ".githooks", 2),
        ("git status", "", 0),
    ],
)
def test_hook_exit_code(
    monkeypatch: pytest.MonkeyPatch, command: str, hooks_path: str, code: int
) -> None:
    assert run_hook(monkeypatch, command, hooks_path) == code
