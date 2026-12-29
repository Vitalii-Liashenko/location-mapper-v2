from langchain_core.documents import Document

from location_mapper.domain.models import City

COUNTRY_CODE_METADATA_KEY = "countryIso2Code"


def to_document(city: City) -> Document:
    """Документ міста для векторної БД; ID = `city_id`, щоб повторне завантаження не дублювало."""
    # Текст повторює Java-версію разом із toString() запису Country, де name завжди null
    text = (
        f"id={city.id}, name={city.name}, nameAscii={city.name_ascii}, "
        f"country=Country[name=null, iso2Code={city.country_iso2_code}]"
    )
    return Document(
        id=str(city.id),
        page_content=text,
        metadata={COUNTRY_CODE_METADATA_KEY: city.country_iso2_code},
    )
