"""PostToolUse hook: format the Python file that was just edited."""

import json
import os
import subprocess
import sys
from pathlib import Path


def main() -> None:
    file_path = json.load(sys.stdin).get("tool_input", {}).get("file_path", "")
    path = Path(file_path).resolve()
    project = Path(os.environ.get("CLAUDE_PROJECT_DIR", ".")).resolve()
    if path.suffix != ".py" or not path.is_relative_to(project) or not path.is_file():
        return

    # Only sort imports: a full --fix would delete imports added just before their first use.
    for args in (["check", "--select", "I", "--fix"], ["format"]):
        result = subprocess.run(
            ["uv", "run", "--locked", "ruff", *args, str(path)],
            cwd=project,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            print(result.stdout + result.stderr, file=sys.stderr)
            sys.exit(2)


if __name__ == "__main__":
    main()
