"""constrain booking statuses

Revision ID: c9368a22e071
Revises: 75e212a8fa88
Create Date: 2026-12-12

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c9368a22e071"
down_revision: Union[str, Sequence[str], None] = "75e212a8fa88"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Normalize the scaffold default, then enforce supported booking states."""
    op.execute(
        sa.text(
            "UPDATE bookings SET status = 'confirmed' "
            "WHERE status NOT IN ('confirmed', 'cancelled')"
        )
    )
    with op.batch_alter_table("bookings") as batch_op:
        batch_op.alter_column(
            "status",
            existing_type=sa.String(length=20),
            server_default="confirmed",
            existing_nullable=False,
        )
        batch_op.create_check_constraint(
            "ck_bookings_status_supported",
            "status IN ('confirmed', 'cancelled')",
        )


def downgrade() -> None:
    """Remove the status restriction and restore the prior default."""
    with op.batch_alter_table("bookings") as batch_op:
        batch_op.drop_constraint("ck_bookings_status_supported", type_="check")
        batch_op.alter_column(
            "status",
            existing_type=sa.String(length=20),
            server_default=sa.text("'pending'"),
            existing_nullable=False,
        )
