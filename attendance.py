from datetime import date

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.middleware.auth import require_roles
from app.core.exceptions import ValidationError
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.academic import (
    ClassSessionDetailOut,
    ClassSessionOut,
    EditAttendanceRequest,
    MarkAttendanceRequest,
    RosterResponse,
    StudentAttendanceCalendarOut,
    StudentDashboardOut,
    StudentOverview,
    SubjectAttendanceHistoryItem,
    SubjectAttendanceSummary,
)
from app.schemas.auth import ApiResponse
from app.services.attendance_service import AttendanceService

router = APIRouter(tags=["Attendance"])

FACULTY = require_roles(UserRole.FACULTY)
FACULTY_ADMIN = require_roles(UserRole.FACULTY, UserRole.ADMIN)
STUDENT = require_roles(UserRole.STUDENT)


# ── Faculty ────────────────────────────────────────────────────────────────────


@router.get(
    "/faculty/assignments",
    response_model=ApiResponse[list[dict]],
    summary="List subjects/classes assigned to the faculty",
)
async def faculty_assignments(
    db: AsyncSession = Depends(get_db),
    faculty: User = Depends(FACULTY),
) -> dict:
    """List the subject/class combinations assigned to the current faculty."""
    assignments = await AttendanceService.faculty_assignments(db, faculty.id)
    return {"success": True, "data": assignments}


@router.get(
    "/faculty/active-classes",
    response_model=ApiResponse[list[dict]],
    summary="List active classes assigned to the faculty",
)
async def faculty_active_classes(
    db: AsyncSession = Depends(get_db),
    faculty: User = Depends(FACULTY),
) -> dict:
    """List subject/class combinations assigned to the current faculty in the
    active semester. Returns an empty list when there are none."""
    assignments = await AttendanceService.faculty_active_classes(db, faculty.id)
    return {"success": True, "data": assignments}


@router.get(
    "/faculty/semesters",
    response_model=ApiResponse[list[dict]],
    summary="View assigned/current semester information",
)
async def faculty_semesters(
    db: AsyncSession = Depends(get_db),
    faculty: User = Depends(FACULTY),
) -> dict:
    """Read-only semester information for the current faculty."""
    semesters = await AttendanceService.faculty_semesters(db, faculty.id)
    return {"success": True, "data": semesters}


@router.get(
    "/faculty/attendance/roster",
    response_model=ApiResponse[RosterResponse],
    summary="Get enrolled students for marking attendance",
)
async def attendance_roster(
    subject_id: str = Query(...),
    class_section_id: str = Query(...),
    session_date: date | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    faculty: User = Depends(FACULTY),
) -> dict:
    """Return the enrolled student roster for a subject/class, optionally for a date."""
    roster = await AttendanceService.get_roster(
        db, faculty, subject_id, class_section_id, session_date
    )
    return {"success": True, "data": roster}


@router.post(
    "/faculty/attendance",
    response_model=ApiResponse[ClassSessionDetailOut],
    status_code=status.HTTP_201_CREATED,
    summary="Mark attendance for a class session",
)
async def mark_attendance(
    payload: MarkAttendanceRequest,
    db: AsyncSession = Depends(get_db),
    faculty: User = Depends(FACULTY),
) -> dict:
    """Create a class session and mark attendance for all enrolled students."""
    detail = await AttendanceService.mark_attendance(
        db,
        faculty,
        payload.subject_id,
        payload.class_section_id,
        payload.session_date,
        [r.model_dump() for r in payload.records],
        payload.notes,
    )
    return {
        "success": True,
        "data": detail,
        "message": "Attendance saved successfully",
    }


@router.get(
    "/faculty/attendance/sessions",
    response_model=ApiResponse[list[ClassSessionOut]],
    summary="List attendance sessions for the faculty",
)
async def list_sessions(
    subject_id: str | None = Query(default=None),
    class_section_id: str | None = Query(default=None),
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    faculty: User = Depends(FACULTY),
) -> dict:
    """List class sessions with attendance summaries for the current faculty."""
    items, total = await AttendanceService.list_sessions(
        db,
        faculty.id,
        subject_id=subject_id,
        class_section_id=class_section_id,
        from_date=from_date,
        to_date=to_date,
        page=page,
        per_page=per_page,
    )
    total_pages = (total + per_page - 1) // per_page if total else 0
    return {
        "success": True,
        "data": items,
        "meta": {"page": page, "per_page": per_page, "total": total, "total_pages": total_pages},
    }


