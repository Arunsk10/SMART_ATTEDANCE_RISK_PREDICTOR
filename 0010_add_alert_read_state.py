"""add alert read state and category

Revision ID: 0010
Revises: 0009
Create Date: 2026-11-17

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0010"
down_revision: Union[str, None] = "0009"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("alerts") as batch_op:
        batch_op.add_column(
            sa.Column(
                "category",
                sa.String(length=20),
                nullable=False,
                server_default="shortage",
            )
        )
        batch_op.add_column(
            sa.Column(
                "is_read",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            )
        )
        batch_op.add_column(
            sa.Column("read_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.create_index(
            "idx_alerts_student_unread", ["student_id", "is_read"], unique=False
        )


def downgrade() -> None:
    with op.batch_alter_table("alerts") as batch_op:
        batch_op.drop_index("idx_alerts_student_unread")
        batch_op.drop_column("read_at")
        batch_op.drop_column("is_read")
        batch_op.drop_column("category")
