# План міграції location-mapper з Java на Python

## Рішення

- **Еталон поведінки — Java-код.** `PRD.md` не є джерелом вимог для міграції.
- **Векторна БД — ChromaDB.**
- **LLM-оркестрація — LangChain.**
- Спочатку паритет із Java-версією, потім виправлення дефектів.
- **Python-версія — окремий проєкт в окремому репозиторії.** Java-проєкт лишається без змін як еталон.

## Репозиторії

| Проєкт | Шлях |
|---|---|
| Java (еталон, лише читання) | `C:\work\location-mapper` |
| Python (новий) | `C:\notwork\location-mapper-v2` |

Шляхи до Java-коду та ресурсів у цьому плані (`config/…`, `service/…`, `src/main/resources/…`) відносні до Java-проєкту `C:\work\location-mapper`; Java-класи лежать у `src/main/java/com/liashenko/v/locationmapper/`. CSV-файли (робочі й тестові) копіюються в новий проєкт.

## Стек

| Призначення | Зараз | Python |
|---|---|---|
| Мова | Java 21 | Python 3.13+ |
| Залежності та збірка | Gradle | `uv` + `pyproject.toml` |
| Web і документація API | Spring Web, springdoc | FastAPI, Uvicorn |
| Валідація та конфіг | Jakarta Validation, `application.yaml` | Pydantic v2, `pydantic-settings` |
| LLM та embeddings | LangChain4j 0.36.2 | `langchain-core`, `langchain-openai` (`ChatOpenAI`, `OpenAIEmbeddings`) |
| Вектори | `langchain4j-chroma` | `langchain-chroma` (`Chroma`), ChromaDB окремим сервісом |
| БД | Spring JDBC, PostgreSQL 15 | SQLAlchemy 2 Core + `psycopg` 3 |
| Міграції | Flyway | Alembic |
| Тести та якість | JUnit, Testcontainers | `pytest`, `testcontainers`, `ruff`, `mypy` |

## Поведінка, яку треба перенести

### API

| Ендпоінт | Успішний статус |
|---|---|
| `POST /api/locations/match` | 200 |
| `POST /admin/api/sql-db/load/countries` | 201 |
| `POST /admin/api/sql-db/load/cities` | 201 |
| `POST /admin/api/vector-db/load/cities` | 201 |

- Порт 8082 (Java-версія використовує 8080).
- JSON у camelCase: `locationName`, `countryIso2Code`, `doYourBest`, `cityName`, `cityId`, `latitude`, `longitude`, `confidence`.
- Валідація: `locationName` не порожній і до 500 символів; `countryIso2Code` необов'язковий, рівно 2 символи; `options` за замовчуванням `{"doYourBest": false}`.
- Помилка валідації — 400 (FastAPI за замовчуванням повертає 422, обробник треба перевизначити).
- `cityName` у відповіді містить ASCII-назву (`name_ascii`).

### LLM і пошук

| Параметр | Значення |
|---|---|
| Модель чату | `gpt-4o-mini`, як у Java та еталоні (у конфігу) |
| Temperature / max tokens / timeout | 0.2 / 2000 / 60 с |
| Формат відповіді | JSON mode |
| Модель embeddings | `text-embedding-3-small` |
| Колекція Chroma | `location_cities` |
| Metadata документа | `countryIso2Code` |
| Батч завантаження векторів | 100 |
| Пошук | top-3, мінімальний score 0, без фільтра за країною |

- Текст запиту: `Location '<name>'` або `Location '<name>' in country '<code>'`.
- Формат документа: `id=<id>, name=<name>, nameAscii=<nameAscii>, country=Country[name=null, iso2Code=<code>]`.
- Джерело для embeddings — `worldcities.csv`, а не PostgreSQL.
- Промпт пошуку — `PROMPT_TEMPLATE` у `config/LangChainConfig.java`; промпт `doYourBest` — `SYSTEM_PROMPT` у `service/ResolveLocationAiServiceChat.java`.
- `doYourBest` спрацьовує лише коли перший пошук нічого не знайшов; кожен запропонований варіант знову проходить пошук.
- `confidence` визначає LLM, а не векторна схожість.

### Дані

- Таблиці `country` і `city` без foreign key, з тими самими індексами (див. `src/main/resources/db/migration/ddl/`).
- Upsert батчами по 1000.
- 346 міст мають коди країн, яких немає в `country_code.csv` (PR, XK, CD, CI та інші), тому додавання foreign key зламає завантаження.
- CSV читати стандартним модулем `csv`: `pandas` за замовчуванням перетворює код Намібії `NA` на порожнє значення.

### Що не переноситься

- **Пам'ять розмови.** `ConversationalRetrievalChain` за замовчуванням тримає 10 повідомлень, спільних для всіх запитів, тому попередні локації потрапляють у наступні промпти. У Python кожен запит незалежний.
- **Метрики та health checks.** Налаштування `management` є в `application.yaml`, але залежності `actuator` у `build.gradle` немає.

## Кроки міграції

1. **Еталон:** зібрати тестові локації з очікуваними містами та записати відповіді Java-версії. Враховувати вплив спільної пам'яті (перезапускати застосунок між запитами).
2. **Каркас:** `uv`, FastAPI, налаштування, Docker Compose, CI з `ruff`, `mypy`, `pytest`.
3. **Дані:** схема в Alembic, парсери CSV, репозиторії, два SQL-ендпоінти. Перенести `CsvDataLoaderServiceIntegrationTest` і тестові CSV.
4. **Вектори:** завантаження в Chroma. Перевірити сумісність клієнта із сервером: образ `chromadb/chroma:0.6.2` найімовірніше доведеться оновити, а колекцію завантажити заново.
5. **Matching:** два промпти, пошук, fallback `doYourBest`.
6. **Порівняння** з еталоном з кроку 1, `Dockerfile` і README.

Примітка щодо LangChain: у промптах є приклади JSON з `{}`, які `ChatPromptTemplate` сприйме як змінні. Дужки треба екранувати або передавати готовий `SystemMessage`.

## Структура нового проєкту

```
location-mapper-v2/
├── README.md
├── .gitignore
├── pyproject.toml
├── uv.lock
├── .env.example
├── Dockerfile
├── docker-compose.yml
├── alembic.ini
├── migrations/versions/
├── data/
│   ├── country_code.csv
│   └── worldcities.csv
├── src/location_mapper/
│   ├── main.py
│   ├── config.py
│   ├── dependencies.py
│   ├── api/
│   │   ├── matching.py
│   │   ├── admin.py
│   │   ├── schemas.py
│   │   └── errors.py
│   ├── domain/models.py
│   ├── services/
│   │   ├── matching.py
│   │   ├── embedding.py
│   │   └── data_loading.py
│   ├── repositories/
│   │   ├── countries.py
│   │   └── cities.py
│   ├── vectorstore/chroma.py
│   ├── llm/
│   │   ├── models.py
│   │   ├── prompts.py
│   │   └── chains.py
│   └── loaders/csv_parsers.py
└── tests/
    ├── unit/
    ├── integration/
    └── evaluation/
```

## Відомі дефекти

Виправляти окремим етапом після паритету:

- Фільтр `countryIso2Code` не обмежує пошук.
- Повторне завантаження дублює вектори. Рекомендація: виправити одразу (ID документа = `city_id`), бо це не змінює API.
- Невідомий `cityId` від LLM або запит без `location` дають 500.
- Результати `doYourBest` не дедуплікуються й не сортуються.
- Admin-ендпоінти не захищені. Свідомо не виправляється: навчальний проєкт, захист був би переускладненням.
