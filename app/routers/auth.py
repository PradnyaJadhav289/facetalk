
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    RefreshRequest,
    AuthResponse,
    MessageResponse
)
from app.services.auth_service import (
    register_user,
    login_user,
    refresh_access_token,
    logout_user
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=201
)
def register(
    data: RegisterRequest,
    db: Session = Depends(get_db)
):
    return register_user(db, data)


@router.post(
    "/login",
    response_model=AuthResponse
)
def login(
    data: LoginRequest,
    db: Session = Depends(get_db)
):
    return login_user(
        db,
        str(data.email),
        data.password
    )


@router.post(
    "/refresh",
    response_model=AuthResponse
)
def refresh(
    data: RefreshRequest,
    db: Session = Depends(get_db)
):
    return refresh_access_token(
        db,
        data.refresh_token
    )


@router.post(
    "/logout",
    response_model=MessageResponse
)
def logout(
    data: RefreshRequest,
    db: Session = Depends(get_db)
):
    return logout_user(
        db,
        data.refresh_token
    )
