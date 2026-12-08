from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.middleware.auth import require_roles
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.auth import ApiResponse
from app.schemas.recommendations import RecommendationOverviewOut
from app.services.recommendation_service import RecommendationService

router = APIRouter(tags=["Recommendations"])

STUDENT = require_roles(UserRole.STUDENT)
FACULTY = require_roles(UserRole.FACULTY)


@router.get(
    "/student/recommendations",
    response_model=ApiResponse[RecommendationOverviewOut],
    summary="Get personalized attendance recommendations",
)
async def student_recommendations(
    target_pct: float | None = Query(default=None),
    subject_id: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    student: User = Depends(STUDENT),
) -> dict:
    """Prioritized, data-grounded advice built from the student's risk and
    shortage analysis. Regenerating with unchanged data reuses stored rows."""
    overview = await RecommendationService.compute_student_recommendations(
        db, student.id, target_pct=target_pct, subject_id=subject_id
    )
    return {"success": True, "data": overview}


@router.get(
    "/faculty/recommendations/students/{student_id}",
    response_model=ApiResponse[RecommendationOverviewOut],
    summary="Get a student's recommendations (faculty view)",
)
async def faculty_student_recommendations(
    student_id: str,
    subject_id: str = Query(...),
    class_section_id: str = Query(...),
    db: AsyncSession = Depends(get_db),
    faculty: User = Depends(FACULTY),
) -> dict:
    """The same recommendations the student sees, for one student inside one
    of the faculty's own classes."""
    overview = await RecommendationService.compute_faculty_recommendation(
        db, faculty.id, student_id, subject_id, class_section_id
    )
    return {"success": True, "data": overview}
