from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Index, JSON, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, uuid_str


class RiskPrediction(Base, TimestampMixin):
    """Append-only history of attendance risk predictions.

    Each row is the output of a risk model (see ``app/ml``) for one student,
    either overall (``subject_id`` is NULL, ``scope == "overall"``) or for one
    subject (``scope == "subject"``). Rows are never updated: a new prediction
    is stored only when the underlying features changed (see ``feature_hash``),
    so this table doubles as a risk-over-time history.
    """

    __tablename__ = "risk_predictions"
    __table_args__ = (
        Index("idx_risk_student", "student_id"),
        Index("idx_risk_student_subject", "student_id", "subject_id"),
        Index("idx_risk_computed", "student_id", "computed_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuid_str)
    student_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    subject_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("subjects.id", ondelete="CASCADE"), nullable=True
    )
    scope: Mapped[str] = mapped_column(String(20), nullable=False, default="overall")
    risk_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    risk_category: Mapped[str] = mapped_column(String(10), nullable=False, default="low")
    model_version: Mapped[str] = mapped_column(String(30), nullable=False)
    feature_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    features: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    explanations: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
