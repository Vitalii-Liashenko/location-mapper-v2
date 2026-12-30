# Evaluation

`cases.json` holds 20 requests with the status and the cities a person expects for each.

`uv run python scripts/evaluate.py` sends them to the running app and prints which ones pass.
It needs loaded data and calls OpenAI.

A case passes when the status matches and every expected city is among the matches. A case that
expects no cities passes only when nothing is matched. LLM answers vary between runs, so a
single failure is not necessarily a regression.

## LangSmith experiment

`uv run --env-file .env python scripts/evaluate_langsmith.py`, from the project root.

The cases are copied to the `location-mapper-cases` dataset and run as an experiment with the
`passed` score; the printed link opens it. The app runs inside the script, so only the databases
with loaded data must be up. It calls OpenAI and needs the `LANGSMITH_*` variables.

To compare experiments, change a setting for one run, for example the model
(`CHAT_MODEL=gpt-4o`), and select both experiments on the dataset page.
