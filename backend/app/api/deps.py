"""Shared FastAPI dependencies."""

from collections.abc import Iterator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session, sessionmaker

from app.db import make_engine, make_session_factory


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    """The application's session factory, created on first use."""
    return make_session_factory(make_engine())


def get_session() -> Iterator[Session]:
    """A database session for one request."""
    with get_session_factory()() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
