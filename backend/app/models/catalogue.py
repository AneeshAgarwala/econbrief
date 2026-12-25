"""Catalogue models: sources, themes, indicators and series."""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Source(Base):
    __tablename__ = "source"

    id: Mapped[str] = mapped_column(String(16), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    base_url: Mapped[str] = mapped_column(String(300))
    licence: Mapped[str] = mapped_column(String(100))
    attribution: Mapped[str] = mapped_column(String(300))


class Theme(Base):
    __tablename__ = "theme"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    sort_order: Mapped[int] = mapped_column(Integer)

    indicators: Mapped[list[Indicator]] = relationship(back_populates="theme")


class Indicator(Base):
    __tablename__ = "indicator"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    theme_id: Mapped[str] = mapped_column(ForeignKey("theme.id"))
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer)
    # Comma-separated extra search terms (catalogue_data.SEARCH_KEYWORDS).
    keywords: Mapped[str] = mapped_column(Text, default="", server_default="")

    theme: Mapped[Theme] = relationship(back_populates="indicators")
    series: Mapped[list[Series]] = relationship(back_populates="indicator")


class Series(Base):
    """One published time series: a specific measure, adjustment and frequency."""

    __tablename__ = "series"

    id: Mapped[str] = mapped_column(String(96), primary_key=True)
    indicator_id: Mapped[str] = mapped_column(ForeignKey("indicator.id"))
    source_id: Mapped[str] = mapped_column(ForeignKey("source.id"))
    # ABS: dataflow ID (e.g. "CPI"). RBA: table ID (e.g. "F1.1").
    source_dataset: Mapped[str] = mapped_column(String(32))
    # ABS: SDMX series key. RBA: series ID.
    source_key: Mapped[str] = mapped_column(String(96))
    name: Mapped[str] = mapped_column(String(200))
    measure: Mapped[str] = mapped_column(String(100))
    unit: Mapped[str] = mapped_column(String(64))
    unit_multiplier: Mapped[int] = mapped_column(Integer, default=0)
    frequency: Mapped[str] = mapped_column(String(1))  # "M" or "Q"
    seasonal_adjustment: Mapped[str] = mapped_column(String(32))
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    allow_gaps: Mapped[bool] = mapped_column(Boolean, default=False)
    # Last time the source was read and passed validation, whether or not anything changed.
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    indicator: Mapped[Indicator] = relationship(back_populates="series")
