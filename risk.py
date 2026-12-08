from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.middleware.auth import require_roles
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.auth import ApiResponse
from app.schemas.risk import StudentRiskOverviewOut, SubjectRiskOut
from app.services.risk_service import RiskService

router = APIRouter(tags=["Risk"])

STUDENT = require_roles(UserRole.STUDENT)


@router.get(
    "/student/risk/overview",
    response_model=ApiResponse[StudentRiskOverviewOut],
    summary="Get attendance risk overview",
)
async def student_risk_overview(
    db: AsyncSession = Depends(get_db),
    student: User = Depends(STUDENT),
) -> dict:
    """Overall + per-subject risk from the baseline model.

    Predictions are computed deterministically from current attendance data
    and persisted; unchanged inputs reuse the stored prediction.
    """
    overview = await RiskService.compute_student_risk(db, student.id)
    return {"success": True, "data": overview}


@router.get(
    "/student/risk/subjects/{subject_id}",
    response_model=ApiResponse[SubjectRiskOut],
    summary="Get attendance risk for one subject",
)
async def student_subject_risk(
    subject_id: str,
    db: AsyncSession = Depends(get_db),
    student: User = Depends(STUDENT),
) -> dict:
    """Risk, score breakdown and explanations for a single subject."""
    entry = await RiskService.compute_subject_risk(db, student.id, subject_id)
    return {"success": True, "data": entry}
