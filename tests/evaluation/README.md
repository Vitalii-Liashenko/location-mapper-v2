# Evaluation

`cases.json` holds 20 requests with the status and the cities a person expects for each.

`uv run python scripts/evaluate.py` sends them to the running app and prints which ones pass.
It needs loaded data and calls OpenAI.

A case passes when the status matches and every expected city is among the matches. A case that
expects no cities passes only when nothing is matched. LLM answers vary between runs, so a
single failure is not necessarily a regression.
