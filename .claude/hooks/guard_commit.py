"""PreToolUse hook: stop git commits and pushes that would skip the hooks in .githooks.

This only catches mistakes: a shell command can always be written so that it is not recognised
(aliases, scripts, `sh -c`). The real barrier is CI.
"""

import json
import re
import shlex
import subprocess
import sys

NO_VERIFY = "Do not skip the pre-commit hook (--no-verify / -n). Fix the failing check."
NO_VERIFY_PUSH = "Do not skip the pre-push hook (--no-verify). Fix the failing test."
HOOKS_PATH = "Do not override core.hooksPath. Fix the failing check."
UNPARSABLE = (
    "Cannot parse this git commit or push command. Simplify the quoting "
    "(for a commit message use git commit -F)."
)

# Characters that end a simple command; "<" and ">" are split off too, to drop redirections.
SEPARATORS = ";&|()\n"
PUNCTUATION = SEPARATORS + "<>"

# git options before the subcommand that take the next token as their value.
GLOBAL_VALUE_OPTIONS = {"-c", "-C", "--git-dir", "--work-tree", "--namespace", "--config-env"}
# git commit options whose value may look like a flag.
LONG_VALUE_OPTIONS = {
    "--message",
    "--file",
    "--author",
    "--date",
    "--reuse-message",
    "--reedit-message",
    "--template",
    "--fixup",
    "--squash",
    "--trailer",
}
# Short options that swallow the rest of their cluster; the required ones also the next token.
REQUIRED_VALUE_FLAGS = "mFCct"
OPTIONAL_VALUE_FLAGS = "Su"

# What matters to strip_text outside quotes; any other character is copied.
CODE_TOKEN = re.compile(
    r"""
    (?P<continuation>[\\`]\r?\n)
    |(?P<herestring>@(?P<at>['"])\r?\n.*?\r?\n(?P=at)@)  # PowerShell
    |'[^']*'?
    |\$?\(\([^\n]*?\)\)  # arithmetic, where << is a shift
    |(?P<comment>(?<![^\s;&|()])\#[^\n]*)
    |(?P<heredoc>(?<!<)<<-?[ \t]*
        (?:'(?P<single>[^'\n]+)'|"(?P<double>[^"\n]+)"|\\?(?P<bare>[\w-]+)))
    |(?P<backslash>\\(?=[\w.]))  # a separator in an unquoted Windows path
    |\\.
    |(?P<open>\$?\()
    |(?P<close>\))
    |(?P<quote>")
    |(?P<newline>\n)
    |.
    """,
    flags=re.DOTALL | re.VERBOSE,
)
# The same inside double quotes, where only $( starts code again.
QUOTED_TOKEN = re.compile(
    r"""(?P<continuation>\\\r?\n)|\\.|\$\(\([^\n]*?\)\)|(?P<open>\$\()|(?P<quote>")|.""",
    flags=re.DOTALL,
)
# A shell that may run a here-document, but not a file such as build.sh.
SHELL = re.compile(r"(?<![\w.-])(ba|z|da)?sh(\.exe)?(?![\w.-])")


def skip_bodies(command: str, start: int, delimiters: list[str]) -> int:
    """Return where the here-documents starting at this position end."""
    for delimiter in delimiters:
        end = re.compile(rf"^[ \t]*{re.escape(delimiter)}[ \t]*\r?$", re.MULTILINE)
        if match := end.search(command, start):
            start = match.end() + 1
    return start


def strip_text(command: str) -> str:
    """Remove what the shell does not execute: here-documents, here-strings and comments."""
    result: list[str] = []
    nesting: list[str] = []  # open quotes and parentheses
    delimiters: list[str] = []  # here-documents that start on the next line
    position = 0
    while position < len(command):
        quoted = nesting[-1:] == ['"']
        match = (QUOTED_TOKEN if quoted else CODE_TOKEN).match(command, position)
        assert match
        kind, text = match.lastgroup, match[0]
        position = match.end()

        if kind == "continuation":
            text = " "
        elif kind == "herestring":
            text = "Q"
        elif kind == "comment":
            text = ""
        elif kind == "backslash":
            text = "/"
        elif kind == "open":
            nesting.append("(")
        elif kind == "close" and nesting:
            nesting.pop()
        elif kind == "quote":
            if quoted:
                nesting.pop()
            else:
                nesting.append('"')
        elif kind == "heredoc":
            line_start = command.rfind("\n", 0, match.start()) + 1
            line = command[line_start:].partition("\n")[0]
            # A here-document fed to a shell is executed, so keep it.
            if not SHELL.search(line):
                delimiters.append(match["single"] or match["double"] or match["bare"])
        elif kind == "newline" and delimiters:
            position = skip_bodies(command, position, delimiters)
            delimiters = []
        result.append(text)
    return "".join(result)


