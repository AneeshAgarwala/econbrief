
from sqlalchemy import (
    String,
    ForeignKey,
    Numeric,
    UniqueConstraint
)

from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.database import Base

from decimal import Decimal

class Observation(Base):

    __tablename__ = "observations"

    __table_args__ = (
        UniqueConstraint(
            "indicator_id",
            "series_key",
            "period",
            name="uq_observation_series_period"
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    indicator_id: Mapped[int] = mapped_column(
        ForeignKey("indicators.id"),
        nullable=False
    )

    series_key: Mapped[str] = mapped_column(
        String(500),
        nullable=False
    )

    geography: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    period: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    value: Mapped[Decimal] = mapped_column(
        Numeric(20, 6),
        nullable=False
    )

    status: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    indicator = relationship(
        "Indicator",
        back_populates="observations"
    )
