# Еталон Java-версії

- `cases.json` — 20 запитів; `expectedCities` — те, що очікує людина, а не що повернула Java.
- `baseline.json` — статус і тіло відповіді Java; `fallbackUsed` — чи спрацював `doYourBest`.

## Умови запису (2026-12-29)

- Чат: `gpt-4o-mini`; embeddings: `text-embedding-3-small`.
- Колекція `location_cities_baseline`: 48 059 документів, без дублікатів
  (у `location_cities` їх 104 418, тому вона не використовувалась).
- Новий процес Java на кожен запит, щоб не впливала спільна пам'ять розмови.

## Порівняння

- Порівнювати статус і набір `cityId`; `confidence` коливається між прогонами (бачили ±0.05).
- Тіла помилок містять `timestamp` і формат Spring: порівнювати лише статус.
- `invalid-no-location` дає 500: це відомий дефект.
- `country-london-ca` повертає порожній список, хоча London (CA) є в даних:
  пошук не фільтрує за країною.

## Звіт

`uv run python scripts/compare_baseline.py` проганяє запити через запущений застосунок і
переписує `report.md`. Пояснення розбіжностей беруться з `explanations.json`.
