from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.auth import ORMModel


class DepartmentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    code: str = Field(min_length=1, max_length=10)
    description: str | None = None
    is_active: bool = True


class DepartmentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    code: str | None = Field(default=None, min_length=1, max_length=10)
    description: str | None = None
    is_active: bool | None = None


class DepartmentOut(ORMModel):
    id: str
    name: str
    code: str
    description: str | None = None
    is_active: bool
    createdAt: datetime | None = None

    @classmethod
    def from_model(cls, obj) -> dict:
        return {
            "id": obj.id,
            "name": obj.name,
            "code": obj.code,
            "description": obj.description,
            "is_active": obj.is_active,
        }


class AcademicYearCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    start_date: date
    end_date: date
    is_current: bool = False


class AcademicYearUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool | None = None


class AcademicYearOut(ORMModel):
    id: str
    name: str
    start_date: date
    end_date: date
    is_current: bool


SemesterStatus = Literal["active", "upcoming", "completed"]


class SemesterCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    academic_year_id: str
    start_date: date
    end_date: date
    is_current: bool = False
    status: SemesterStatus | None = None


class SemesterUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    academic_year_id: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool | None = None
    status: SemesterStatus | None = None


class SemesterOut(ORMModel):
    id: str
    name: str
    academic_year_id: str
    start_date: date
    end_date: date
    is_current: bool
    status: str


class SubjectCreate(BaseModel):
    code: str = Field(min_length=1, max_length=20)
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    credits: int = Field(default=3, ge=1, le=20)
    department_id: str
    min_attendance_pct: float = Field(default=75.00, ge=0, le=100)


class SubjectUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=1, max_length=20)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    credits: int | None = Field(default=None, ge=1, le=20)
    department_id: str | None = None
    min_attendance_pct: float | None = Field(default=None, ge=0, le=100)


class SubjectOut(ORMModel):
    id: str
    code: str
    name: str
    description: str | None = None
    credits: int
    department_id: str
    min_attendance_pct: float


class ClassSectionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    department_id: str
    academic_year_id: str
    semester_id: str


class ClassSectionUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    department_id: str | None = None
    academic_year_id: str | None = None
    semester_id: str | None = None


class ClassSectionOut(ORMModel):
    id: str
    name: str
    department_id: str
    academic_year_id: str | None
    semester_id: str | None


class EnrollmentCreate(BaseModel):
    student_id: str
    class_section_id: str
    semester_id: str


class EnrollmentOut(ORMModel):
    id: str
    student_id: str
    class_section_id: str
    semester_id: str | None
    status: str


class AssignmentCreate(BaseModel):
    subject_id: str
    class_section_id: str
    semester_id: str
    faculty_id: str


class AssignmentOut(ORMModel):
    id: str
    subject_id: str
    class_section_id: str
    semester_id: str
    faculty_id: str


class AttendanceEntry(BaseModel):
    student_id: str
    status: str = Field(
        pattern=(
            "^(present|absent|excused|medical_leave|"
            "medical_leave_approved|medical_leave_rejected)$"
        )
    )


class MarkAttendanceRequest(BaseModel):
    subject_id: str
    class_section_id: str
    session_date: date
    notes: str | None = None
    records: list[AttendanceEntry] = Field(min_length=1)


class EditAttendanceRequest(BaseModel):
    records: list[AttendanceEntry] = Field(min_length=1)
    notes: str | None = None


class RosterStudent(ORMModel):
    student_id: str
    first_name: str
    last_name: str
    email: str
    admission: str | None = None


class RosterResponse(BaseModel):
    subject: dict
    class_section: dict
    semester: dict | None = None
    session_id: str | None = None
    already_marked: bool = False
    students: list[dict]


class AttendanceRecordOut(BaseModel):
    id: str
    class_session_id: str
    student_id: str
    status: str
    first_name: str | None = None
    last_name: str | None = None


class SessionSummary(BaseModel):
    total: int
    present: int
    absent: int
    percentage: float


class ClassSessionOut(BaseModel):
    id: str
    subject_id: str
    subject_code: str
    subject_name: str
    class_section_id: str
    class_section_name: str
    semester_id: str | None
    faculty_id: str
    session_date: date
    notes: str | None = None
    summary: SessionSummary


class ClassSessionDetailOut(BaseModel):
    id: str
    subject_id: str
    subject_code: str
    subject_name: str
    class_section_id: str
    class_section_name: str
    semester_id: str | None
    semester_name: str
    faculty_id: str
    session_date: date
    notes: str | None = None
    editable: bool
    summary: SessionSummary
    records: list[AttendanceRecordOut]


class SubjectAttendanceSummary(BaseModel):
    subject_id: str
    subject_code: str
    subject_name: str
    class_section_id: str
    class_section_name: str
    total_classes: int
    present: int
    absent: int
    percentage: float
    min_attendance_pct: float


class StudentOverview(BaseModel):
    total_classes: int
    present: int
    absent: int
    percentage: float


class CalendarSessionEntry(BaseModel):
    """One real class session (and its own record) shown on a calendar day."""

    class_session_id: str
    subject_id: str
    subject_code: str
    subject_name: str
    class_section_id: str
    class_section_name: str
    semester_id: str | None
    faculty_id: str
    session_date: date
    status: str | None = None
    notes: str | None = None


class CalendarDay(BaseModel):
    date: date
    entries: list[CalendarSessionEntry]


class StudentAttendanceCalendarOut(BaseModel):
    from_date: date
    to_date: date
    days: list[CalendarDay]
    overall: StudentOverview
    subjects: list[SubjectAttendanceSummary]


class SubjectAttendanceHistoryItem(BaseModel):
    class_session_id: str
    session_date: date
    status: str | None = None
    notes: str | None = None


class StudentRecentHistoryItem(BaseModel):
    class_session_id: str
    session_date: date
    subject_id: str
    subject_code: str
    subject_name: str
    status: str | None = None
    notes: str | None = None


class StudentTrendPoint(BaseModel):
    session_date: date
    present: int
    total: int
    percentage: float
    cumulative_present: int
    cumulative_total: int
    cumulative_percentage: float


class StudentWeeklyBucket(BaseModel):
    week_start: date
    present: int
    total: int
    percentage: float


class StudentMonthlyBucket(BaseModel):
    month: str
    present: int
    total: int
    percentage: float


class StudentNeedsAttentionItem(BaseModel):
    subject_id: str
    subject_code: str
    subject_name: str
    class_section_name: str
    percentage: float
    min_attendance_pct: float
    total_classes: int
    present: int
    absent: int
    classes_needed: int


class StudentDashboardOut(BaseModel):
    overall: StudentOverview
    subjects: list[SubjectAttendanceSummary]
    recent_history: list[StudentRecentHistoryItem]
    trend: list[StudentTrendPoint]
    weekly: list[StudentWeeklyBucket]
    monthly: list[StudentMonthlyBucket]
    needs_attention: list[StudentNeedsAttentionItem]


class FacultyAssignmentOut(BaseModel):
    assignment_id: str
    subject_id: str
    subject_code: str
    subject_name: str
    class_section_id: str
    class_section_name: str
    semester_id: str
    semester_name: str
    department_id: str
    department_code: str
    department_name: str
    enrolled_students: int
    sessions_held: int
    average_attendance: float