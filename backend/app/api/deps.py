"""Shared FastAPI dependencies."""

from collections.abc import Iterator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings
from app.db import make_engine, make_session_factory
from app.services.briefs import Drafter
from app.services.llm.client import make_client
from app.services.llm.drafting import draft_section


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    """The application's session factory, created on first use."""
    return make_session_factory(make_engine())


def get_session() -> Iterator[Session]:
    """A database session for one request."""
    with get_session_factory()() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


def get_drafter() -> Drafter:
    """The configured model, ready to draft from a brief's figures."""
    settings = get_settings()
    key = settings.openrouter_api_key.get_secret_value() if settings.openrouter_api_key else ""
    if not key:
        raise HTTPException(
            status_code=503,
            detail="Drafting is not set up. Add OPENROUTER_API_KEY to .env, then restart the API.",
        )
    client = make_client(key)
    return lambda data: draft_section(client, settings.llm_model, data)


DrafterDep = Annotated[Drafter, Depends(get_drafter)]
