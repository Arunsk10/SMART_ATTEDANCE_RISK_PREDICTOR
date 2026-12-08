from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.middleware.auth import require_roles
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.auth import ApiResponse, UserCreate, UserPublic, UserUpdate
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["Users"])


@router.get(
    "",
    response_model=ApiResponse[list[UserPublic]],
    summary="List users (admin only)",
)
async def list_users(
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    role: str | None = Query(default=None, pattern="^(student|faculty|admin)$"),
    search: str | None = Query(default=None, max_length=100),
    is_active: bool | None = Query(default=None),
    sort_by: str = Query(default="created_at"),
    sort_dir: str = Query(default="desc", pattern="^(asc|desc)$"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict:
    """List users with pagination, filters, search and sorting."""
    users, total = await UserService.list_users(
        db,
        page=page,
        per_page=per_page,
        role=role,
        search=search,
        is_active=is_active,
        sort_by=sort_by,
        sort_dir=sort_dir,
    )
    total_pages = (total + per_page - 1) // per_page if total > 0 else 0
    return {
        "success": True,
        "data": [UserPublic.model_validate(u).model_dump() for u in users],
        "meta": {"page": page, "per_page": per_page, "total": total, "total_pages": total_pages},
    }


@router.post(
    "",
    response_model=ApiResponse[UserPublic],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new user (admin only)",
)
async def create_user(
    payload: UserCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict:
    """Create a user with any role. Admin-only."""
    user = await UserService.create_user(db, payload)
    await db.commit()
    return {"success": True, "data": UserPublic.model_validate(user).model_dump(), "message": "User created"}


@router.get(
    "/{user_id}",
    response_model=ApiResponse[UserPublic],
    summary="Get a user by ID",
)
async def get_user(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict:
    """Get a single user by ID. Admin-only."""
    user = await UserService.get_user(db, user_id)
    return {"success": True, "data": UserPublic.model_validate(user).model_dump()}


@router.put(
    "/{user_id}",
    response_model=ApiResponse[UserPublic],
    summary="Update a user (admin only)",
)
async def update_user(
    user_id: str,
    payload: UserUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict:
    """Update a user's details. Admin-only.

    Admins cannot change their own role or deactivate themselves, and the
    last active administrator cannot be demoted or deactivated.
    """
    target = await UserService.get_user(db, user_id)
    demoting = payload.role is not None and payload.role != target.role
    deactivating = payload.is_active is False and target.is_active
    if user_id == admin.id and (demoting or deactivating):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot change your own role or deactivate your own account",
        )
    if (demoting or deactivating) and target.role == "admin":
        remaining = await UserService.count_active_admins(db, exclude_id=user_id)
        if remaining == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot remove the last active administrator",
            )
    user = await UserService.update_user(db, user_id, payload)
    await db.commit()
    return {"success": True, "data": UserPublic.model_validate(user).model_dump(), "message": "User updated"}


@router.patch(
    "/{user_id}/activate",
    response_model=ApiResponse[UserPublic],
    summary="Activate a user (admin only)",
)
async def activate_user(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict:
    """Reactivate a deactivated user. Admin-only."""
    user = await UserService.activate_user(db, user_id)
    await db.commit()
    return {"success": True, "data": UserPublic.model_validate(user).model_dump(), "message": "User activated"}


@router.patch(
    "/{user_id}/deactivate",
    response_model=ApiResponse[UserPublic],
    summary="Deactivate a user (admin only)",
)
async def deactivate_user(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict:
    """Deactivate a user. Admin-only."""
    if user_id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot deactivate your own account",
        )
    target = await UserService.get_user(db, user_id)
    if target.role == "admin" and target.is_active:
        remaining = await UserService.count_active_admins(db, exclude_id=user_id)
        if remaining == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot remove the last active administrator",
            )
    user = await UserService.deactivate_user(db, user_id)
    await db.commit()
    return {"success": True, "data": UserPublic.model_validate(user).model_dump(), "message": "User deactivated"}


@router.delete(
    "/{user_id}",
    response_model=ApiResponse[dict],
    summary="Delete a user (admin only)",
)
async def delete_user(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict:
    """Delete a user. Admin-only."""
    if user_id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot delete your own account",
        )
    target = await UserService.get_user(db, user_id)
    if target.role == "admin" and target.is_active:
        active_admin_count = await UserService.count_active_admins(db)
        if active_admin_count <= 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete the last active administrator",
            )
    await UserService.delete_user(db, user_id)
    await db.commit()
    return {"success": True, "data": {"id": user_id}, "message": "User deleted successfully"}