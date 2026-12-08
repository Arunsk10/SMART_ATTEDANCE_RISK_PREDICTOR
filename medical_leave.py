from datetime import date, datetime
from enum import Enum as PyEnum

from sqlalchemy import Date, DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, uuid_str


class MedicalLeaveStatus(str, PyEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class MedicalLeave(Base, TimestampMixin):
    """Medical leave request with certificate management."""

    __tablename__ = "medical_leaves"
    __table_args__ = (
        Index("idx_medical_leaves_student", "student_id"),
        Index("idx_medical_leaves_status", "status"),
        Index("idx_medical_leaves_dates", "start_date", "end_date"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    student_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    certificate_file: Mapped[str | None] = mapped_column(String(512), nullable=True)
    certificate_filename: Mapped[str | None] = mapped_column(String(256), nullable=True)
    certificate_mime_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=MedicalLeaveStatus.PENDING.value
    )
    admin_remarks: Mapped[str | None] = mapped_column(Text, nullable=True)
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    reviewed_by: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    @property
    def days_count(self) -> int:
        """Number of calendar days in the leave period (inclusive)."""
        return (self.end_date - self.start_date).days + 1

    @property
    def is_pending(self) -> bool:
        return self.status == MedicalLeaveStatus.PENDING.value

    @property
    def is_approved(self) -> bool:
        return self.status == MedicalLeaveStatus.APPROVED.value

    @property
    def is_rejected(self) -> bool:
        return self.status == MedicalLeaveStatus.REJECTED.value