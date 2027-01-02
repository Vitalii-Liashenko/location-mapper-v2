# Evaluation

`cases.json` holds 23 requests with the status and the cities a person expects for each. A name
shared by several cities (without a country, or within the given one) expects all of them.

`uv run python scripts/evaluate.py`, from the project root, sends them to the running app and
prints which ones pass. It needs loaded data and calls OpenAI.

Cities are compared by `cityId`. A case passes when the status matches and the matched cities
are exactly the expected ones. LLM answers vary between runs, so a single failure is not
necessarily a regression.

## Metrics

- recall: share of the expected cities that were matched;
- precision: share of the matched cities that were expected;
- recall@k: share of the expected cities among the `TOP_K` candidates of the search, before the
  LLM. The script runs this search itself, so it needs the same settings as the app.

The summary is the mean over the cases that have the metric: recall and recall@k are undefined
when no city is expected, precision when nothing is matched. With `TOP_K` candidates, recall@k
of a name shared by more cities cannot reach 1.

## Baseline

`baseline.json` is a saved run with its date, models, `TOP_K` and results per case. Compare a
new run with it, and replace it only when a change is accepted:

`uv run python scripts/evaluate.py --output tests/evaluation/baseline.json`

## LangSmith experiment

`uv run --env-file .env python scripts/evaluate_langsmith.py`, from the project root.

The cases are copied to the `location-mapper-cases` dataset and run as an experiment with the
`passed`, `recall`, `precision` and `recallAtK` scores; the printed link opens it. The app runs inside the script, so only the databases
with loaded data must be up. It calls OpenAI and needs the `LANGSMITH_*` variables.

To compare experiments, change a setting for one run, for example the model
(`CHAT_MODEL=gpt-4o`), and select both experiments on the dataset page.
