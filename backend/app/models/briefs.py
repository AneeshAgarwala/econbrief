"""Saved indicator briefs (Spec.md BRIEF-6). Stored in the same local database as the data."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Brief(Base):
    __tablename__ = "brief"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    indicator_id: Mapped[str] = mapped_column(ForeignKey("indicator.id"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # The figures, chart and generated text as they were when the brief was created (JSON of
    # schemas.briefs.BriefSnapshot). Never updated, so a revision cannot change a brief.
    snapshot: Mapped[str] = mapped_column(Text)
    # The user's text by section ID (JSON). Generated sections appear only once edited.
    texts: Mapped[str] = mapped_column(Text, default="{}")
