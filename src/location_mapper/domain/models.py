from dataclasses import dataclass


@dataclass(frozen=True)
class Country:
    name: str
    iso2_code: str
