import csv
from collections.abc import Callable, Iterable
from pathlib import Path

from location_mapper.domain.models import City, Country

# Column positions in worldcities.csv: city, city_ascii, lat, lng, country, iso2, ..., id
CITY_COLUMNS = 11


def read_csv[T](path: Path, parse: Callable[[Iterable[str]], list[T]]) -> list[T]:
    """Reads the file with the parser; raises ValueError if it has no records."""
    # utf-8-sig strips the BOM if there is one
    with path.open(encoding="utf-8-sig", newline="") as file:
        records = parse(file)
    if not records:
        raise ValueError(f"{path} is empty or contains no data rows")
    return records


def parse_countries(lines: Iterable[str]) -> list[Country]:
    """Parses a `description,iso_alpha_two_code` CSV; the first line is treated as the header.

    Raises ValueError on the first invalid row.
    """
    reader = csv.reader(lines, skipinitialspace=True)
    next(reader, None)
    return [_to_country(row, reader.line_num) for row in reader if row]


def parse_cities(lines: Iterable[str]) -> list[City]:
    """Parses a CSV in the worldcities.csv format; the first line is treated as the header.

    Raises ValueError on the first invalid row.
    """
    reader = csv.reader(lines, skipinitialspace=True)
    next(reader, None)
    return [_to_city(row, reader.line_num) for row in reader if row]


def _to_city(row: list[str], line: int) -> City:
    if len(row) < CITY_COLUMNS:
        raise ValueError(f"line {line}: expected {CITY_COLUMNS} columns, got {len(row)}")

    name, name_ascii, lat, lng = row[:4]
    name = name.strip()
    iso2_code = row[5].strip().upper()
    raw_id = row[10].strip()

    if not raw_id.isdecimal() or int(raw_id) == 0:
        raise ValueError(f"line {line}: city ID must be a positive integer")
    if not name:
        raise ValueError(f"line {line}: city name cannot be empty")
    if len(iso2_code) != 2:
        raise ValueError(f"line {line}: country ISO2 code must be exactly 2 characters")

    return City(
        id=int(raw_id),
        name=name,
        name_ascii=name_ascii.strip() or name,
        country_iso2_code=iso2_code,
        lat=lat,
        lng=lng,
    )


def _to_country(row: list[str], line: int) -> Country:
    name = row[0].strip()
    iso2_code = row[1].strip().upper() if len(row) > 1 else ""

    if not name:
        raise ValueError(f"line {line}: country name cannot be empty")
    if len(iso2_code) != 2:
        raise ValueError(f"line {line}: country ISO code must be exactly 2 characters")

    return Country(name=name, iso2_code=iso2_code)
