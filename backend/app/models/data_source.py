
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.database import Base


class DataSource(Base):

    __tablename__ = "data_sources"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False
    )

    base_url: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    indicators = relationship(
        "Indicator",
        back_populates="source"
    )

    ingestion_runs = relationship(
        "IngestionRun",
        back_populates="source"
    )
