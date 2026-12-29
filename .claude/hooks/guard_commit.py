"""PreToolUse hook: stop git commits that would skip .githooks/pre-commit."""

import json
import re
import subprocess
import sys


def block(reason: str) -> None:
    print(reason, file=sys.stderr)
    sys.exit(2)


def main() -> None:
    command = json.load(sys.stdin).get("tool_input", {}).get("command", "")
    # Drop quoted text so that commit messages are not mistaken for flags.
    bare = re.sub(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", "Q", command)
    commits = re.findall(r"\bgit\b[^\n;&|]*?\scommit\b[^\n;&|]*", bare)
    if not commits:
        return

    for commit in commits:
        if re.search(r"\s(--no-verify|-[a-zA-Z]*n[a-zA-Z]*)(?=\s|$)", commit):
            block("Do not skip the pre-commit hook (--no-verify / -n). Fix the failing check.")
        if "core.hookspath" in commit.lower():
            block("Do not override core.hooksPath. Fix the failing check.")

    hooks_path = subprocess.run(
        ["git", "config", "--get", "core.hooksPath"], capture_output=True, text=True
    ).stdout.strip()
    if hooks_path != ".githooks":
        block("The pre-commit hook is off. Run: git config core.hooksPath .githooks")


if __name__ == "__main__":
    main()
