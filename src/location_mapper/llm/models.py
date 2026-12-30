from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel


class CityMatch(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    city_id: int
    confidence: Annotated[float, Field(ge=0, le=1)]


class SearchResponse(BaseModel):
    """Відповідь LLM на промпт пошуку.

    Коли модель не знає відповіді, вона повертає `{}`: це порожній список, а не помилка.
    """

    matches: list[CityMatch] = Field(default_factory=list)

    @field_validator("matches", mode="before")
    @classmethod
    def null_as_empty(cls, value: object) -> object:
        return [] if value is None else value


class LocationVariant(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)

    city: str
    country_iso2_code: str | None = None


class VariantsResponse(BaseModel):
    """Відповідь LLM на промпт `doYourBest`; `confidence` варіантів не використовується."""

    variants: list[LocationVariant] = Field(default_factory=list)

    @field_validator("variants", mode="before")
    @classmethod
    def null_as_empty(cls, value: object) -> object:
        return [] if value is None else value
