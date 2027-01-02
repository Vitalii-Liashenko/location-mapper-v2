"""Add the region and the population of a city, which tell namesakes apart

Revision ID: 005
Revises: 004
"""

from alembic import op

revision: str = "005"
down_revision: str | None = "004"


def upgrade() -> None:
    # Nullable: the CSV leaves some values empty, and existing rows get them on the next load
    op.execute("ALTER TABLE city ADD COLUMN admin_name VARCHAR(100), ADD COLUMN population INTEGER")
    op.execute("COMMENT ON COLUMN city.admin_name IS 'State, province or another region'")
    op.execute("COMMENT ON COLUMN city.population IS 'Population estimate'")


def downgrade() -> None:
    op.execute("ALTER TABLE city DROP COLUMN population, DROP COLUMN admin_name")
