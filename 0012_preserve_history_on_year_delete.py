"""preserve historical rows when academic years/semesters are deleted

Revision ID: 0012
Revises: 0011
Create Date: 2026-11-18

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0012"
down_revision: Union[str, None] = "0011"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


CLASS_SECTION_YEAR_FK = "class_sections_academic_year_id_fkey"
ENROLLMENT_SEMESTER_FK = "enrollments_semester_id_fkey"
SESSION_SEMESTER_FK = "class_sessions_semester_id_fkey"


def _stamp_labels(table: str) -> None:
    op.execute(
        f"""
        UPDATE {table} AS historical
        SET semester_name = semester.name,
            academic_year_name = year.name
        FROM semesters AS semester
        JOIN academic_years AS year ON year.id = semester.academic_year_id
        WHERE historical.semester_id = semester.id
        """
    )


def upgrade() -> None:
    # Snapshot the labels before any reference column is detached.
    with op.batch_alter_table("enrollments") as batch_op:
        batch_op.add_column(sa.Column("academic_year_name", sa.String(length=50), nullable=True))
        batch_op.add_column(sa.Column("semester_name", sa.String(length=100), nullable=True))
    with op.batch_alter_table("class_sessions") as batch_op:
        batch_op.add_column(sa.Column("academic_year_name", sa.String(length=50), nullable=True))
        batch_op.add_column(sa.Column("semester_name", sa.String(length=100), nullable=True))

    _stamp_labels("enrollments")
    _stamp_labels("class_sessions")

    # Class sections may outlive their academic year.
    with op.batch_alter_table("class_sections") as batch_op:
        batch_op.alter_column(
            "academic_year_id",
            existing_type=sa.String(length=36),
            nullable=True,
        )
        batch_op.drop_constraint(CLASS_SECTION_YEAR_FK, type_="foreignkey")
        batch_op.create_foreign_key(
            CLASS_SECTION_YEAR_FK,
            "academic_years",
            ["academic_year_id"],
            ["id"],
            ondelete="SET NULL",
        )

    # Historical attendance/enrollment rows keep their IDs as plain values but
    # no longer block (or get removed by) deletion of the semester row.
    with op.batch_alter_table("enrollments") as batch_op:
        batch_op.alter_column(
            "semester_id",
            existing_type=sa.String(length=36),
            nullable=True,
        )
        batch_op.drop_constraint(ENROLLMENT_SEMESTER_FK, type_="foreignkey")
        batch_op.create_foreign_key(
            ENROLLMENT_SEMESTER_FK,
            "semesters",
            ["semester_id"],
            ["id"],
            ondelete="SET NULL",
        )

    with op.batch_alter_table("class_sessions") as batch_op:
        batch_op.alter_column(
            "semester_id",
            existing_type=sa.String(length=36),
            nullable=True,
        )
        batch_op.drop_constraint(SESSION_SEMESTER_FK, type_="foreignkey")
        batch_op.create_foreign_key(
            SESSION_SEMESTER_FK,
            "semesters",
            ["semester_id"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    # Detached class sections cannot satisfy the old NOT NULL constraint.
    op.execute("DELETE FROM class_sections WHERE academic_year_id IS NULL")

    with op.batch_alter_table("class_sections") as batch_op:
        batch_op.drop_constraint(CLASS_SECTION_YEAR_FK, type_="foreignkey")
        batch_op.create_foreign_key(
            CLASS_SECTION_YEAR_FK,
            "academic_years",
            ["academic_year_id"],
            ["id"],
            ondelete="RESTRICT",
        )
        batch_op.alter_column(
            "academic_year_id",
            existing_type=sa.String(length=36),
            nullable=False,
        )

    with op.batch_alter_table("enrollments") as batch_op:
        batch_op.drop_constraint(ENROLLMENT_SEMESTER_FK, type_="foreignkey")
        batch_op.create_foreign_key(
            ENROLLMENT_SEMESTER_FK,
            "semesters",
            ["semester_id"],
            ["id"],
            ondelete="CASCADE",
        )
        batch_op.drop_column("academic_year_name")
        batch_op.drop_column("semester_name")

    with op.batch_alter_table("class_sessions") as batch_op:
        batch_op.drop_constraint(SESSION_SEMESTER_FK, type_="foreignkey")
        batch_op.create_foreign_key(
            SESSION_SEMESTER_FK,
            "semesters",
            ["semester_id"],
            ["id"],
            ondelete="CASCADE",
        )
        batch_op.drop_column("academic_year_name")
        batch_op.drop_column("semester_name")
