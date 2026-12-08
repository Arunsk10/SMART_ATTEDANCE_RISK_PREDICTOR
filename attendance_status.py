"""Canonical attendance status values.

Medical leave is represented by dedicated attendance statuses so that an
approval or rejection is never silently converted into ``present``/``absent``.
The legacy ``medical_leave`` and ``excused`` values are kept for backwards
compatibility with records created before medical leave was split into the
approved/rejected states.
"""

from enum import Enum


class AttendanceStatus(str, Enum):
    PRESENT = "present"
    ABSENT = "absent"
    EXCUSED = "excused"
    MEDICAL_LEAVE = "medical_leave"  # legacy: implicitly approved
    MEDICAL_LEAVE_APPROVED = "medical_leave_approved"
    MEDICAL_LEAVE_REJECTED = "medical_leave_rejected"


# Approved/excused leave must never be treated as a countable present/absent
# class. A rejected certificate is NOT excused: it remains countable and is
# treated as an absence while still being displayed as its own status.
NON_COUNTED_ATTENDANCE_STATUSES = frozenset(
    {
        AttendanceStatus.EXCUSED.value,
        AttendanceStatus.MEDICAL_LEAVE.value,
        AttendanceStatus.MEDICAL_LEAVE_APPROVED.value,
    }
)

# Statuses that specifically represent a medical leave decision.
MEDICAL_LEAVE_ATTENDANCE_STATUSES = frozenset(
    {
        AttendanceStatus.MEDICAL_LEAVE.value,
        AttendanceStatus.MEDICAL_LEAVE_APPROVED.value,
        AttendanceStatus.MEDICAL_LEAVE_REJECTED.value,
    }
)

# Rejected medical leave follows the normal absent calculation but keeps its
# distinct status in the UI/API.
ABSENT_EQUIVALENT_ATTENDANCE_STATUSES = frozenset(
    {
        AttendanceStatus.ABSENT.value,
        AttendanceStatus.MEDICAL_LEAVE_REJECTED.value,
    }
)


def is_countable_attendance_status(status: str | None) -> bool:
    """Return True when a status belongs in the percentage denominator."""
    return status not in NON_COUNTED_ATTENDANCE_STATUSES


def is_medical_leave_attendance_status(status: str | None) -> bool:
    """Return True when an attendance status represents a medical leave."""
    return status in MEDICAL_LEAVE_ATTENDANCE_STATUSES


def normalize_medical_leave_attendance_status(status: str | None) -> str | None:
    """Map legacy medical statuses onto the current approved/rejected values."""
    if status == AttendanceStatus.MEDICAL_LEAVE.value:
        return AttendanceStatus.MEDICAL_LEAVE_APPROVED.value
    if status == AttendanceStatus.EXCUSED.value:
        return AttendanceStatus.MEDICAL_LEAVE_APPROVED.value
    return status


def attendance_status_for_medical_leave(leave_status: str) -> str:
    """Map a medical leave request status (approved/rejected) to attendance."""
    if leave_status == "rejected":
        return AttendanceStatus.MEDICAL_LEAVE_REJECTED.value
    return AttendanceStatus.MEDICAL_LEAVE_APPROVED.value
