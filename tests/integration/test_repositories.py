from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace
from typing import Any

from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_core.vectorstores import InMemoryVectorStore
from sqlalchemy import Engine, event, text

from location_mapper.domain.models import City, Country
from location_mapper.repositories.cities import find_cities_by_name, get_cities_by_ids, save_cities
from location_mapper.repositories.countries import save_countries
from location_mapper.services.matching import find_candidates


def city(city_id: int, name: str = "Kyiv", lat: str = "50.45") -> City:
    return City(
        id=city_id,
        name=name,
        name_ascii=name,
        country_iso2_code="UA",
        lat=lat,
        lng="30.52",
    )


def fetch(engine: Engine, query: str) -> list[tuple[Any, ...]]:
    with engine.connect() as connection:
        return [tuple(row) for row in connection.execute(text(query))]


@contextmanager
def recorded_batch_sizes(engine: Engine) -> Iterator[list[int]]:
    sizes: list[int] = []

    def record(*args: Any) -> None:
        parameters, executemany = args[3], args[5]
        sizes.append(len(parameters) if executemany else 1)

    event.listen(engine, "before_cursor_execute", record)
    try:
        yield sizes
    finally:
        event.remove(engine, "before_cursor_execute", record)


def test_repeated_country_upsert_updates_instead_of_duplicating(migrated_engine: Engine) -> None:
    with migrated_engine.begin() as connection:
        save_countries(connection, [Country("Namibia", "NA"), Country("Ukrain", "UA")])
    with migrated_engine.begin() as connection:
        save_countries(connection, [Country("Namibia", "NA"), Country("Ukraine", "UA")])

    assert fetch(migrated_engine, "SELECT iso_2_code, name FROM country ORDER BY iso_2_code") == [
        ("NA", "Namibia"),
        ("UA", "Ukraine"),
    ]


def test_repeated_city_upsert_updates_instead_of_duplicating(migrated_engine: Engine) -> None:
    with migrated_engine.begin() as connection:
        save_cities(connection, [city(1, name="Kiev", lat="0")])
    with migrated_engine.begin() as connection:
        save_cities(connection, [city(1, name="Kyiv", lat="50.45")])

    assert fetch(
        migrated_engine,
        "SELECT id, name, name_ascii, country_iso_2_code, lat, lng FROM city",
    ) == [(1, "Kyiv", "Kyiv", "UA", "50.45", "30.52")]


def test_reloading_fills_region_and_population(migrated_engine: Engine) -> None:
    # Rows saved before migration 005 have neither
    with migrated_engine.begin() as connection:
        save_cities(connection, [city(1)])
    with migrated_engine.begin() as connection:
        save_cities(connection, [replace(city(1), admin_name="Kyiv City", population=2952301)])

    assert fetch(migrated_engine, "SELECT admin_name, population FROM city") == [
        ("Kyiv City", 2952301)
    ]


def test_saves_cities_in_batches_of_1000(migrated_engine: Engine) -> None:
    cities = [city(city_id) for city_id in range(1, 2502)]

    with recorded_batch_sizes(migrated_engine) as sizes, migrated_engine.begin() as connection:
        save_cities(connection, cities)

    assert sizes == [1000, 1000, 501]
    assert fetch(migrated_engine, "SELECT count(*) FROM city") == [(2501,)]


def test_saving_nothing_is_allowed(migrated_engine: Engine) -> None:
    with migrated_engine.begin() as connection:
        save_countries(connection, [])
        save_cities(connection, [])

    assert fetch(migrated_engine, "SELECT count(*) FROM city") == [(0,)]


def test_get_cities_by_ids_skips_unknown(migrated_engine: Engine) -> None:
    city = City(1, "São Paulo", "Sao Paulo", "BR", "-23.5504", "-46.6339", "São Paulo", 23086000)
    with migrated_engine.begin() as connection:
        save_cities(connection, [city])

        assert get_cities_by_ids(connection, [1, 2]) == {1: city}
        assert get_cities_by_ids(connection, []) == {}


def test_cities_are_found_by_either_name_ignoring_case(migrated_engine: Engine) -> None:
    kyiv = City(1, "Київ", "Kyiv", "UA", "50.45", "30.52", "Kyiv City", 2952301)
    with migrated_engine.begin() as connection:
        save_cities(connection, [kyiv, city(2, "Kyivske")])

    with migrated_engine.connect() as connection:
        for name in ("KYIV", "київ", " Kyiv "):
            assert find_cities_by_name(connection, name, None, limit=20) == [kyiv]
        assert find_cities_by_name(connection, "Kyiv\0", None, limit=20) == []


def test_all_namesakes_become_candidates_within_the_country(migrated_engine: Engine) -> None:
    namesakes = [city(number, "Springfield") for number in range(1, 13)]
    abroad = replace(city(13, "Springfield"), country_iso2_code="CA")
    with migrated_engine.begin() as connection:
        save_cities(connection, [*namesakes, abroad])
    store = InMemoryVectorStore(DeterministicFakeEmbedding(size=8))

    def find_by_name(name: str, country_iso2_code: str | None, limit: int) -> list[City]:
        with migrated_engine.connect() as connection:
            return find_cities_by_name(connection, name, country_iso2_code, limit)

    everywhere = find_candidates(store, find_by_name, "springfield")
    in_ukraine = find_candidates(store, find_by_name, "Springfield", "ua")

    assert [document.id for document in everywhere] == [str(number) for number in range(1, 14)]
    assert [document.id for document in in_ukraine] == [str(number) for number in range(1, 13)]
