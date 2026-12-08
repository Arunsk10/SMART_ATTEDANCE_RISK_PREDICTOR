from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, uuid_str


class Recommendation(Base, TimestampMixin):
    """Stored personalized attendance recommendations (history).

    Each row is one advice item produced by the rule engine
    (``app/services/recommendation_engine.py``) from verified attendance,
    risk and shortage data. ``trace`` holds the exact numbers the message was
    built from, so every recommendation stays auditable. ``input_hash``
    identifies one distinct input snapshot: regeneration with unchanged inputs
    reuses the active row instead of duplicating it, while changed inputs
    supersede stale rows. An LLM may only ever rephrase ``message`` (see
    ``app/services/llm.py``); numbers always come from ``trace``.
    """

    __tablename__ = "recommendations"
    __table_args__ = (
        Index("idx_recommendations_student", "student_id"),
        Index("idx_recommendations_student_status", "student_id", "status"),
        Index("idx_recommendations_input", "student_id", "input_hash"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    student_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    subject_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=True
    )
    scope: Mapped[str] = mapped_column(String(20), nullable=False, default="subject")
    priority: Mapped[str] = mapped_column(String(10), nullable=False, default="low")
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    reasoning: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    trace: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    input_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    source: Mapped[str] = mapped_column(String(20), nullable=False, default="rules")
    model_version: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    superseded_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
