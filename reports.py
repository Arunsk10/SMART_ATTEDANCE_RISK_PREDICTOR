from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.middleware.auth import require_roles
from app.core.exceptions import ValidationError
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.auth import ApiResponse
from app.services.report_service import (
    ReportService,
    to_csv_response,
)

router = APIRouter(tags=["Reports"])

ADMIN = require_roles(UserRole.ADMIN)
STUDENT = require_roles(UserRole.STUDENT)
FACULTY = require_roles(UserRole.FACULTY)

FORMATS = ("json", "csv")
DOWNLOAD_FORMATS = ("csv", "pdf")


def _check_format(format: str) -> str:
    value = (format or "json").lower()
    if value not in FORMATS:
        raise ValidationError("format must be 'json' or 'csv'")
    return value


def _check_download_format(format: str) -> str:
    value = (format or "csv").lower()
    if value not in DOWNLOAD_FORMATS:
        raise ValidationError("format must be 'csv' or 'pdf'")
    return value


async def _table(db, rows, columns, name: str, format: str):
    if _check_format(format) == "csv":
        return to_csv_response(rows, columns, f"{name}.csv")
    return {"success": True, "data": rows}


@router.get(
    "/admin/reports/overview",
    response_model=ApiResponse[dict],
    summary="Institution analytics overview",
)
async def reports_overview(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    """System counts, overall attendance and stored risk distribution."""
    return {"success": True, "data": await ReportService.institution_overview(db)}


@router.get("/admin/reports/students", summary="Per-student report")
async def reports_students(
    format: str = Query(default="json"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
):
    """One row per student: enrollment, attendance and latest risk."""
    rows, columns = await ReportService.students_report(db)
    return await _table(db, rows, columns, "students-report", format)


@router.get("/admin/reports/subjects", summary="Per-subject report")
async def reports_subjects(
    format: str = Query(default="json"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
):
    """One row per subject: sections, enrollment, sessions, average."""
    rows, columns = await ReportService.subjects_report(db)
    return await _table(db, rows, columns, "subjects-report", format)


@router.get("/admin/reports/classes", summary="Per-class report")
async def reports_classes(
    format: str = Query(default="json"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
):
    """One row per class section: enrollment, sessions, average."""
    rows, columns = await ReportService.classes_report(db)
    return await _table(db, rows, columns, "classes-report", format)


@router.get("/admin/reports/risk", summary="Risk report")
async def reports_risk(
    format: str = Query(default="json"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
):
    """Latest stored risk predictions across students and subjects."""
    rows, columns = await ReportService.risk_report(db)
    return await _table(db, rows, columns, "risk-report", format)


@router.get("/admin/reports/at-risk", summary="At-risk students report")
async def reports_at_risk(
    format: str = Query(default="json"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
):
    """Students carrying active attendance warnings."""
    rows, columns = await ReportService.at_risk_report(db)
    return await _table(db, rows, columns, "at-risk-report", format)


@router.get("/admin/alerts", response_model=ApiResponse[list[dict]], summary="List all alerts")
async def admin_alerts(
    level: str | None = Query(default=None, pattern="^(info|warning|critical)$"),
    status: str = Query(default="active", pattern="^(active|resolved)$"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    """Institution-wide alerts, newest first (admin only)."""
    from sqlalchemy import desc, select

    from app.models.academic import Subject
    from app.models.alert import Alert
    from app.models.user import User as UserModel

    query = (
        select(Alert, UserModel, Subject)
        .join(UserModel, UserModel.id == Alert.student_id)
        .outerjoin(Subject, Subject.id == Alert.subject_id)
        .where(Alert.status == status)
        .order_by(desc(Alert.created_at))
        .limit(500)
    )
    if level is not None:
        query = query.where(Alert.level == level)
    rows = []
    for alert, user, subject in (await db.execute(query)).all():
        rows.append(
            {
                "id": alert.id,
                "student": f"{user.first_name} {user.last_name}",
                "email": user.email,
                "subject_code": subject.code if subject else None,
                "subject_name": subject.name if subject else None,
                "scope": alert.scope,
                "level": alert.level,
                "title": alert.title,
                "message": alert.message,
                "target_pct": float(alert.target_pct),
                "required_classes": alert.required_classes,
                "status": alert.status,
                "created_at": alert.created_at.isoformat() if alert.created_at else None,
            }
        )
    return {"success": True, "data": rows}


@router.get("/admin/settings", response_model=ApiResponse[dict], summary="System settings")
async def admin_settings(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    """Non-sensitive system configuration plus data counts for the UI."""
    from app.config import settings

    counts = await ReportService.institution_overview(db)
    return {
        "success": True,
        "data": {
            "app_name": settings.APP_NAME,
            "app_version": settings.APP_VERSION,
            "app_env": settings.APP_ENV,
            "attendance_edit_window_days": settings.ATTENDANCE_EDIT_WINDOW_DAYS,
            "default_min_attendance_pct": settings.MIN_ATTENDANCE_PCT,
            "llm_enabled": settings.LLM_ENABLED,
            "docs_enabled": settings.APP_ENV != "production",
            "counts": {
                k: counts.get(k, 0)
                for k in (
                    "students", "faculty", "departments", "subjects",
                    "class_sections", "sessions_held",
                )
            },
        },
    }


@router.get("/student/reports/attendance", summary="Own attendance report")
async def student_own_report(
    format: str = Query(default="json"),
    db: AsyncSession = Depends(get_db),
    student: User = Depends(STUDENT),
):
    """The student's own summary, per-subject totals and session history."""
    report = await ReportService.student_own_report(db, student.id)
    if _check_format(format) == "csv":
        return to_csv_response(
            report["history"], ReportService.student_report_columns(), "my-attendance.csv"
        )
    return {"success": True, "data": report}


@router.get(
    "/student/reports/attendance/download",
    summary="Download own attendance report (CSV or PDF)",
)
async def student_attendance_download(
    format: str = Query(default="csv"),
    db: AsyncSession = Depends(get_db),
    student: User = Depends(STUDENT),
):
    """Download the student's own attendance summary as CSV or PDF."""
    value = _check_download_format(format)
    rows = await ReportService.attendance_report_rows(db, student_id=student.id)
    subtitle = (
        f"Student: {student.full_name} ({student.email}) | "
        f"Generated: {date.today().isoformat()} | Records: {len(rows)}"
    )
    return ReportService.attendance_report_response(
        rows,
        value,
        "student-attendance-report",
        "Student Attendance Report",
        subtitle,
    )


@router.get(
    "/faculty/reports/attendance/download",
    summary="Download attendance report for assigned classes (CSV or PDF)",
)
async def faculty_attendance_download(
    format: str = Query(default="csv"),
    subject_id: str | None = Query(default=None),
    class_section_id: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    faculty: User = Depends(FACULTY),
):
    """Download enrolled student attendance for the faculty's own classes."""
    value = _check_download_format(format)
    rows = await ReportService.attendance_report_rows(
        db,
        faculty_id=faculty.id,
        subject_id=subject_id,
        class_section_id=class_section_id,
    )
    subtitle = (
        f"Faculty: {faculty.full_name} ({faculty.email}) | "
        f"Generated: {date.today().isoformat()} | Records: {len(rows)}"
    )
    return ReportService.attendance_report_response(
        rows,
        value,
        "faculty-attendance-report",
        "Faculty Attendance Report",
        subtitle,
    )
