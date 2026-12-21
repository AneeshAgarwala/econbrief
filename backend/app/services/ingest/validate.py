"""Checks applied to every parsed series before it is stored (Spec.md DATA-4).

Errors block the series' update. Warnings are logged but do not block.
"""

import itertools
from dataclasses import dataclass, field
from datetime import date

from app.services.catalogue_data import SeriesDef
from app.services.ingest.periods import is_aligned, next_period
from app.services.ingest.types import ParsedSeries

# Plausible bounds by display unit. Values outside these are almost certainly errors.
UNIT_BOUNDS = {
    "%": (-50, 100),
    "% p.a.": (-5, 30),
}


@dataclass
class ValidationResult:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def validate(parsed: ParsedSeries, spec: SeriesDef) -> ValidationResult:
    result = ValidationResult()
    obs = parsed.observations

    if parsed.frequency != spec.frequency:
        result.errors.append(f"frequency {parsed.frequency!r} != expected {spec.frequency!r}")
    if parsed.unit != spec.source_unit:
        result.errors.append(f"unit {parsed.unit!r} != expected {spec.source_unit!r}")
    if parsed.unit_multiplier != spec.unit_multiplier:
        result.errors.append(
            f"unit multiplier {parsed.unit_multiplier} != expected {spec.unit_multiplier}"
        )
    if not obs:
        result.errors.append("no observations")
        return result

    periods = [o.period_start for o in obs]
    if len(set(periods)) != len(periods):
        result.errors.append("duplicate periods")
    misaligned = [p for p in periods if not is_aligned(p, spec.frequency)]
    if misaligned:
        result.errors.append(f"{len(misaligned)} periods not aligned, first {misaligned[0]}")

    bounds = UNIT_BOUNDS.get(spec.unit)
    if bounds:
        low, high = bounds
        out = [o for o in obs if not low <= o.value <= high]
        if out:
            result.errors.append(
                f"{len(out)} values outside [{low}, {high}], first {out[0].value} at "
                f"{out[0].period_start}"
            )
    if spec.unit == "index" or spec.unit_multiplier > 0:
        negative = [o for o in obs if o.value < 0]
        if negative:
            result.errors.append(f"{len(negative)} negative values for a level or index")

    if not result.errors:
        gaps = _gaps(sorted(set(periods)), spec.frequency)
        if gaps:
            message = f"{len(gaps)} missing periods inside the series, first {gaps[0]}"
            (result.warnings if spec.allow_gaps else result.errors).append(message)
    return result


def _gaps(periods: list[date], frequency: str) -> list[date]:
    missing: list[date] = []
    for current, following in itertools.pairwise(periods):
        expected = next_period(current, frequency)
        while expected < following:
            missing.append(expected)
            expected = next_period(expected, frequency)
    return missing
