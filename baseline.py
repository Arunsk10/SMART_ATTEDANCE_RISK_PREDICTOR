"""Transparent rule-based baseline risk model.

This is **not** a trained ML model: it is a deterministic, fully explainable
heuristic that converts attendance features into a 0–100 risk score. Every
point is attributed to a named feature so the UI can answer "why am I high
risk?".

Score composition (max 100 points):
    current attendance gap .... 40
    recent absences (last 5) ... 25
    consecutive absences ....... 20
    trend ...................... 15

Categories: LOW < 35, MEDIUM 35–64, HIGH >= 65.
"""

from app.ml.base import BaseRiskModel, RiskContribution, RiskResult
from app.ml.features import RiskFeatures

LOW_MAX = 35.0
HIGH_MIN = 65.0


def categorize(score: float) -> str:
    if score >= HIGH_MIN:
        return "high"
    if score >= LOW_MAX:
        return "medium"
    return "low"


class BaselineRiskModel(BaseRiskModel):
    """Deterministic baseline. ``predict`` is a pure function of ``features``."""

    model_version = "baseline-v1"

    def predict(self, features: RiskFeatures) -> RiskResult:
        if features.total == 0:
            return RiskResult(
                score=0.0,
                category="low",
                contributions=(
                    RiskContribution(
                        feature="history",
                        points=0.0,
                        detail="No marked sessions yet — nothing to assess.",
                    ),
                ),
            )

        contributions: list[RiskContribution] = []

        gap_pts = self._gap_points(features)
        contributions.append(
            RiskContribution(
                feature="current_attendance",
                points=gap_pts,
                detail=(
                    f"Attendance {features.percentage:.1f}% meets the "
                    f"{features.min_pct:.1f}% minimum."
                    if gap_pts == 0
                    else f"Attendance {features.percentage:.1f}% is "
                    f"{features.gap:.1f} pts below the {features.min_pct:.1f}% minimum."
                ),
            )
        )

        recent_pts = self._recent_points(features)
        contributions.append(
            RiskContribution(
                feature="recent_absences",
                points=recent_pts,
                detail=(
                    f"{features.recent_absent} absence(s) in the last "
                    f"{features.recent_total} class(es)."
                ),
            )
        )

        streak_pts = self._streak_points(features)
        contributions.append(
            RiskContribution(
                feature="absence_streak",
                points=streak_pts,
                detail=(
                    "No current absence streak."
                    if features.consecutive_absences == 0
                    else f"{features.consecutive_absences} consecutive absence(s) "
                    "at the most recent session(s)."
                ),
            )
        )

        trend_pts = self._trend_points(features)
        contributions.append(
            RiskContribution(
                feature="trend",
                points=trend_pts,
                detail={
                    "improving": "Attendance is improving over time.",
                    "stable": "Attendance is stable over time.",
                    "decreasing": "Attendance is decreasing over time.",
                    "insufficient": "Too few sessions to judge the trend.",
                }[features.trend],
            )
        )

        score = round(min(100.0, sum(c.points for c in contributions)), 2)
        contributions.sort(key=lambda c: c.points, reverse=True)
        return RiskResult(
            score=score,
            category=categorize(score),
            contributions=tuple(contributions),
        )

    @staticmethod
    def _gap_points(features: RiskFeatures) -> float:
        gap = features.gap
        if gap <= 0:
            return 0.0
        if gap <= 5:
            return 15.0
        if gap <= 10:
            return 25.0
        if gap <= 20:
            return 32.0
        return 40.0

    @staticmethod
    def _recent_points(features: RiskFeatures) -> float:
        absent = features.recent_absent
        if absent <= 0:
            return 0.0
        if absent == 1:
            return 8.0
        if absent == 2:
            return 16.0
        return 25.0

    @staticmethod
    def _streak_points(features: RiskFeatures) -> float:
        streak = features.consecutive_absences
        if streak <= 0:
            return 0.0
        if streak == 1:
            return 6.0
        if streak == 2:
            return 12.0
        return 20.0

    @staticmethod
    def _trend_points(features: RiskFeatures) -> float:
        return {"improving": 0.0, "stable": 5.0, "decreasing": 15.0, "insufficient": 5.0}[
            features.trend
        ]
