"""add authentication role constraints

Revision ID: 75e212a8fa88
Revises: b38edcd99506
Create Date: 2026-12-11 23:54:01.752986

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '75e212a8fa88'
down_revision: Union[str, Sequence[str], None] = 'b38edcd99506'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Limit user roles to supported values without dropping existing rows."""
    op.execute(
        sa.text(
            "UPDATE users SET role = 'user' "
            "WHERE role NOT IN ('user', 'admin')"
        )
    )
    with op.batch_alter_table("users") as batch_op:
        batch_op.alter_column(
            "role",
            existing_type=sa.String(length=30),
            server_default="user",
            existing_nullable=False,
        )
        batch_op.create_check_constraint(
            "ck_users_role_supported", "role IN ('user', 'admin')"
        )


def downgrade() -> None:
    """Remove role restriction and restore the prior default without data loss."""
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_constraint("ck_users_role_supported", type_="check")
        batch_op.alter_column(
            "role",
            existing_type=sa.String(length=30),
            server_default=sa.text("'customer'"),
            existing_nullable=False,
        )
