"""Drop the index on name_ascii: names are searched through lower(), which cannot use it

Revision ID: 004
Revises: 003
"""

from alembic import op

revision: str = "004"
down_revision: str | None = "003"


def upgrade() -> None:
    op.execute("DROP INDEX idx_city_name_ascii")


def downgrade() -> None:
    op.execute("CREATE INDEX idx_city_name_ascii ON city (name_ascii)")
