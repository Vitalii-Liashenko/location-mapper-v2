from location_mapper.domain.models import City
from location_mapper.services.embedding import to_document


def test_city_document_matches_java_format() -> None:
    city = City(
        id=1076532519,
        name="São Paulo",
        name_ascii="Sao Paulo",
        country_iso2_code="BR",
        lat="-23.5504",
        lng="-46.6339",
    )

    document = to_document(city)

    assert document.id == "1076532519"
    assert document.page_content == (
        "id=1076532519, name=São Paulo, nameAscii=Sao Paulo, "
        "country=Country[name=null, iso2Code=BR]"
    )
    assert document.metadata == {"countryIso2Code": "BR"}
