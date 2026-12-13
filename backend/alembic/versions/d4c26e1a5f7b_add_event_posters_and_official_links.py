"""Add event poster and official ticket page fields."""

from alembic import op
import sqlalchemy as sa


revision = "d4c26e1a5f7b"
down_revision = "c9368a22e071"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("events", sa.Column("poster_url", sa.String(length=500), nullable=True))
    op.add_column("events", sa.Column("official_url", sa.String(length=2048), nullable=True))


def downgrade() -> None:
    op.drop_column("events", "official_url")
    op.drop_column("events", "poster_url")
