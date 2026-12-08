from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.middleware.auth import require_roles
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.alerts import (
    AlertOut,
    AtRiskStudentOut,
    MarkReadOut,
    ShortageOverviewOut,
    UnreadCountOut,
)
from app.schemas.auth import ApiResponse
from app.services.alert_service import AlertService

router = APIRouter(tags=["Alerts", "Shortage"])

STUDENT = require_roles(UserRole.STUDENT)
FACULTY = require_roles(UserRole.FACULTY)


@router.get(
    "/student/shortage",
    response_model=ApiResponse[ShortageOverviewOut],
    summary="Get shortage projections and warnings",
)
async def student_shortage(
    target_pct: float | None = Query(default=None),
    subject_id: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    student: User = Depends(STUDENT),
) -> dict:
    """Required future classes, what-if scenarios and live warnings.

    ``target_pct`` overrides every target (default: each subject's minimum,
    75% overall). Computing the overview also syncs stored alerts.
    """
    overview = await AlertService.compute_shortage_overview(
        db, student.id, target_pct=target_pct, subject_id=subject_id
    )
    return {"success": True, "data": overview}


@router.get(
    "/student/alerts/unread-count",
    response_model=ApiResponse[UnreadCountOut],
    summary="Count unread notifications for the current student",
)
async def student_alerts_unread_count(
    db: AsyncSession = Depends(get_db),
    student: User = Depends(STUDENT),
) -> dict:
    count = await AlertService.unread_count(db, student.id)
    return {"success": True, "data": {"count": count}}


@router.post(
    "/student/alerts/mark-read",
    response_model=ApiResponse[MarkReadOut],
    summary="Mark the current student's active notifications as read",
)
async def student_alerts_mark_read(
    db: AsyncSession = Depends(get_db),
    student: User = Depends(STUDENT),
) -> dict:
    marked = await AlertService.mark_all_read(db, student.id)
    return {"success": True, "data": {"marked": marked}}


@router.get(
    "/student/alerts",
    response_model=ApiResponse[list[AlertOut]],
    summary="List attendance alerts",
)
async def student_alerts(
    status: str = Query(default="active"),
    db: AsyncSession = Depends(get_db),
    student: User = Depends(STUDENT),
) -> dict:
    """Stored WARNING/CRITICAL alerts, newest first."""
    alerts = await AlertService.list_alerts(db, student.id, status=status)
    return {"success": True, "data": alerts}


@router.get(
    "/faculty/alerts/at-risk",
    response_model=ApiResponse[list[AtRiskStudentOut]],
    summary="List at-risk students in own classes",
)
async def faculty_at_risk(
    subject_id: str | None = Query(default=None),
    class_section_id: str | None = Query(default=None),
    level: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    faculty: User = Depends(FACULTY),
) -> dict:
    """Students in the faculty's own assignments, worst first.

    Only the faculty's own subject/class combinations are visible; requesting
    anything else is forbidden.
    """
    rows = await AlertService.faculty_at_risk(
        db,
        faculty,
        subject_id=subject_id,
        class_section_id=class_section_id,
        level=level,
    )
    return {"success": True, "data": rows}
