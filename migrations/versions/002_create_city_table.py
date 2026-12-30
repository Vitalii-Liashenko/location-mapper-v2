"""Create city table

Revision ID: 002
Revises: 001

There is deliberately no foreign key to country: worldcities.csv has country codes
that are missing from country_code.csv.
"""

from alembic import op

revision: str = "002"
down_revision: str | None = "001"


def upgrade() -> None:
    op.execute("""
        CREATE TABLE city (
            id INTEGER PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            name_ascii VARCHAR(100) NOT NULL,
            country_iso_2_code VARCHAR(2),
            lat VARCHAR,
            lng VARCHAR
        )
    """)
    op.execute("CREATE INDEX idx_city_country ON city (country_iso_2_code)")
    op.execute("CREATE INDEX idx_city_name_ascii ON city (name_ascii)")
    op.execute(
        "COMMENT ON TABLE city IS "
        "'Cities with geographic and administrative information for location matching'"
    )
    op.execute("COMMENT ON COLUMN city.id IS 'Unique city identifier from worldcities CSV file'")
    op.execute("COMMENT ON COLUMN city.name IS 'City name in original script/language'")
    op.execute(
        "COMMENT ON COLUMN city.name_ascii IS "
        "'City name in ASCII characters for consistent processing'"
    )
    op.execute("COMMENT ON COLUMN city.country_iso_2_code IS 'Country code, no foreign key'")
    op.execute("COMMENT ON COLUMN city.lat IS 'Latitude coordinate as string'")
    op.execute("COMMENT ON COLUMN city.lng IS 'Longitude coordinate as string'")


def downgrade() -> None:
    op.execute("DROP TABLE city")
