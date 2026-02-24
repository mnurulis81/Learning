from __future__ import annotations

from datetime import datetime, timezone

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.middleware.error_handler import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    NotFoundError,
    ValidationError,
)
from app.models.user import User, UserRole
from app.schemas.user import UserCreate
from app.utils.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)

_bearer_scheme = HTTPBearer(auto_error=False)


async def register_user(data: UserCreate, db: AsyncSession) -> User:
    existing = await db.execute(select(User).where(User.email == data.email))
    if existing.scalar_one_or_none():
        raise ConflictError("An account with this email already exists")

    try:
        role = UserRole(data.role)
    except ValueError:
        raise ValidationError(f"Invalid role: {data.role}. Must be one of: {[r.value for r in UserRole]}")

    user = User(
        email=data.email,
        hashed_password=hash_password(data.password),
        full_name=data.full_name,
        role=role,
        phone=data.phone,
        city=data.city,
        country=data.country,
        linkedin_url=data.linkedin_url,
        bio=data.bio,
        is_verified=not get_settings().require_email_verification,
        is_approved=not get_settings().require_admin_approval,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return user


async def authenticate_user(email: str, password: str, db: AsyncSession) -> User:
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(password, user.hashed_password):
        raise AuthenticationError("Invalid email or password")

    if not user.is_active:
        raise AuthenticationError("Account is deactivated. Contact support.")

    settings = get_settings()
    if settings.require_email_verification and not user.is_verified:
        raise AuthenticationError("Please verify your email before logging in")

    if settings.require_admin_approval and not user.is_approved:
        if user.role != UserRole.ADMIN:
            raise AuthenticationError("Your account is pending admin approval")

    user.last_login = datetime.now(timezone.utc)
    await db.flush()
    return user


def generate_tokens(user: User) -> dict:
    return {
        "access_token": create_access_token(user.id, user.role.value),
        "refresh_token": create_refresh_token(user.id),
        "token_type": "bearer",
    }


async def _get_user_from_token(token: str, db: AsyncSession) -> User:
    try:
        payload = decode_token(token)
    except ValueError:
        raise AuthenticationError("Invalid or expired token")

    if payload.get("type") != "access":
        raise AuthenticationError("Invalid token type")

    user_id = payload.get("sub")
    if not user_id:
        raise AuthenticationError("Invalid token payload")

    result = await db.execute(select(User).where(User.id == int(user_id)))
    user = result.scalar_one_or_none()
    if not user:
        raise AuthenticationError("User not found")
    if not user.is_active:
        raise AuthenticationError("Account is deactivated")
    return user


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    if not credentials:
        raise AuthenticationError("Authentication required")
    return await _get_user_from_token(credentials.credentials, db)


async def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User | None:
    if not credentials:
        return None
    try:
        return await _get_user_from_token(credentials.credentials, db)
    except AuthenticationError:
        return None


async def get_current_user_from_cookie(request: Request, db: AsyncSession = Depends(get_db)) -> User | None:
    token = request.cookies.get("access_token")
    if not token:
        return None
    try:
        return await _get_user_from_token(token, db)
    except AuthenticationError:
        return None


def require_role(*roles: UserRole):
    async def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise AuthorizationError(f"This action requires one of: {[r.value for r in roles]}")
        return user
    return checker


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != UserRole.ADMIN:
        raise AuthorizationError("Admin access required")
    return user


async def refresh_access_token(refresh_token: str, db: AsyncSession) -> dict:
    try:
        payload = decode_token(refresh_token)
    except ValueError:
        raise AuthenticationError("Invalid or expired refresh token")

    if payload.get("type") != "refresh":
        raise AuthenticationError("Invalid token type")

    user_id = payload.get("sub")
    if not user_id:
        raise AuthenticationError("Invalid token payload")

    result = await db.execute(select(User).where(User.id == int(user_id)))
    user = result.scalar_one_or_none()
    if not user:
        raise NotFoundError("User")
    if not user.is_active:
        raise AuthenticationError("Account is deactivated")

    return generate_tokens(user)
