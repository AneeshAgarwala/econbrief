"""Catalogue endpoints: themes, indicators and search (Spec.md DISC-1 to DISC-3)."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from app.api.deps import SessionDep
from app.schemas.catalogue import (
    IndicatorDetail,
    IndicatorSummary,
    SearchResults,
    ThemeDetail,
    ThemeSummary,
)
from app.services import catalogue
from app.services.catalogue import NotFoundError

router = APIRouter(tags=["catalogue"])


@router.get("/themes", summary="List themes")
def list_themes(session: SessionDep) -> list[ThemeSummary]:
    """All themes in display order, with the number of indicators in each."""
    return catalogue.list_themes(session)


@router.get("/themes/{theme_id}", summary="Get a theme and its indicators")
def get_theme(theme_id: str, session: SessionDep) -> ThemeDetail:
    """A theme's indicators, each with the latest value of its default series."""
    try:
        return catalogue.get_theme(session, theme_id)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e


@router.get("/indicators/key", summary="List key indicators")
def list_key_indicators(session: SessionDep) -> list[IndicatorSummary]:
    """One indicator for each theme, with latest values, for the home page."""
    return catalogue.key_indicators(session)


@router.get("/indicators/search", summary="Search indicators")
def search_indicators(
    session: SessionDep,
    q: Annotated[str, Query(min_length=1, max_length=100, description="Search text")],
) -> SearchResults:
    """Indicators whose name, description, theme or keywords contain every word of `q`,
    in full or as the start of a word.

    Matches in the indicator name rank first, then exact keyword matches.
    """
    return catalogue.search_indicators(session, q)


@router.get("/indicators/{indicator_id}", summary="Get an indicator")
def get_indicator(indicator_id: str, session: SessionDep) -> IndicatorDetail:
    """An indicator's metadata and every series it has, with provenance and latest value."""
    try:
        return catalogue.get_indicator(session, indicator_id)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
