from enum import Enum


class Role(str, Enum):
    STUDENT = "student"
    FACULTY = "faculty"
    ADMIN = "admin"


PERMISSIONS = {
    Role.STUDENT: {"student:read", "attendance:read", "risk:read", "alert:read"},
    Role.FACULTY: {
        "faculty:read",
        "course:read",
        "attendance:write",
        "attendance:read",
        "risk:read",
        "student:read",
    },
    Role.ADMIN: {
        "*",
    },
}