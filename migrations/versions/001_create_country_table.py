"""Create country table

Revision ID: 001
Revises:
"""

from alembic import op

revision: str = "001"
down_revision: str | None = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE country (
            name VARCHAR(100) NOT NULL,
            iso_2_code VARCHAR(2) NOT NULL PRIMARY KEY
        )
    """)
    op.execute("CREATE INDEX idx_country_name ON country (name)")
    op.execute(
        "COMMENT ON TABLE country IS 'Countries with ISO 2-letter codes for location matching'"
    )
    op.execute(
        "COMMENT ON COLUMN country.name IS 'Full country name (e.g., United States, France)'"
    )
    op.execute(
        "COMMENT ON COLUMN country.iso_2_code IS 'ISO 3166-1 alpha-2 country code (e.g., US, FR)'"
    )


def downgrade() -> None:
    op.execute("DROP TABLE country")
