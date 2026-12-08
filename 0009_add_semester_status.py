"""add semester status

Revision ID: 0009
Revises: 0008
Create Date: 2026-11-17

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0009"
down_revision: Union[str, None] = "0008"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("semesters") as batch_op:
        batch_op.add_column(
            sa.Column(
                "status",
                sa.String(length=20),
                nullable=False,
                server_default="upcoming",
            )
        )

    op.execute("UPDATE semesters SET status = 'active' WHERE is_current = TRUE")
    op.execute(
        "UPDATE semesters SET status = 'completed' "
        "WHERE is_current = FALSE AND end_date < CURRENT_DATE"
    )


def downgrade() -> None:
    with op.batch_alter_table("semesters") as batch_op:
        batch_op.drop_column("status")
