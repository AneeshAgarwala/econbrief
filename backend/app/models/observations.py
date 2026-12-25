"""Observation storage with releases (revisions never overwrite) and ingestion logs."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.models.types import DecimalText


class IngestionRun(Base):
    __tablename__ = "ingestion_run"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(16))  # running, success, partial, failed
    series_attempted: Mapped[int] = mapped_column(Integer, default=0)
    series_failed: Mapped[int] = mapped_column(Integer, default=0)
    rows_added: Mapped[int] = mapped_column(Integer, default=0)
    rows_revised: Mapped[int] = mapped_column(Integer, default=0)
    errors: Mapped[str] = mapped_column(Text, default="")


class Release(Base):
    """A batch of new or revised observations for one series, from one retrieval."""

    __tablename__ = "release"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    series_id: Mapped[str] = mapped_column(ForeignKey("series.id"), index=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("ingestion_run.id"))
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    source_published: Mapped[date | None] = mapped_column(Date, nullable=True)
    release_tag: Mapped[str] = mapped_column(String(64))
    rows_added: Mapped[int] = mapped_column(Integer, default=0)
    rows_revised: Mapped[int] = mapped_column(Integer, default=0)

    observations: Mapped[list[Observation]] = relationship(back_populates="release")


class Observation(Base):
    __tablename__ = "observation"
    __table_args__ = (UniqueConstraint("series_id", "period_start", "release_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    series_id: Mapped[str] = mapped_column(ForeignKey("series.id"), index=True)
    period_start: Mapped[date] = mapped_column(Date)
    # Null records that the source withdrew the period in this release.
    value: Mapped[Decimal | None] = mapped_column(DecimalText)
    # Published display precision, where the source states it (ABS DECIMALS attribute).
    decimals: Mapped[int | None] = mapped_column(Integer, nullable=True)
    release_id: Mapped[int] = mapped_column(ForeignKey("release.id"), index=True)

    release: Mapped[Release] = relationship(back_populates="observations")
