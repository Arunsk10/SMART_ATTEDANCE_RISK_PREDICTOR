from app.models.academic import (
    AcademicYear,
    AttendanceRecord,
    ClassSection,
    ClassSession,
    Department,
    Enrollment,
    Semester,
    Subject,
    SubjectAssignment,
)
from app.models.alert import Alert
from app.models.base import Base
from app.models.medical_leave import MedicalLeave, MedicalLeaveStatus
from app.models.recommendation import Recommendation
from app.models.risk import RiskPrediction
from app.models.user import User, UserRole

__all__ = [
    "AcademicYear",
    "Alert",
    "AttendanceRecord",
    "Base",
    "ClassSection",
    "ClassSession",
    "Department",
    "Enrollment",
    "MedicalLeave",
    "MedicalLeaveStatus",
    "Recommendation",
    "RiskPrediction",
    "Semester",
    "Subject",
    "SubjectAssignment",
    "User",
    "UserRole",
]