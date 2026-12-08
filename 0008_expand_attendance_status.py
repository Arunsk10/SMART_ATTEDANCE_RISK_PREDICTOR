"""expand attendance status and migrate legacy medical leave values

Revision ID: 0008
Revises: 0007
Create Date: 2026-11-14

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0008"
down_revision: Union[str, None] = "0007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ``medical_leave_approved`` / ``medical_leave_rejected`` exceed the old
    # 20 character limit, so widen the column before migrating legacy values.
    with op.batch_alter_table("attendance_records") as batch_op:
        batch_op.alter_column(
            "status",
            existing_type=sa.String(length=20),
            type_=sa.String(length=32),
            existing_nullable=False,
        )

    op.execute(
        "UPDATE attendance_records "
        "SET status = 'medical_leave_approved' "
        "WHERE status = 'medical_leave'"
    )


def downgrade() -> None:
    op.execute(
        "UPDATE attendance_records "
        "SET status = 'medical_leave' "
        "WHERE status = 'medical_leave_approved'"
    )
    op.execute(
        "UPDATE attendance_records "
        "SET status = 'medical_leave' "
        "WHERE status = 'medical_leave_rejected'"
    )

    with op.batch_alter_table("attendance_records") as batch_op:
        batch_op.alter_column(
            "status",
            existing_type=sa.String(length=32),
            type_=sa.String(length=20),
            existing_nullable=False,
        )
