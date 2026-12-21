"""Shared types for parsed source data."""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal


class ParseError(ValueError):
    """Raised when a source file cannot be parsed into observations."""


@dataclass(frozen=True)
class ParsedObservation:
    period_start: date
    value: Decimal
    decimals: int | None = None


@dataclass
class ParsedSeries:
    """One series as read from a source, before validation."""

    key: str
    frequency: str  # "M" or "Q"
    unit: str  # as labelled by the source
    unit_multiplier: int = 0
    source_published: date | None = None
    observations: list[ParsedObservation] = field(default_factory=list)
