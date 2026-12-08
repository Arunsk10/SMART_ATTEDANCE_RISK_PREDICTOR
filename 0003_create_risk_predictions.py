"""create risk predictions table

Revision ID: 0003
Revises: 0002
Create Date: 2026-09-16

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "risk_predictions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("student_id", sa.String(length=36), nullable=False),
        sa.Column("subject_id", sa.String(length=36), nullable=True),
        sa.Column("scope", sa.String(length=20), nullable=False),
        sa.Column("risk_score", sa.Float(), nullable=False),
        sa.Column("risk_category", sa.String(length=10), nullable=False),
        sa.Column("model_version", sa.String(length=30), nullable=False),
        sa.Column("feature_hash", sa.String(length=64), nullable=False),
        sa.Column("features", sa.JSON(), nullable=False),
        sa.Column("explanations", sa.JSON(), nullable=False),
        sa.Column("computed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["student_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="CASCADE"),
    )
    op.create_index("idx_risk_student", "risk_predictions", ["student_id"])
    op.create_index("idx_risk_student_subject", "risk_predictions", ["student_id", "subject_id"])
    op.create_index("idx_risk_computed", "risk_predictions", ["student_id", "computed_at"])


def downgrade() -> None:
    op.drop_index("idx_risk_computed", table_name="risk_predictions")
    op.drop_index("idx_risk_student_subject", table_name="risk_predictions")
    op.drop_index("idx_risk_student", table_name="risk_predictions")
    op.drop_table("risk_predictions")
