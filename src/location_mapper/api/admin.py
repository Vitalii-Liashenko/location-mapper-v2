from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from location_mapper.dependencies import get_data_loading_service
from location_mapper.services.data_loading import DataLoadingService

router = APIRouter(prefix="/admin/api")

Service = Annotated[DataLoadingService, Depends(get_data_loading_service)]


@router.post("/sql-db/load/countries", status_code=status.HTTP_201_CREATED, response_class=Response)
def load_countries(service: Service) -> None:
    service.load_countries()


@router.post("/sql-db/load/cities", status_code=status.HTTP_201_CREATED, response_class=Response)
def load_cities(service: Service) -> None:
    service.load_cities()
