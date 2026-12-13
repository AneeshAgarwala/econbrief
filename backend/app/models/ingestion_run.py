
from datetime import datetime

from sqlalchemy import (
    String,
    ForeignKey,
    Integer,
    DateTime
)

from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.database import Base


class IngestionRun(Base):

    __tablename__ = "ingestion_runs"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    source_id: Mapped[int] = mapped_column(
        ForeignKey("data_sources.id"),
        nullable=False
    )

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    records_processed: Mapped[int] = mapped_column(
        Integer,
        default=0
    )

    source = relationship(
        "DataSource",
        back_populates="ingestion_runs"
    )
