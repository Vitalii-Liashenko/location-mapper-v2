from typing import Annotated

from fastapi import APIRouter, Depends

from location_mapper.api.schemas import LocationMatch, LocationMatchRequest, LocationMatchResponse
from location_mapper.dependencies import get_matching_service
from location_mapper.domain.models import MatchedCity
from location_mapper.services.matching import MatchingService

router = APIRouter(prefix="/api")

Service = Annotated[MatchingService, Depends(get_matching_service)]


@router.post("/locations/match")
def match(request: LocationMatchRequest, service: Service) -> LocationMatchResponse:
    location = request.location
    matched = service.match(
        location.location_name, location.country_iso2_code, request.options.do_your_best
    )
    return LocationMatchResponse(matches=[_to_response(item) for item in matched])


def _to_response(item: MatchedCity) -> LocationMatch:
    return LocationMatch(
        country_iso2_code=item.city.country_iso2_code,
        city_name=item.city.name_ascii,
        city_id=item.city.id,
        latitude=item.city.lat,
        longitude=item.city.lng,
        confidence=item.confidence,
        admin_name=item.city.admin_name,
        population=item.city.population,
    )