@router.get(
    "/faculty/attendance/sessions/{session_id}",
    response_model=ApiResponse[ClassSessionDetailOut],
    summary="Get one attendance session with records",
)
async def get_session(
    session_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(FACULTY_ADMIN),
) -> dict:
    """Return a session with per-student records and edit-eligibility."""
    detail = await AttendanceService.get_session_detail(db, user, session_id)
    return {"success": True, "data": detail}


@router.put(
    "/faculty/attendance/sessions/{session_id}",
    response_model=ApiResponse[ClassSessionDetailOut],
    summary="Edit attendance within the allowed window",
)
async def edit_session(
    session_id: str,
    payload: EditAttendanceRequest,
    db: AsyncSession = Depends(get_db),
    faculty: User = Depends(FACULTY),
) -> dict:
    """Update student statuses for an existing session (within the edit window)."""
    detail = await AttendanceService.update_session(
        db,
        faculty,
        session_id,
        [r.model_dump() for r in payload.records],
        payload.notes,
    )
    return {"success": True, "data": detail, "message": "Attendance updated successfully"}


# ── Student ────────────────────────────────────────────────────────────────────


@router.get(
    "/student/attendance/overview",
    response_model=ApiResponse[dict],
    summary="Get overall attendance summary",
)
async def student_overview(
    db: AsyncSession = Depends(get_db),
    student: User = Depends(STUDENT),
) -> dict:
    """Overall attendance across subjects plus per-subject breakdown."""
    summaries = await AttendanceService.student_subject_summaries(db, student.id)
    total_classes = sum(s["total_classes"] for s in summaries)
    present = sum(s["present"] for s in summaries)
    overall = StudentOverview(
        total_classes=total_classes,
        present=present,
        absent=total_classes - present,
        percentage=round(present / total_classes * 100, 2) if total_classes else 0.0,
    )
    return {"success": True, "data": {"overall": overall.model_dump(), "subjects": summaries}}


@router.get(
    "/student/attendance/calendar",
    response_model=ApiResponse[StudentAttendanceCalendarOut],
    summary="Get the current student's attendance calendar",
)
async def student_attendance_calendar(
    from_date: date = Query(..., description="Inclusive start date (YYYY-MM-DD)"),
    to_date: date = Query(..., description="Inclusive end date (YYYY-MM-DD)"),
    db: AsyncSession = Depends(get_db),
    student: User = Depends(STUDENT),
) -> dict:
    """Date-wise, subject-wise records for the authenticated student only."""
    if (to_date - from_date).days > 366:
        raise ValidationError("Calendar range cannot exceed 366 days")
    payload = await AttendanceService.student_attendance_calendar(
        db, student.id, from_date, to_date
    )
    return {"success": True, "data": payload}


@router.get(
    "/student/attendance/dashboard",
    response_model=ApiResponse[StudentDashboardOut],
    summary="Get student dashboard analytics",
)
async def student_dashboard(
    db: AsyncSession = Depends(get_db),
    student: User = Depends(STUDENT),
) -> dict:
    """Overall stats, per-subject breakdown, recent history, cumulative
    trend, weekly/monthly buckets and needs-attention list in one payload."""
    dashboard = await AttendanceService.student_dashboard(db, student.id)
    return {"success": True, "data": dashboard}


@router.get(
    "/student/subjects",
    response_model=ApiResponse[list[SubjectAttendanceSummary]],
    summary="List enrolled subjects with attendance summaries",
)
async def student_subjects(
    db: AsyncSession = Depends(get_db),
    student: User = Depends(STUDENT),
) -> dict:
    """Subjects the student is enrolled in, with attendance percentages."""
    summaries = await AttendanceService.student_subject_summaries(db, student.id)
    return {"success": True, "data": summaries}


@router.get(
    "/student/subjects/{subject_id}/attendance",
    response_model=ApiResponse[list[SubjectAttendanceHistoryItem]],
    summary="View present/absent history for one subject",
)
async def student_subject_history(
    subject_id: str,
    db: AsyncSession = Depends(get_db),
    student: User = Depends(STUDENT),
) -> dict:
    """Per-session attendance history for a subject the student is enrolled in."""
    history = await AttendanceService.student_subject_history(db, student.id, subject_id)
    return {"success": True, "data": history}