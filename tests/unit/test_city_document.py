from location_mapper.domain.models import City
from location_mapper.services.embedding import to_document


def test_city_document_has_region_and_population() -> None:
    city = City(
        id=1076532519,
        name="São Paulo",
        name_ascii="Sao Paulo",
        country_iso2_code="BR",
        lat="-23.5504",
        lng="-46.6339",
        admin_name="São Paulo",
        population=23086000,
    )

    document = to_document(city)

    assert document.id == "1076532519"
    assert document.page_content == (
        "id=1076532519, name=São Paulo, nameAscii=Sao Paulo, "
        "region=São Paulo, country=BR, population=23086000"
    )
    assert document.metadata == {"countryIso2Code": "BR"}


def test_city_document_omits_unknown_values() -> None:
    city = City(1, "Kyiv", "Kyiv", "UA", "50.45", "30.52")

    assert to_document(city).page_content == "id=1, name=Kyiv, nameAscii=Kyiv, country=UA"
