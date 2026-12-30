from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import User
from app.schemas.auth import UserUpdate


def update_user(db: Session, user: User, data: UserUpdate) -> User:
    updates = data.model_dump(exclude_unset=True)
    updates = {key: value for key, value in updates.items() if value is not None}

    if not updates:
        raise HTTPException(
            status_code=400,
            detail="Provide at least one user field to update",
        )

    if "email" in updates:
        email = str(updates["email"]).strip().lower()
        existing_user = db.scalar(
            select(User).where(User.email == email, User.id != user.id)
        )
        if existing_user:
            raise HTTPException(
                status_code=409,
                detail="Email already registered",
            )
        updates["email"] = email

    for field, value in updates.items():
        setattr(user, field, value)

    try:
        db.add(user)
        db.commit()
        db.refresh(user)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Unable to update user",
        ) from error

    return user
