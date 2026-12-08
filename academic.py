from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, uuid_str


class Department(Base, TimestampMixin):
    __tablename__ = "departments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    code: Mapped[str] = mapped_column(String(10), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class AcademicYear(Base, TimestampMixin):
    __tablename__ = "academic_years"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    is_current: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class Semester(Base, TimestampMixin):
    __tablename__ = "semesters"
    __table_args__ = (
        UniqueConstraint("name", "academic_year_id", name="uq_semesters_name_year"),
        Index("idx_semesters_academic_year", "academic_year_id"),
        Index("idx_semesters_is_current", "is_current"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    academic_year_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("academic_years.id", ondelete="RESTRICT"), nullable=False
    )
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    is_current: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="upcoming", nullable=False)


class Subject(Base, TimestampMixin):
    __tablename__ = "subjects"
    __table_args__ = (
        Index("idx_subjects_department", "department_id"),
        Index("idx_subjects_code", "code"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    credits: Mapped[int] = mapped_column(default=3, nullable=False)
    department_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False
    )
    min_attendance_pct: Mapped[float] = mapped_column(
        Numeric(5, 2), default=75.00, nullable=False
    )


class ClassSection(Base, TimestampMixin):
    __tablename__ = "class_sections"
    __table_args__ = (
        UniqueConstraint("name", "semester_id", name="uq_class_sections_name_semester"),
        Index("idx_class_sections_semester", "semester_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    department_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False
    )
    academic_year_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("academic_years.id", ondelete="SET NULL"), nullable=True
    )
    semester_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("semesters.id", ondelete="SET NULL"), nullable=True
    )


class SubjectAssignment(Base, TimestampMixin):
    __tablename__ = "subject_assignments"
    __table_args__ = (
        UniqueConstraint(
            "subject_id",
            "class_section_id",
            "semester_id",
            "faculty_id",
            name="uq_subject_assignments_unique",
        ),
        Index("idx_assignments_faculty", "faculty_id"),
        Index("idx_assignments_subject", "subject_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    subject_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    class_section_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("class_sections.id", ondelete="CASCADE"), nullable=False
    )
    semester_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("semesters.id", ondelete="CASCADE"), nullable=False
    )
    faculty_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )


class Enrollment(Base, TimestampMixin):
    __tablename__ = "enrollments"
    __table_args__ = (
        UniqueConstraint(
            "student_id", "class_section_id", "semester_id", name="uq_enrollments_unique"
        ),
        Index("idx_enrollments_student", "student_id"),
        Index("idx_enrollments_class_section", "class_section_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    student_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    class_section_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("class_sections.id", ondelete="CASCADE"), nullable=False
    )
    semester_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("semesters.id", ondelete="SET NULL"), nullable=True
    )
    # Historical labels survive when the semester/year reference is detached.
    academic_year_name: Mapped[str | None] = mapped_column(String(50), nullable=True)
    semester_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)


class ClassSession(Base, TimestampMixin):
    __tablename__ = "class_sessions"
    __table_args__ = (
        UniqueConstraint(
            "subject_id", "class_section_id", "session_date", name="uq_class_sessions_unique"
        ),
        Index("idx_class_sessions_subject", "subject_id"),
        Index("idx_class_sessions_date", "session_date"),
        Index("idx_class_sessions_faculty", "faculty_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    subject_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    class_section_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("class_sections.id", ondelete="CASCADE"), nullable=False
    )
    semester_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("semesters.id", ondelete="SET NULL"), nullable=True
    )
    # Historical labels survive when the semester/year reference is detached.
    academic_year_name: Mapped[str | None] = mapped_column(String(50), nullable=True)
    semester_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    faculty_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    session_date: Mapped[date] = mapped_column(Date, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class AttendanceRecord(Base):
    __tablename__ = "attendance_records"
    __table_args__ = (
        UniqueConstraint(
            "class_session_id", "student_id", name="uq_attendance_records_unique"
        ),
        Index("idx_attendance_session", "class_session_id"),
        Index("idx_attendance_student", "student_id"),
        Index("idx_attendance_status", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    class_session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("class_sessions.id", ondelete="CASCADE"), nullable=False
    )
    student_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    # 32 chars accommodates "medical_leave_approved" / "medical_leave_rejected".
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="present")
    marked_by: Mapped[str] = mapped_column(String(36), nullable=False)
    marked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    edited_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
    edited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)