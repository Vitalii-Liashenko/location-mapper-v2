from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel


class CityMatch(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    city_id: int
    confidence: Annotated[float, Field(ge=0, le=1)]


class SearchResponse(BaseModel):
    """LLM answer to the search prompt.

    When the model does not know the answer it returns `{}`: an empty list, not an error.
    """

    matches: list[CityMatch] = Field(default_factory=list)

    @field_validator("matches", mode="before")
    @classmethod
    def null_as_empty(cls, value: object) -> object:
        return [] if value is None else value


class LocationVariant(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    city: str
    country_iso2_code: Annotated[str, Field(pattern="^[A-Za-z]{2}$")] | None = None
    # Not used, but the prompt asks for it: without a place in the schema the model
    # writes it into the country code
    confidence: float | None = None


class VariantsResponse(BaseModel):
    """LLM answer to the `doYourBest` prompt."""

    variants: list[LocationVariant] = Field(default_factory=list)

    @field_validator("variants", mode="before")
    @classmethod
    def null_as_empty(cls, value: object) -> object:
        return [] if value is None else value
