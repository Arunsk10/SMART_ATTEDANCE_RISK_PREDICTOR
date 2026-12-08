from fastapi import APIRouter

from app.api.v1 import (
    alerts,
    attendance,
    auth,
    faculty,
    medical_leave,
    recommendations,
    reference,
    reports,
    risk,
    users,
)

router = APIRouter(prefix="/api/v1")

router.include_router(auth.router)
router.include_router(users.router)
router.include_router(reference.router)
router.include_router(attendance.router)
router.include_router(risk.router)
router.include_router(alerts.router)
router.include_router(faculty.router)
router.include_router(medical_leave.router)
router.include_router(recommendations.router)
router.include_router(reports.router)