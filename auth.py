from datetime import datetime, timezone
import os
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.middleware.auth import get_current_active_user, get_current_user
from app.core.security import decode_token
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (
    ApiResponse,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    ProfileUpdateRequest,
    RefreshRequest,
    RegisterRequest,
    TokenPair,
    UserPublic,
)
from app.services.auth_service import AuthService
from app.services.user_service import UserService
from app.utils.file_upload import delete_profile_photo, save_profile_photo

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=ApiResponse[UserPublic],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new user account",
)
async def register(
    payload: RegisterRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Register a new user (default role: student).

    Public endpoint — no authentication required.
    """
    user = await AuthService.register(db, payload)
    await db.commit()
    return {"success": True, "data": AuthService.to_public(user), "message": "Registration successful"}


@router.post(
    "/login",
    response_model=ApiResponse[dict],
    summary="Login and receive JWT tokens",
)
async def login(
    payload: LoginRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Authenticate a user and return access + refresh tokens."""
    user, tokens = await AuthService.login(db, payload)
    return {
        "success": True,
        "data": {
            "tokens": tokens.model_dump(),
            "user": AuthService.to_public(user).model_dump(),
        },
        "message": "Login successful",
    }


@router.post(
    "/refresh",
    response_model=ApiResponse[TokenPair],
    summary="Refresh access token",
)
async def refresh(payload: RefreshRequest) -> dict:
    """Exchange a valid refresh token for a new token pair."""
    try:
        token_data = decode_token(payload.refresh_token)
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    if token_data.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    from app.core.security import create_access_token, create_refresh_token

    new_access = create_access_token(subject=token_data["sub"], role=token_data.get("role", ""))
    new_refresh = create_refresh_token(subject=token_data["sub"], role=token_data.get("role", ""))
    return {
        "success": True,
        "data": TokenPair(access_token=new_access, refresh_token=new_refresh),
    }


@router.post(
    "/logout",
    response_model=ApiResponse[None],
    summary="Logout current user",
)
async def logout(
    current_user: User = Depends(get_current_active_user),
) -> dict:
    """Logout the current user. Client is responsible for discarding tokens.

    JWT tokens are stateless; revocation happens client-side.
    """
    return {"success": True, "data": None, "message": "Logged out successfully"}


@router.get(
    "/me",
    response_model=ApiResponse[UserPublic],
    summary="Get current authenticated user",
)
async def me(
    current_user: User = Depends(get_current_user),
) -> dict:
    """Return the profile of the currently authenticated user."""
    return {
        "success": True,
        "data": AuthService.to_public(current_user).model_dump(),
    }


@router.put(
    "/me",
    response_model=ApiResponse[UserPublic],
    summary="Update current user's profile",
)
async def update_me(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Update current user's profile (first_name, last_name, phone only)."""
    if payload.first_name is not None:
        current_user.first_name = payload.first_name.strip()
    if payload.last_name is not None:
        current_user.last_name = payload.last_name.strip()
    if payload.phone is not None:
        current_user.phone = payload.phone.strip() if payload.phone else None
    await db.commit()
    await db.refresh(current_user)
    return {
        "success": True,
        "data": AuthService.to_public(current_user).model_dump(),
        "message": "Profile updated successfully",
    }


@router.post(
    "/me/photo",
    response_model=ApiResponse[UserPublic],
    summary="Upload or replace current user's profile photo",
)
async def upload_my_photo(
    file: UploadFile = File(..., description="JPEG, PNG or WebP image (max 5MB)"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Upload a profile photo for the authenticated user.

    Replaces any previous photo. Only JPEG, PNG and WebP files up to 5MB are
    accepted.
    """
    old_path = current_user.profile_photo_path
    new_path = await save_profile_photo(file, current_user.id)
    current_user.profile_photo_path = new_path
    current_user.profile_photo_updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(current_user)
    if old_path:
        delete_profile_photo(old_path)
    return {
        "success": True,
        "data": AuthService.to_public(current_user).model_dump(),
        "message": "Profile photo updated successfully",
    }


@router.delete(
    "/me/photo",
    response_model=ApiResponse[UserPublic],
    summary="Remove current user's profile photo",
)
async def remove_my_photo(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Remove the authenticated user's profile photo and restore the default avatar."""
    old_path = current_user.profile_photo_path
    current_user.profile_photo_path = None
    current_user.profile_photo_updated_at = None
    await db.commit()
    await db.refresh(current_user)
    if old_path:
        delete_profile_photo(old_path)
    return {
        "success": True,
        "data": AuthService.to_public(current_user).model_dump(),
        "message": "Profile photo removed successfully",
    }


@router.get(
    "/me/photo",
    summary="Get current user's profile photo",
    response_class=FileResponse,
)
async def get_my_photo(
    current_user: User = Depends(get_current_active_user),
):
    """Return the authenticated user's profile photo bytes."""
    if not current_user.profile_photo_path or not os.path.exists(current_user.profile_photo_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile photo not found")

    suffix = Path(current_user.profile_photo_path).suffix.lower()
    media_type = {
        ".png": "image/png",
        ".webp": "image/webp",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
    }.get(suffix, "application/octet-stream")
    return FileResponse(
        path=current_user.profile_photo_path,
        filename=f"profile-{current_user.id}{suffix}",
        media_type=media_type,
    )


@router.post(
    "/forgot-password",
    response_model=ApiResponse[None],
    summary="Request password reset",
)
async def forgot_password(payload: ForgotPasswordRequest) -> dict:
    """Request a password reset link.

    For Sprint 1 this endpoint returns success regardless of whether the
    email exists, to avoid user enumeration. Email delivery is planned for
    a later sprint.
    """
    return {
        "success": True,
        "data": None,
        "message": "If an account exists for that email, a reset link has been sent.",
    }


@router.post(
    "/change-password",
    response_model=ApiResponse[None],
    summary="Change current user's password",
)
async def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Change the authenticated user's password after verifying the current one."""
    # Bypass circular import: verify directly here
    from app.core.security import hash_password, verify_password

    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    current_user.password_hash = hash_password(payload.new_password)
    await db.commit()
    return {"success": True, "data": None, "message": "Password changed successfully"}