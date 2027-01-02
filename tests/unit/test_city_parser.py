from pathlib import Path

import pytest

from location_mapper.domain.models import City
from location_mapper.loaders.csv_parsers import parse_cities

ROOT = Path(__file__).parents[2]
HEADER = "city,city_ascii,lat,lng,country,iso2,iso3,admin_name,capital,population,id"


def parse_file(path: Path) -> list[City]:
    with path.open(encoding="utf-8", newline="") as file:
        return parse_cities(file)


def city_row(
    name: str = "Kyiv",
    name_ascii: str = "Kyiv",
    lat: str = "50.45",
    lng: str = "30.52",
    iso2: str = "UA",
    city_id: str = "1",
    admin_name: str = "",
    population: str = "",
) -> str:
    return f"{name},{name_ascii},{lat},{lng},Country,{iso2},,{admin_name},,{population},{city_id}"


def test_parses_test_file() -> None:
    cities = parse_file(ROOT / "tests" / "data" / "test_worldcities.csv")

    assert [city.id for city in cities] == [1, 2, 3]
    assert cities[0] == City(
        id=1,
        name="New York",
        name_ascii="New York",
        country_iso2_code="US",
        lat="40.7128",
        lng="-74.0060",
        admin_name="New York",
        population=8398748,
    )


def test_parses_full_file() -> None:
    cities = parse_file(ROOT / "data" / "worldcities.csv")

    assert len(cities) == len({city.id for city in cities})
    assert any(not city.name.isascii() and city.name_ascii.isascii() for city in cities)
    assert any(city.country_iso2_code == "NA" for city in cities)


def test_keeps_non_ascii_name() -> None:
    [city] = parse_cities([HEADER, city_row(name="São Paulo", name_ascii="Sao Paulo", iso2="BR")])

    assert (city.name, city.name_ascii) == ("São Paulo", "Sao Paulo")


@pytest.mark.parametrize("name_ascii", ["", "   "])
def test_empty_ascii_name_falls_back_to_name(name_ascii: str) -> None:
    [city] = parse_cities([HEADER, city_row(name="Київ", name_ascii=name_ascii)])

    assert city.name_ascii == "Київ"


def test_keeps_empty_coordinates_as_empty_strings() -> None:
    [city] = parse_cities([HEADER, city_row(lat="", lng="")])

    assert (city.lat, city.lng) == ("", "")


@pytest.mark.parametrize(("value", "expected"), [("11001", 11001), ("11001.00", 11001), ("0", 0)])
def test_parses_region_and_population(value: str, expected: int) -> None:
    [city] = parse_cities([HEADER, city_row(admin_name=" Kyiv City ", population=value)])

    assert (city.admin_name, city.population) == ("Kyiv City", expected)


def test_empty_region_and_population_are_none() -> None:
    [city] = parse_cities([HEADER, city_row(admin_name=" ", population=" ")])

    assert (city.admin_name, city.population) == (None, None)


def test_trims_values_uppercases_code_and_skips_empty_lines() -> None:
    [city] = parse_cities([HEADER, "", city_row(name=" Kyiv ", iso2=" ua ", city_id=" 7 ")])

    assert (city.name, city.country_iso2_code, city.id) == ("Kyiv", "UA", 7)


@pytest.mark.parametrize(
    ("row", "message"),
    [
        (city_row(city_id=""), "positive integer"),
        (city_row(city_id="0"), "positive integer"),
        (city_row(city_id="-1"), "positive integer"),
        (city_row(city_id="abc"), "positive integer"),
        (city_row(name=" "), "name cannot be empty"),
        (city_row(iso2=""), "exactly 2 characters"),
        (city_row(population="many"), "whole number"),
        (city_row(population="-1"), "whole number"),
        (city_row(population="1.5"), "whole number"),
        (city_row(population="NaN"), "whole number"),
        (city_row(iso2="UKR"), "exactly 2 characters"),
        ("Kyiv,Kyiv,50.45", "expected 11 columns"),
    ],
)
def test_rejects_invalid_row(row: str, message: str) -> None:
    with pytest.raises(ValueError, match=f"line 2: .*{message}"):
        parse_cities([HEADER, row])
