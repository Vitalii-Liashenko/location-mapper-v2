from dataclasses import dataclass


@dataclass(frozen=True)
class Country:
    name: str
    iso2_code: str


@dataclass(frozen=True)
class City:
    id: int
    name: str
    name_ascii: str
    country_iso2_code: str
    lat: str
    lng: str


@dataclass(frozen=True)
class MatchedCity:
    city: City
    confidence: float
