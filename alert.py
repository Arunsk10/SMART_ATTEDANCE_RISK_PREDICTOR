from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, uuid_str


class Alert(Base, TimestampMixin):
    """Stored early-warning alerts for students.

    Only WARNING and CRITICAL warnings are persisted (INFO is computed live
    and never stored). ``dedupe_key`` identifies one distinct warning
    occurrence so regeneration never creates duplicates; when the underlying
    situation changes, the old row is marked ``resolved`` and a new ``active``
    row is created.
    """

    __tablename__ = "alerts"
    __table_args__ = (
        Index("idx_alerts_student", "student_id"),
        Index("idx_alerts_student_status", "student_id", "status"),
        Index("idx_alerts_student_unread", "student_id", "is_read"),
        Index("idx_alerts_dedupe", "student_id", "dedupe_key"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    student_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    subject_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=True
    )
    scope: Mapped[str] = mapped_column(String(20), nullable=False, default="subject")
    level: Mapped[str] = mapped_column(String(10), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    target_pct: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False, default=75.00)
    required_classes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    category: Mapped[str] = mapped_column(
        String(20), nullable=False, default="shortage"
    )
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    read_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    dedupe_key: Mapped[str] = mapped_column(String(128), nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    @staticmethod
    def make_dedupe_key(
        scope: str, subject_id: str | None, level: str, required: int | None, target: float
    ) -> str:
        return f"{scope}:{subject_id or '-'}:{level}:{required if required is not None else 'x'}:{target:.2f}"
