import os
from datetime import date
from typing import Optional

from fastapi import APIRouter, Body, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.middleware.auth import require_roles
from app.core.exceptions import ValidationError
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.auth import ApiResponse
from app.schemas.medical_leave import (
    MedicalLeaveDetailOut,
    MedicalLeaveListOut,
    MedicalLeaveOut,
)
from app.services.medical_leave_service import MedicalLeaveService

router = APIRouter(tags=["Medical Leave"])

STUDENT = require_roles(UserRole.STUDENT)
FACULTY_ADMIN = require_roles(UserRole.FACULTY, UserRole.ADMIN)


class RejectLeavePayload(BaseModel):
    admin_remarks: str = Field(..., min_length=1, max_length=2000, description="Reason for rejection")


# ── Student endpoints ──────────────────────────────────────────────────

@router.post(
    "/student/medical-leave",
    response_model=ApiResponse[MedicalLeaveOut],
    status_code=201,
    summary="Create a medical leave request with PDF certificate upload",
)
async def create_medical_leave(
    start_date: date = Form(..., description="Leave start date (YYYY-MM-DD)"),
    end_date: date = Form(..., description="Leave end date (YYYY-MM-DD)"),
    reason: Optional[str] = Form(None, max_length=1000, description="Reason for medical leave"),
    certificate: Optional[UploadFile] = File(None, description="Medical certificate (PDF only, max 10MB)"),
    db: AsyncSession = Depends(get_db),
    student: User = Depends(STUDENT),
) -> dict:
    """Submit a medical leave request along with an optional or required PDF certificate."""
    leave = await MedicalLeaveService.create_request(
        db=db,
        student_id=student.id,
        start_date=start_date,
        end_date=end_date,
        reason=reason,
        certificate=certificate,
    )
    return {
        "success": True,
        "data": leave,
        "message": "Medical leave request submitted successfully",
    }


@router.get(
    "/student/medical-leave",
    response_model=ApiResponse[list[MedicalLeaveListOut]],
    summary="List own medical leave requests",
)
async def list_my_medical_leaves(
    status: Optional[str] = Query(None, pattern="^(pending|approved|rejected)$"),
    db: AsyncSession = Depends(get_db),
    student: User = Depends(STUDENT),
) -> dict:
    """List all medical leave requests for the logged-in student."""
    leaves = await MedicalLeaveService.get_student_requests(db, student.id, status)
    return {"success": True, "data": leaves}


@router.get(
    "/student/medical-leave/{request_id}",
    response_model=ApiResponse[MedicalLeaveDetailOut],
    summary="Get own medical leave request details",
)
async def get_my_medical_leave(
    request_id: str,
    db: AsyncSession = Depends(get_db),
    student: User = Depends(STUDENT),
) -> dict:
    """Get detailed information about a specific medical leave request."""
    leave = await MedicalLeaveService.get_request_detail(db, request_id, student.id)
    return {"success": True, "data": leave}


@router.get(
    "/student/medical-leave/{request_id}/certificate",
    summary="View or download own medical certificate",
)
async def download_my_certificate(
    request_id: str,
    db: AsyncSession = Depends(get_db),
    student: User = Depends(STUDENT),
):
    """View or download the medical certificate PDF for own request."""
    cert_info = await MedicalLeaveService.get_certificate_info(db, request_id, student)
    if not os.path.exists(cert_info["file_path"]):
        raise HTTPException(status_code=404, detail="Certificate file not found on server")

    return FileResponse(
        path=cert_info["file_path"],
        filename=cert_info["filename"],
        media_type=cert_info["mime_type"],
    )


# ── Faculty/Admin endpoints ────────────────────────────────────────────

@router.get(
    "/faculty/medical-leave/pending",
    response_model=ApiResponse[list[MedicalLeaveDetailOut]],
    summary="List medical leave requests for faculty or admin",
)
async def list_faculty_medical_leaves(
    subject_id: Optional[str] = Query(None),
    class_section_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None, pattern="^(pending|approved|rejected)$"),
    db: AsyncSession = Depends(get_db),
    reviewer: User = Depends(FACULTY_ADMIN),
) -> dict:
    """List medical leave requests for faculty's assigned classes or all requests for admin."""
    if reviewer.role == UserRole.ADMIN.value:
        requests = await MedicalLeaveService.get_all_requests_for_admin(db, status)
    else:
        requests = await MedicalLeaveService.get_pending_requests_for_faculty(
            db, reviewer.id, subject_id, class_section_id, status
        )
    return {"success": True, "data": requests}


@router.get(
    "/faculty/medical-leave/{request_id}",
    response_model=ApiResponse[MedicalLeaveDetailOut],
    summary="Get medical leave request detail for review",
)
async def get_request_for_review(
    request_id: str,
    db: AsyncSession = Depends(get_db),
    reviewer: User = Depends(FACULTY_ADMIN),
) -> dict:
    """Get detailed view of a medical leave request for review."""
    request_detail = await MedicalLeaveService.get_request_for_review(db, request_id, reviewer)
    return {"success": True, "data": request_detail}


@router.post(
    "/faculty/medical-leave/{request_id}/approve",
    response_model=ApiResponse[MedicalLeaveDetailOut],
    summary="Approve a medical leave request",
)
async def approve_request(
    request_id: str,
    db: AsyncSession = Depends(get_db),
    reviewer: User = Depends(FACULTY_ADMIN),
) -> dict:
    """Approve a medical leave request (triggers attendance, risk, alerts, and recommendations recalculation)."""
    leave = await MedicalLeaveService.approve_request(db, request_id, reviewer)
    return {
        "success": True,
        "data": leave,
        "message": "Medical leave request approved successfully",
    }


@router.post(
    "/faculty/medical-leave/{request_id}/reject",
    response_model=ApiResponse[MedicalLeaveDetailOut],
    summary="Reject a medical leave request",
)
async def reject_request(
    request_id: str,
    payload: Optional[RejectLeavePayload] = None,
    admin_remarks: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    reviewer: User = Depends(FACULTY_ADMIN),
) -> dict:
    """Reject a medical leave request with mandatory remarks (accepts JSON or Form)."""
    remarks = None
    if payload and payload.admin_remarks:
        remarks = payload.admin_remarks
    elif admin_remarks:
        remarks = admin_remarks

    if not remarks or not remarks.strip():
        raise ValidationError("Rejection remarks are required")

    leave = await MedicalLeaveService.reject_request(db, request_id, reviewer, remarks)
    return {
        "success": True,
        "data": leave,
        "message": "Medical leave request rejected",
    }


@router.get(
    "/faculty/medical-leave/{request_id}/certificate",
    summary="View or download medical certificate for faculty/admin",
)
async def view_certificate(
    request_id: str,
    db: AsyncSession = Depends(get_db),
    reviewer: User = Depends(FACULTY_ADMIN),
):
    """View or download a medical certificate with authorization check."""
    cert_info = await MedicalLeaveService.get_certificate_info(db, request_id, reviewer)
    if not os.path.exists(cert_info["file_path"]):
        raise HTTPException(status_code=404, detail="Certificate file not found on server")

    return FileResponse(
        path=cert_info["file_path"],
        filename=cert_info["filename"],
        media_type=cert_info["mime_type"],
    )