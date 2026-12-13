from sqlalchemy import (
    Boolean,
    Float,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class GestureThreshold(Base):

    __tablename__ = "gesture_thresholds"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    session_id: Mapped[int] = mapped_column(
        ForeignKey(
            "calibration_sessions.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    gesture_name: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    threshold_value: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    sensitivity: Mapped[float] = mapped_column(
        Float,
        default=1.0,
        nullable=False
    )

    is_enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )