
from sqlalchemy import String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.database import Base


class Indicator(Base):

    __tablename__ = "indicators"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    source_id: Mapped[int] = mapped_column(
        ForeignKey("data_sources.id"),
        nullable=False
    )

    code: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    unit: Mapped[str] = mapped_column(
        String(50)
    )

    frequency: Mapped[str] = mapped_column(
        String(30)
    )

    source = relationship(
        "DataSource",
        back_populates="indicators"
    )

    observations = relationship(
        "Observation",
        back_populates="indicator"
    )
