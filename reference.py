from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.middleware.auth import require_roles
from app.core.exceptions import ConflictError
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.academic import (
    AcademicYearCreate,
    AcademicYearOut,
    AcademicYearUpdate,
    AssignmentCreate,
    AssignmentOut,
    ClassSectionCreate,
    ClassSectionOut,
    ClassSectionUpdate,
    DepartmentCreate,
    DepartmentOut,
    DepartmentUpdate,
    EnrollmentCreate,
    EnrollmentOut,
    SemesterCreate,
    SemesterOut,
    SemesterUpdate,
    SubjectCreate,
    SubjectOut,
    SubjectUpdate,
)
from app.schemas.auth import ApiResponse
from app.services.reference_service import ReferenceService

router = APIRouter(prefix="/admin", tags=["Reference Data"])
ADMIN = require_roles(UserRole.ADMIN)


async def _commit(db: AsyncSession):
    await db.commit()


@router.get(
    "/summary",
    response_model=ApiResponse[dict],
    summary="Reference data counts",
)
async def ref_summary(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    counts = await ReferenceService.summary_counts(db)
    return {"success": True, "data": counts}


# ── Departments ────────────────────────────────────────────────────────────────


@router.get("/departments", response_model=ApiResponse[list[DepartmentOut]])
async def list_departments(
    include_inactive: bool = Query(default=True),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    departments = await ReferenceService.list_departments(
        db, include_inactive=include_inactive
    )
    return {
        "success": True,
        "data": [DepartmentOut.from_model(d) for d in departments],
    }


@router.post(
    "/departments",
    response_model=ApiResponse[DepartmentOut],
    status_code=status.HTTP_201_CREATED,
)
async def create_department(
    payload: DepartmentCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    department = await ReferenceService.create_department(db, payload)
    await _commit(db)
    return {"success": True, "data": DepartmentOut.from_model(department), "message": "Department created"}


@router.put("/departments/{department_id}", response_model=ApiResponse[DepartmentOut])
async def update_department(
    department_id: str,
    payload: DepartmentUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    department = await ReferenceService.update_department(db, department_id, payload)
    await _commit(db)
    return {"success": True, "data": DepartmentOut.from_model(department), "message": "Department updated"}


@router.delete("/departments/{department_id}")
async def delete_department(
    department_id: str,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    await ReferenceService.delete_department(db, department_id)
    await _commit(db)
    return {"success": True, "data": None, "message": "Department deleted"}


# ── Academic years ─────────────────────────────────────────────────────────────


@router.get("/academic-years", response_model=ApiResponse[list[AcademicYearOut]])
async def list_academic_years(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    from sqlalchemy import select

    from app.models.academic import AcademicYear

    result = await db.execute(select(AcademicYear).order_by(AcademicYear.start_date.desc()))
    years = list(result.scalars().all())
    return {
        "success": True,
        "data": [AcademicYearOut.model_validate(y).model_dump() for y in years],
    }


@router.post(
    "/academic-years",
    response_model=ApiResponse[AcademicYearOut],
    status_code=status.HTTP_201_CREATED,
)
async def create_academic_year(
    payload: AcademicYearCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    year = await ReferenceService.create_academic_year(db, payload)
    await _commit(db)
    return {"success": True, "data": AcademicYearOut.model_validate(year).model_dump(), "message": "Academic year created"}


@router.put("/academic-years/{year_id}", response_model=ApiResponse[AcademicYearOut])
async def update_academic_year(
    year_id: str,
    payload: AcademicYearUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    year = await ReferenceService.update_academic_year(db, year_id, payload)
    await _commit(db)
    return {"success": True, "data": AcademicYearOut.model_validate(year).model_dump(), "message": "Academic year updated"}


@router.delete("/academic-years/{year_id}")
async def delete_academic_year(
    year_id: str,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    await ReferenceService.delete_academic_year(db, year_id)
    await _commit(db)
    return {"success": True, "data": None, "message": "Academic year deleted"}


# ── Semesters ──────────────────────────────────────────────────────────────────


@router.get("/semesters", response_model=ApiResponse[list[SemesterOut]])
async def list_semesters(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    from sqlalchemy import select

    from app.models.academic import Semester

    result = await db.execute(select(Semester).order_by(Semester.start_date.desc()))
    semesters = list(result.scalars().all())
    return {
        "success": True,
        "data": [SemesterOut.model_validate(s).model_dump() for s in semesters],
    }


@router.post(
    "/semesters",
    response_model=ApiResponse[SemesterOut],
    status_code=status.HTTP_201_CREATED,
)
async def create_semester(
    payload: SemesterCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    semester = await ReferenceService.create_semester(db, payload)
    await _commit(db)
    return {"success": True, "data": SemesterOut.model_validate(semester).model_dump(), "message": "Semester created"}


@router.put("/semesters/{semester_id}", response_model=ApiResponse[SemesterOut])
async def update_semester(
    semester_id: str,
    payload: SemesterUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    semester = await ReferenceService.update_semester(db, semester_id, payload)
    await _commit(db)
    return {"success": True, "data": SemesterOut.model_validate(semester).model_dump(), "message": "Semester updated"}


@router.delete("/semesters/{semester_id}")
async def delete_semester(
    semester_id: str,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    await ReferenceService.delete_semester(db, semester_id)
    await _commit(db)
    return {"success": True, "data": None, "message": "Semester deleted"}


@router.patch("/semesters/{semester_id}/set-current", response_model=ApiResponse[SemesterOut])
async def set_current_semester(
    semester_id: str,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    semester = await ReferenceService.set_current_semester(db, semester_id)
    await _commit(db)
    return {"success": True, "data": SemesterOut.model_validate(semester).model_dump(), "message": "Current semester set"}


# ── Subjects ───────────────────────────────────────────────────────────────────


@router.get("/subjects", response_model=ApiResponse[list[SubjectOut]])
async def list_subjects(
    department_id: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    from sqlalchemy import select

    from app.models.academic import Subject

    query = select(Subject)
    if department_id:
        query = query.where(Subject.department_id == department_id)
    result = await db.execute(query.order_by(Subject.name))
    subjects = list(result.scalars().all())
    return {
        "success": True,
        "data": [SubjectOut.model_validate(s).model_dump() for s in subjects],
    }


@router.post(
    "/subjects",
    response_model=ApiResponse[SubjectOut],
    status_code=status.HTTP_201_CREATED,
)
async def create_subject(
    payload: SubjectCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    subject = await ReferenceService.create_subject(db, payload)
    await _commit(db)
    return {"success": True, "data": SubjectOut.model_validate(subject).model_dump(), "message": "Subject created"}


@router.put("/subjects/{subject_id}", response_model=ApiResponse[SubjectOut])
async def update_subject(
    subject_id: str,
    payload: SubjectUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    subject = await ReferenceService.update_subject(db, subject_id, payload)
    await _commit(db)
    return {"success": True, "data": SubjectOut.model_validate(subject).model_dump(), "message": "Subject updated"}


@router.delete("/subjects/{subject_id}")
async def delete_subject(
    subject_id: str,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    await ReferenceService.delete_subject(db, subject_id)
    await _commit(db)
    return {"success": True, "data": None, "message": "Subject deleted"}


# ── Class sections ─────────────────────────────────────────────────────────────


@router.get("/class-sections", response_model=ApiResponse[list[ClassSectionOut]])
async def list_class_sections(
    department_id: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    sections = await ReferenceService.list_class_sections(db, department_id=department_id)
    return {
        "success": True,
        "data": [ClassSectionOut.model_validate(s).model_dump() for s in sections],
    }


@router.post(
    "/class-sections",
    response_model=ApiResponse[ClassSectionOut],
    status_code=status.HTTP_201_CREATED,
)
async def create_class_section(
    payload: ClassSectionCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    section = await ReferenceService.create_class_section(db, payload)
    await _commit(db)
    return {"success": True, "data": ClassSectionOut.model_validate(section).model_dump(), "message": "Class created"}


@router.put("/class-sections/{section_id}", response_model=ApiResponse[ClassSectionOut])
async def update_class_section(
    section_id: str,
    payload: ClassSectionUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    section = await ReferenceService.update_class_section(db, section_id, payload)
    await _commit(db)
    return {"success": True, "data": ClassSectionOut.model_validate(section).model_dump(), "message": "Class updated"}


@router.delete("/class-sections/{section_id}")
async def delete_class_section(
    section_id: str,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    await ReferenceService.delete_class_section(db, section_id)
    await _commit(db)
    return {"success": True, "data": None, "message": "Class deleted"}


# ── Enrollments ────────────────────────────────────────────────────────────────


@router.get("/enrollments", response_model=ApiResponse[list[dict]])
async def list_enrollments(
    class_section_id: str | None = Query(default=None),
    department_id: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    enrollments = await ReferenceService.list_enrollments(
        db, class_section_id=class_section_id, department_id=department_id
    )
    return {"success": True, "data": enrollments}


@router.post(
    "/enrollments",
    response_model=ApiResponse[EnrollmentOut],
    status_code=status.HTTP_201_CREATED,
)
async def enroll_student(
    payload: EnrollmentCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    enrollment = await ReferenceService.enroll_student(db, payload)
    await _commit(db)
    return {
        "success": True,
        "data": EnrollmentOut.model_validate(enrollment).model_dump(),
        "message": "Student enrolled",
    }


@router.patch("/enrollments/{enrollment_id}/drop", response_model=ApiResponse[EnrollmentOut])
async def drop_enrollment(
    enrollment_id: str,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    enrollment = await ReferenceService.drop_enrollment(db, enrollment_id)
    await _commit(db)
    return {"success": True, "data": EnrollmentOut.model_validate(enrollment).model_dump(), "message": "Enrollment dropped"}


@router.delete("/enrollments/{enrollment_id}")
async def remove_enrollment(
    enrollment_id: str,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    await ReferenceService.remove_enrollment(db, enrollment_id)
    await _commit(db)
    return {"success": True, "data": None, "message": "Student unenrolled"}


# ── Assignments ────────────────────────────────────────────────────────────────


@router.get("/assignments", response_model=ApiResponse[list[dict]])
async def list_assignments(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    assignments = await ReferenceService.list_assignments(db)
    return {"success": True, "data": assignments}


@router.post(
    "/assignments",
    response_model=ApiResponse[AssignmentOut],
    status_code=status.HTTP_201_CREATED,
)
async def create_assignment(
    payload: AssignmentCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    assignment = await ReferenceService.create_assignment(db, payload)
    await _commit(db)
    return {
        "success": True,
        "data": AssignmentOut.model_validate(assignment).model_dump(),
        "message": "Faculty assigned",
    }


@router.delete("/assignments/{assignment_id}")
async def delete_assignment(
    assignment_id: str,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(ADMIN),
) -> dict:
    await ReferenceService.delete_assignment(db, assignment_id)
    await _commit(db)
    return {"success": True, "data": None, "message": "Assignment removed"}