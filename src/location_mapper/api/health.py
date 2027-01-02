from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Depends, Response

from location_mapper.api.schemas import HealthResponse
from location_mapper.dependencies import get_health_checks
from location_mapper.services.health import HealthChecks, run_checks

router = APIRouter()

Checks = Annotated[HealthChecks, Depends(get_health_checks)]


@router.get("/health", responses={HTTPStatus.SERVICE_UNAVAILABLE: {"model": HealthResponse}})
def health(checks: Checks, response: Response) -> HealthResponse:
    """Checks the databases only: no OpenAI calls."""
    results = run_checks(checks)
    if not all(results.values()):
        response.status_code = HTTPStatus.SERVICE_UNAVAILABLE
    return HealthResponse(
        status="ok" if all(results.values()) else "unavailable",
        checks={name: "ok" if passed else "unavailable" for name, passed in results.items()},
    )
