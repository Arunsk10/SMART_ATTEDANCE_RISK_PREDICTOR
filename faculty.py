from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.middleware.auth import require_roles
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.auth import ApiResponse
from app.schemas.faculty import FacultyClassOverviewOut, FacultyStudentDetailOut
from app.services.faculty_analytics import FacultyAnalyticsService

router = APIRouter(tags=["Faculty Analytics"])

FACULTY = require_roles(UserRole.FACULTY)


@router.get(
    "/faculty/analytics/overview",
    response_model=ApiResponse[FacultyClassOverviewOut],
    summary="Get class analytics overview",
)
async def faculty_class_overview(
    subject_id: str = Query(...),
    class_section_id: str = Query(...),
    db: AsyncSession = Depends(get_db),
    faculty: User = Depends(FACULTY),
) -> dict:
    """Class totals, risk distribution, per-date trend and per-student rows.

    Only the faculty's own subject/class combinations are visible.
    Read-only: no predictions or alerts are written.
    """
    overview = await FacultyAnalyticsService.class_overview(
        db, faculty, subject_id, class_section_id
    )
    return {"success": True, "data": overview}


@router.get(
    "/faculty/students/{student_id}",
    response_model=ApiResponse[FacultyStudentDetailOut],
    summary="Get one student's detail inside a class",
)
async def faculty_student_detail(
    student_id: str,
    subject_id: str = Query(...),
    class_section_id: str = Query(...),
    db: AsyncSession = Depends(get_db),
    faculty: User = Depends(FACULTY),
) -> dict:
    """History, trend, risk, shortage and active alerts for one student."""
    detail = await FacultyAnalyticsService.student_detail(
        db, faculty, student_id, subject_id, class_section_id
    )
    return {"success": True, "data": detail}