def simple_commands(command: str) -> list[list[str]]:
    """Split a shell command into the word lists of its simple commands."""
    lexer = shlex.shlex(strip_text(command), posix=True, punctuation_chars=PUNCTUATION)
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""

    commands: list[list[str]] = [[]]
    redirected = False
    for token in lexer:
        if set(token) <= set(PUNCTUATION):
            if set(token) & set("<>"):
                if commands[-1] and commands[-1][-1].isdigit():
                    commands[-1].pop()  # the 2 of 2>&1
                redirected = True
            else:
                commands.append([])
        elif redirected:
            redirected = False
        else:
            commands[-1].append(token)
    return commands


def git_call(words: list[str]) -> tuple[list[str], str, list[str]] | None:
    """Return the global options, subcommand and arguments of a git call."""
    for start, word in enumerate(words):
        name = word.lstrip("`").replace("\\", "/").rsplit("/", 1)[-1].lower()
        if name.removesuffix(".exe") != "git":
            continue
        index = start + 1
        while index < len(words) and words[index].startswith("-"):
            index += 2 if words[index] in GLOBAL_VALUE_OPTIONS else 1
        if index < len(words):
            return words[start + 1 : index], words[index].rstrip("`"), words[index + 1 :]
    return None


def is_no_verify(word: str) -> bool:
    # git accepts abbreviations of long options.
    return word.startswith("--no-v") and "--no-verify".startswith(word.rstrip("`"))


def push_skips_hook(args: list[str]) -> bool:
    # Unlike in git commit, -n here means --dry-run.
    options = args[: args.index("--")] if "--" in args else args
    return any(map(is_no_verify, options))


def commit_skips_hook(args: list[str]) -> bool:
    words = iter(args)
    for word in words:
        if word == "--":
            break
        if word.startswith("--"):
            if is_no_verify(word):
                return True
            if word in LONG_VALUE_OPTIONS:
                next(words, None)
        elif word.startswith("-"):
            for position, flag in enumerate(word[1:], start=1):
                if flag == "n":
                    return True
                if flag in REQUIRED_VALUE_FLAGS:
                    if position == len(word) - 1:
                        next(words, None)
                    break
                if flag in OPTIONAL_VALUE_FLAGS:
                    break
    return False


def changes_hooks_path(args: list[str]) -> bool:
    lowered = [arg.lower() for arg in args]
    if "core.hookspath" not in lowered:
        return False
    if {"--unset", "--unset-all", "unset"} & set(lowered):
        return True
    values = args[lowered.index("core.hookspath") + 1 :]
    return bool(values) and values[0] != ".githooks"


def hook_problem(command: str) -> tuple[bool, str | None]:
    """Tell whether the command commits or pushes and, if so, why it must not run."""
    try:
        commands = simple_commands(command)
    except ValueError:
        found = re.search(r"\bgit\b.*\b(commit|push)\b", command, flags=re.DOTALL) is not None
        return found, UNPARSABLE if found else None

    calls = [call for call in map(git_call, commands) if call]
    hooked = [call for call in calls if call[1] in ("commit", "push")]
    if not hooked:
        return False, None

    for _, subcommand, args in hooked:
        if subcommand == "commit" and commit_skips_hook(args):
            return True, NO_VERIFY
        if subcommand == "push" and push_skips_hook(args):
            return True, NO_VERIFY_PUSH

    overrides = any(
        "core.hookspath" in option.lower() for options, _, _ in hooked for option in options
    )
    # GIT_CONFIG_PARAMETERS and friends set configuration through the environment.
    overrides |= any(
        "GIT_CONFIG" in word and "core.hookspath" in word.lower()
        for words in commands
        for word in words
    )
    overrides |= any(
        changes_hooks_path(args) for _, subcommand, args in calls if subcommand == "config"
    )
    return True, HOOKS_PATH if overrides else None


def block(reason: str) -> None:
    print(reason, file=sys.stderr)
    sys.exit(2)


def main() -> None:
    command = json.load(sys.stdin).get("tool_input", {}).get("command", "")
    uses_hooks, problem = hook_problem(command)
    if problem:
        block(problem)
    if not uses_hooks:
        return

    hooks_path = subprocess.run(
        ["git", "config", "--get", "core.hooksPath"], capture_output=True, text=True
    ).stdout.strip()
    if hooks_path != ".githooks":
        block("The git hooks are off. Run: git config core.hooksPath .githooks")


if __name__ == "__main__":
    main()
