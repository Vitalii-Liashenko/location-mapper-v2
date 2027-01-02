"""Add indexes for the case-insensitive search of cities by name

Revision ID: 003
Revises: 002
"""

from alembic import op

revision: str = "003"
down_revision: str | None = "002"


def upgrade() -> None:
    op.execute("CREATE INDEX idx_city_name_lower ON city (lower(name))")
    op.execute("CREATE INDEX idx_city_name_ascii_lower ON city (lower(name_ascii))")
    # Statistics on the expressions, which autovacuum collects only after the data changes
    op.execute("ANALYZE city")


def downgrade() -> None:
    op.execute("DROP INDEX idx_city_name_ascii_lower")
    op.execute("DROP INDEX idx_city_name_lower")
