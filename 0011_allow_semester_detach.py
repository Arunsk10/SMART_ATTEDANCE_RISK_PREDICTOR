"""allow class sections to outlive a deleted semester

Revision ID: 0011
Revises: 0010
Create Date: 2026-11-18

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0011"
down_revision: Union[str, None] = "0010"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


FK_NAME = "class_sections_semester_id_fkey"


def upgrade() -> None:
    with op.batch_alter_table("class_sections") as batch_op:
        batch_op.alter_column(
            "semester_id",
            existing_type=sa.String(length=36),
            nullable=True,
        )
        batch_op.drop_constraint(FK_NAME, type_="foreignkey")
        batch_op.create_foreign_key(
            FK_NAME,
            "semesters",
            ["semester_id"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    # Orphaned sections cannot satisfy the old NOT NULL constraint.
    op.execute("DELETE FROM class_sections WHERE semester_id IS NULL")

    with op.batch_alter_table("class_sections") as batch_op:
        batch_op.drop_constraint(FK_NAME, type_="foreignkey")
        batch_op.create_foreign_key(
            FK_NAME,
            "semesters",
            ["semester_id"],
            ["id"],
            ondelete="RESTRICT",
        )
        batch_op.alter_column(
            "semester_id",
            existing_type=sa.String(length=36),
            nullable=False,
        )
