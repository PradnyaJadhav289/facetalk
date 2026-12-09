
from datetime import datetime, timezone
import hmac

import jwt

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, RefreshSession
from app.schemas.auth import (
    RegisterRequest,
    AuthResponse,
    UserResponse
)
from app.utils.security import (
    hash_password,
    verify_password,
    hash_token,
    create_access_token,
    create_refresh_token,
    decode_token
)
from app.config import settings


bearer_scheme = HTTPBearer(auto_error=False)


def unauthorized():
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token",
        headers={"WWW-Authenticate": "Bearer"}
    )


def create_auth_response(db: Session, user: User) -> AuthResponse:
    access_token, _, _ = create_access_token(user.id)

    refresh_token, jti, expires_at = create_refresh_token(user.id)

    refresh_session = RefreshSession(
        user_id=user.id,
        jti=jti,
        token_hash=hash_token(refresh_token),
        expires_at=expires_at
    )

    db.add(refresh_session)
    db.commit()

    return AuthResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse.model_validate(user)
    )


def register_user(db: Session, data: RegisterRequest):
    email = str(data.email).strip().lower()

    existing_user = db.scalar(
        select(User).where(User.email == email)
    )

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    user = User(
        full_name=data.full_name.strip(),
        email=email,
        password_hash=hash_password(data.password)
    )

    db.add(user)

    try:
        db.commit()
        db.refresh(user)
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Unable to register user"
        )

    return create_auth_response(db, user)


def login_user(db: Session, email: str, password: str):
    normalized_email = email.strip().lower()

    user = db.scalar(
        select(User).where(User.email == normalized_email)
    )

    if not user or not verify_password(
        password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="Account is disabled"
        )

    return create_auth_response(db, user)


def refresh_access_token(db: Session, token: str):
    try:
        payload = decode_token(token)

        if payload.get("type") != "refresh":
            raise unauthorized()

        user_id = int(payload["sub"])
        jti = payload["jti"]

    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
        raise unauthorized()

    session = db.scalar(
        select(RefreshSession).where(
            RefreshSession.jti == jti,
            RefreshSession.user_id == user_id
        )
    )

    if not session or session.revoked_at is not None:
        raise unauthorized()

    if not hmac.compare_digest(
        session.token_hash,
        hash_token(token)
    ):
        raise unauthorized()

    user = db.get(User, user_id)

    if not user or not user.is_active:
        raise unauthorized()

    # Rotate: invalidate the old refresh token.
    session.revoked_at = datetime.now(timezone.utc)

    # Issue a new access token and refresh token.
    return create_auth_response(db, user)


def logout_user(db: Session, token: str):
    try:
        payload = decode_token(token)

        if payload.get("type") != "refresh":
            raise unauthorized()

        user_id = int(payload["sub"])
        jti = payload["jti"]

    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
        raise unauthorized()

    session = db.scalar(
        select(RefreshSession).where(
            RefreshSession.jti == jti,
            RefreshSession.user_id == user_id
        )
    )

    if not session:
        raise unauthorized()

    if not hmac.compare_digest(
        session.token_hash,
        hash_token(token)
    ):
        raise unauthorized()

    if session.revoked_at is None:
        session.revoked_at = datetime.now(timezone.utc)
        db.commit()

    return {"message": "Logged out successfully"}


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
    db: Session = Depends(get_db)
):
    if credentials is None:
        raise unauthorized()

    try:
        payload = decode_token(credentials.credentials)

        if payload.get("type") != "access":
            raise unauthorized()

        user_id = int(payload["sub"])

    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
        raise unauthorized()

    user = db.get(User, user_id)

    if not user or not user.is_active:
        raise unauthorized()

    return user
