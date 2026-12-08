"""create medical leaves table

Revision ID: 0006
Revises: 0005
Create Date: 2026-01-16

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0006"
down_revision: Union[str, None] = "0005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "medical_leaves",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("student_id", sa.String(length=36), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("certificate_file", sa.String(length=512), nullable=True),
        sa.Column("certificate_filename", sa.String(length=256), nullable=True),
        sa.Column("certificate_mime_type", sa.String(length=128), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("admin_remarks", sa.Text(), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reviewed_by", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["student_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["reviewed_by"], ["users.id"], ondelete="SET NULL"),
    )
    op.create_index("idx_medical_leaves_student", "medical_leaves", ["student_id"])
    op.create_index("idx_medical_leaves_status", "medical_leaves", ["status"])
    op.create_index("idx_medical_leaves_dates", "medical_leaves", ["start_date", "end_date"])
    
    # Update attendance_records.status to support "medical_leave" (12 chars) - extend from String(10) to String(20)
    with op.batch_alter_table("attendance_records") as batch_op:
        batch_op.alter_column(
            "status",
            type_=sa.String(length=20),
            existing_type=sa.String(length=10),
            existing_nullable=False,
        )


def downgrade() -> None:
    op.drop_index("idx_medical_leaves_dates", table_name="medical_leaves")
    op.drop_index("idx_medical_leaves_status", table_name="medical_leaves")
    op.drop_index("idx_medical_leaves_student", table_name="medical_leaves")
    op.drop_table("medical_leaves")
    # Revert attendance_records.status back to String(10)
    with op.batch_alter_table("attendance_records") as batch_op:
        batch_op.alter_column(
            "status",
            type_=sa.String(length=10),
            existing_type=sa.String(length=20),
            existing_nullable=False,
        )