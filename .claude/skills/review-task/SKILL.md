---
name: review-task
description: Independently review the task awaiting review in docs/improvement-plan.md
disable-model-invocation: true
---

Review the task marked `[~]` in `docs/improvement-plan.md`. If there is none, say so and stop.
Report in Ukrainian. Do not change files, commit, or make paid OpenAI calls.

1. Read the task, then all uncommitted changes: `git status`, `git diff HEAD` and the new
   untracked files. Read the surrounding code where the diff is not enough.
2. Compare the changes with every point of "Що зробити": done, partly done or missing.
3. Run the free checks from "Перевірка", plus `ruff check`, `ruff format --check`, `mypy` and
   `pytest`. Do not rely on the results in the log.
4. Look for bugs, for tests that would pass without the change, for weakened existing tests, and
   for changes outside the task.

Report:

- **Verdict:** accept, or needs changes.
- **Points of the task:** a short table with the status of each.
- **Findings:** most severe first, with `file:line`, what goes wrong and how to fix it. Separate
  what must be fixed from what is optional. If there are none, say so.
- **Checks:** what was run and the result, and what was not run.
- **Next step:** to accept, `/clear` and `/next-task`. To fix, the user can write
  "виправ зауваження" here; that lifts the ban on changing files, and the task stays `[~]`.
