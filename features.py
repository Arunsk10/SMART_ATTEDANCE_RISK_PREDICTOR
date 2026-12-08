"""Feature engineering for attendance risk prediction.

Pure functions (no database access): they turn a chronological list of
per-session statuses into a :class:`RiskFeatures` snapshot. Deterministic and
unit-testable by design.
"""

import hashlib
import json
from dataclasses import asdict, dataclass
from typing import Literal

from app.core.attendance_status import NON_COUNTED_ATTENDANCE_STATUSES

RECENT_WINDOW = 5
TREND_MIN_SESSIONS = 4
TREND_DELTA_PTS = 5.0

TrendDirection = Literal["improving", "stable", "decreasing", "insufficient"]


@dataclass(frozen=True)
class RiskFeatures:
    total: int = 0
    present: int = 0
    absent: int = 0
    percentage: float = 0.0
    min_pct: float = 75.0
    recent_total: int = 0
    recent_absent: int = 0
    recent_rate: float = 0.0  # present rate over the recent window, 0..100
    consecutive_absences: int = 0  # trailing absent streak (newest end)
    trend: TrendDirection = "insufficient"
    gap: float = 0.0  # max(0, min_pct - percentage)


def _rate(present: int, total: int) -> float:
    return round(present / total * 100, 2) if total else 0.0


def build_features(statuses: list[str | None], min_pct: float = 75.0) -> RiskFeatures:
    """Build features from oldest → newest session statuses.

    ``None`` (no record for the session) counts as not-present, consistent with
    ``AttendanceService.student_subject_summaries`` where
    ``absent = total - present``. Approved medical leave and excused statuses
    are kept out of the denominator entirely. Rejected medical leave remains
    countable as an absence while retaining its distinct status elsewhere.
    """
    countable_statuses = [
        status for status in statuses if status not in NON_COUNTED_ATTENDANCE_STATUSES
    ]
    present_flags = [s == "present" for s in countable_statuses]
    total = len(present_flags)
    present = sum(present_flags)
    absent = total - present
    percentage = _rate(present, total)

    window = present_flags[-RECENT_WINDOW:]
    recent_total = len(window)
    recent_present = sum(window)
    recent_absent = recent_total - recent_present

    streak = 0
    for flag in reversed(present_flags):
        if flag:
            break
        streak += 1

    trend: TrendDirection = "insufficient"
    if total >= TREND_MIN_SESSIONS:
        half = total // 2
        first_rate = _rate(sum(present_flags[:half]), half)
        second_rate = _rate(sum(present_flags[half:]), total - half)
        delta = second_rate - first_rate
        if delta > TREND_DELTA_PTS:
            trend = "improving"
        elif delta < -TREND_DELTA_PTS:
            trend = "decreasing"
        else:
            trend = "stable"

    return RiskFeatures(
        total=total,
        present=present,
        absent=absent,
        percentage=percentage,
        min_pct=round(float(min_pct), 2),
        recent_total=recent_total,
        recent_absent=recent_absent,
        recent_rate=_rate(recent_present, recent_total),
        consecutive_absences=streak,
        trend=trend,
        gap=round(max(0.0, float(min_pct) - percentage), 2),
    )


def feature_hash(features: RiskFeatures) -> str:
    """Stable hash of a feature snapshot; used to skip redundant re-stores."""
    canonical = json.dumps(asdict(features), sort_keys=True)
    return hashlib.sha256(canonical.encode()).hexdigest()
