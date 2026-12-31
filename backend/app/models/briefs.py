"""Saved indicator briefs (Spec.md BRIEF-6). Stored in the same local database as the data."""

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, String, Text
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
    # schemas.briefs.BriefSnapshot). Series can be added and removed, but the figures of a series
    # are never updated, so a revision cannot change a brief. Also holds where the user has moved
    # the charts and tables.
    snapshot: Mapped[str] = mapped_column(Text)
    # The user's text by section ID (JSON). Generated sections appear only once edited.
    texts: Mapped[str] = mapped_column(Text, default="{}")


class LlmDraft(Base):
    """One automatic draft of "What the data shows", kept so it can be traced (Spec.md AI-5)."""

    __tablename__ = "llm_draft"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    brief_id: Mapped[str] = mapped_column(ForeignKey("brief.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    model_id: Mapped[str] = mapped_column(String(200))
    prompt_version: Mapped[str] = mapped_column(String(50))
    input_hash: Mapped[str] = mapped_column(String(64))
    # Every claim with its figures and the problems found, including claims left out (JSON).
    claims: Mapped[str] = mapped_column(Text)
    # The claims that passed, as put in the brief. Empty if none did.
    text: Mapped[str] = mapped_column(Text)
    cost_usd: Mapped[float] = mapped_column(Float)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
