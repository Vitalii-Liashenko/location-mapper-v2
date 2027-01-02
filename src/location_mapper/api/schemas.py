from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)


class LocationInput(CamelModel):
    location_name: Annotated[str, Field(max_length=500)]
    country_iso2_code: Annotated[str, Field(min_length=2, max_length=2)] | None = None

    @field_validator("location_name")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must not be blank")
        return value


class MatchingOptions(CamelModel):
    do_your_best: bool = False


class LocationMatchRequest(CamelModel):
    location: LocationInput
    options: MatchingOptions = Field(default_factory=MatchingOptions)


class LocationMatch(CamelModel):
    model_config = ConfigDict(validate_by_name=True, validate_by_alias=True)

    country_iso2_code: str
    city_name: str
    city_id: int
    latitude: str
    longitude: str
    confidence: Annotated[float, Field(ge=0, le=1)]
    admin_name: str | None = None
    population: int | None = None


class LocationMatchResponse(CamelModel):
    model_config = ConfigDict(validate_by_name=True, validate_by_alias=True)

    matches: list[LocationMatch]


class HealthResponse(BaseModel):
    status: Literal["ok", "unavailable"]
    checks: dict[str, Literal["ok", "unavailable"]]
