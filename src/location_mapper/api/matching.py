from fastapi import APIRouter

from location_mapper.api.schemas import LocationMatch, LocationMatchRequest, LocationMatchResponse

router = APIRouter(prefix="/api")


@router.post("/locations/match")
def match(request: LocationMatchRequest) -> LocationMatchResponse:
    # Заглушка: справжній пошук з'явиться в кроці 6.5
    stub = LocationMatch(
        country_iso2_code="UA",
        city_name="Kyiv",
        city_id=1,
        latitude="50.45",
        longitude="30.5233",
        confidence=0.99,
    )
    return LocationMatchResponse(matches=[stub])
