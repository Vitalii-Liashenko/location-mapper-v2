---
name: next-task
description: Accept the reviewed task from docs/improvement-plan.md and carry out the next one
disable-model-invocation: true
---

Work through `docs/improvement-plan.md`, one task per session. Report to the user in Ukrainian.

By running this command the user accepts the task marked `[~]`, if there is one, and asks you to
commit it. Never push, merge, or commit anything else.

## 1. Accept the previous task

1. Read the plan, `git status` and the current branch.
2. Work on the branch `improvements`: switch to it, or create it from the current branch if it does
   not exist. If switching would conflict with uncommitted changes, stop and ask.
3. Then, depending on the state:
   - **A task is `[~]`:** look through the diff. If it has changes clearly unrelated to the task,
     stop and ask. Otherwise mark the task `[x]`, stage its files by name and commit everything
     together with a conventional message (`fix:`, `feat:`, ...). If the pre-commit hook fails,
     fix the cause; if the fix is more than trivial, set the task back to `[~]`, report and stop.
   - **No task is `[~]`, and the only changes are the plan and `.claude/skills/{next,review}-task`:**
     commit them as `docs: add improvement plan`.
   - **No task is `[~]`, and there are other changes:** stop and ask what to do with them.
   - **The tree is clean:** continue.

## 2. Carry out the next task

1. Take the first `[ ]` task. If none is left, say that the plan is complete and stop.
2. Read the files it names and the plan's log. Earlier tasks may have changed the code: if the
   task no longer fits, explain why and ask before going on.
3. Do only this task. New behaviour comes with a test. Never read `.env`.
4. Before any paid OpenAI call (marked 💰), say what will run and ask for permission. If it is
   refused, do the rest and report the check as not done.

## 3. Check and hand over for review

1. Run every check listed in the task, plus `ruff check`, `ruff format --check`, `mypy`, `pytest`.
2. If they pass, mark the task `[~]` and add a line to the plan's log. If something fails and you
   cannot fix it, leave the task `[ ]` and say so.
3. Do not commit. Report briefly:
   - what changed, with `file:line` references;
   - each check from the task and its actual result, including those not done;
   - decisions and deviations from the plan that the user should look at;
   - the next step: remarks in this session, or `/clear` and `/next-task` to accept and continue.

If the user gives remarks, fix them, repeat the checks and keep the task `[~]`.
