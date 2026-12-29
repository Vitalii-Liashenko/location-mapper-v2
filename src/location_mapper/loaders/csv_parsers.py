import csv
from collections.abc import Iterable

from location_mapper.domain.models import Country


def parse_countries(lines: Iterable[str]) -> list[Country]:
    """Розбирає CSV `description,iso_alpha_two_code`; перший рядок вважається заголовком.

    Кидає ValueError на першому невалідному рядку.
    """
    reader = csv.reader(lines, skipinitialspace=True)
    next(reader, None)
    return [_to_country(row, reader.line_num) for row in reader if row]


def _to_country(row: list[str], line: int) -> Country:
    name = row[0].strip()
    iso2_code = row[1].strip().upper() if len(row) > 1 else ""

    if not name:
        raise ValueError(f"line {line}: country name cannot be empty")
    if len(iso2_code) != 2:
        raise ValueError(f"line {line}: country ISO code must be exactly 2 characters")

    return Country(name=name, iso2_code=iso2_code)
