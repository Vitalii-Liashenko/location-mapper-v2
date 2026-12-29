from pathlib import Path

import pytest

from location_mapper.domain.models import Country
from location_mapper.loaders.csv_parsers import parse_countries

ROOT = Path(__file__).parents[2]
HEADER = '"description","iso_alpha_two_code"'


def parse_file(path: Path) -> list[Country]:
    with path.open(encoding="utf-8", newline="") as file:
        return parse_countries(file)


def test_parses_test_file() -> None:
    countries = parse_file(ROOT / "tests" / "data" / "test_country_code.csv")

    assert countries[0] == Country(name="United States", iso2_code="US")


def test_full_file_keeps_namibia_code_and_quoted_names() -> None:
    countries = {c.name: c.iso2_code for c in parse_file(ROOT / "data" / "country_code.csv")}

    assert countries["Namibia"] == "NA"
    assert countries["Bonaire, Sint Eustatius and Saba"] == "BQ"


def test_trims_values_uppercases_code_and_skips_empty_lines() -> None:
    countries = parse_countries([HEADER, "", "  Namibia , na ", ""])

    assert countries == [Country(name="Namibia", iso2_code="NA")]


@pytest.mark.parametrize("content", [[], [HEADER]])
def test_returns_nothing_without_data_rows(content: list[str]) -> None:
    assert parse_countries(content) == []


@pytest.mark.parametrize(
    ("row", "message"),
    [
        (",US", "name cannot be empty"),
        ("France", "exactly 2 characters"),
        ("France,", "exactly 2 characters"),
        ("France,FRA", "exactly 2 characters"),
    ],
)
def test_rejects_invalid_row(row: str, message: str) -> None:
    with pytest.raises(ValueError, match=f"line 2: .*{message}"):
        parse_countries([HEADER, row])
