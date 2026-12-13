from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AccessibilityProfile
from app.schemas.profile import ProfileCreate, ProfileUpdate


def create_profile(
    db: Session,
    user_id: int,
    data: ProfileCreate
):

    profile = AccessibilityProfile(
        user_id=user_id,
        profile_name=data.profile_name.strip(),
        control_settings=data.control_settings
    )

    db.add(profile)
    db.commit()
    db.refresh(profile)

    return profile


def get_profiles(db: Session, user_id: int):

    return db.scalars(
        select(AccessibilityProfile)
        .where(AccessibilityProfile.user_id == user_id)
        .order_by(AccessibilityProfile.created_at.desc())
    ).all()


def get_profile(
    db: Session,
    user_id: int,
    profile_id: int
):

    profile = db.scalar(
        select(AccessibilityProfile).where(
            AccessibilityProfile.id == profile_id,
            AccessibilityProfile.user_id == user_id
        )
    )

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Accessibility profile not found"
        )

    return profile


def update_profile(
    db: Session,
    user_id: int,
    profile_id: int,
    data: ProfileUpdate
):

    profile = get_profile(db, user_id, profile_id)

    updates = data.model_dump(exclude_unset=True)

    for key, value in updates.items():
        if key == "profile_name" and value is not None:
            value = value.strip()

        if value is not None:
            setattr(profile, key, value)

    db.commit()
    db.refresh(profile)

    return profile


def activate_profile(
    db: Session,
    user_id: int,
    profile_id: int
):

    profile = get_profile(db, user_id, profile_id)

    try:
        profiles = db.scalars(
            select(AccessibilityProfile).where(
                AccessibilityProfile.user_id == user_id
            )
        ).all()

        for item in profiles:
            item.is_active = item.id == profile_id

        db.commit()
        db.refresh(profile)

    except Exception:
        db.rollback()
        raise

    return profile


def delete_profile(
    db: Session,
    user_id: int,
    profile_id: int
):

    profile = get_profile(db, user_id, profile_id)

    db.delete(profile)
    db.commit()

    return {"message": "Profile deleted successfully"}