from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas.profile import (
    ProfileCreate,
    ProfileUpdate,
    ProfileResponse
)
from app.services.auth_service import get_current_user
from app.services import profile_service


router = APIRouter(
    prefix="/profiles",
    tags=["Accessibility Profiles"]
)


@router.post(
    "/",
    response_model=ProfileResponse,
    status_code=status.HTTP_201_CREATED
)
def create(
    data: ProfileCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    return profile_service.create_profile(db, user.id, data)


@router.get(
    "/",
    response_model=list[ProfileResponse]
)
def list_profiles(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    return profile_service.get_profiles(db, user.id)


@router.get(
    "/{profile_id}",
    response_model=ProfileResponse
)
def get(
    profile_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    return profile_service.get_profile(
        db, user.id, profile_id
    )


@router.patch(
    "/{profile_id}",
    response_model=ProfileResponse
)
def update(
    profile_id: int,
    data: ProfileUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    return profile_service.update_profile(
        db, user.id, profile_id, data
    )


@router.post(
    "/{profile_id}/activate",
    response_model=ProfileResponse
)
def activate(
    profile_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    return profile_service.activate_profile(
        db, user.id, profile_id
    )


@router.delete(
    "/{profile_id}"
)
def delete(
    profile_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    return profile_service.delete_profile(
        db, user.id, profile_id
    )