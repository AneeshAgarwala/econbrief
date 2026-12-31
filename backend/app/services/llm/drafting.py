"""Drafting "What the data shows": the model's input, and the check of its answer (AI-1)."""

import hashlib
import json
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
from pathlib import Path
from typing import Any

from openai import OpenAI

from app.schemas.catalogue import ObservationRow, SeriesObservations
from app.services.charts import with_unit
from app.services.llm.claims import Draft, SeriesDraft
from app.services.llm.client import MAX_TOKENS, ModelReply, request_draft
from app.services.llm.validator import (
    CheckedClaim,
    check_draft,
    check_series_draft,
    compare,
    missing_periods,
)
from app.services.periods import MONTHS_PER_PERIOD, add_months
from app.services.shown_kind import shown_kind

PROMPT_VERSION = "draft_v1"
SERIES_PROMPT_VERSION = "draft_series_v1"
TOKENS_PER_SERIES = 1_000
_PROMPTS = Path(__file__).parent / "prompts"
_DIRECTIONS = {"up": "higher", "down": "lower", "same": "unchanged"}


@dataclass(frozen=True)
class CheckedDraft:
    claims: list[CheckedClaim]
    reply: ModelReply
    prompt_version: str
    input_hash: str  # SHA-256 of the data the model was given

    @property
    def text(self) -> str:
        """Only the claims that passed every check."""
        return " ".join(c.claim.text.strip() for c in self.claims if c.ok)


@lru_cache
def load_prompt(version: str = PROMPT_VERSION) -> str:
    return (_PROMPTS / f"{version}.md").read_text(encoding="utf-8")


def model_input(data: SeriesObservations) -> str:
    """What the model is given: the figures shown and what they measure, as JSON.

    Nothing the user wrote is included.
    """
    return json.dumps(_content(data.series.name, data), ensure_ascii=False, indent=1)


def series_input(series: dict[str, SeriesObservations]) -> str:
    """The same for several series, with the differences that may be stated between them."""
    differences = []
    for (a, first), (b, second) in combinations(series.items(), 2):
        if shown_kind(first) != shown_kind(second) or first.unit != second.unit:
            continue
        others = {r.period_label: r for r in second.observations if r.value is not None}
        shared = [r for r in first.observations if r.value and r.period_label in others]
        if not shared or first.unit == "index":
            continue
        change = compare(shared[-1], others[shared[-1].period_label], first.unit)
        differences.append(
            {
                "series": a,
                "compared_with": b,
                "period": shared[-1].period_label,
                "direction": _DIRECTIONS[change.direction],
                "size": (change.size if first.unit.startswith("%") else None) or "do not state",
            }
        )
    content = {
        "series": [_content(name, data) for name, data in series.items()],
        "differences_between_series": differences,
    }
    return json.dumps(content, ensure_ascii=False, separators=(",", ":"))


def _content(name: str, data: SeriesObservations) -> dict[str, Any]:
    rows = [r for r in data.observations if r.value is not None]
    by_period = {r.period_start: r for r in rows}
    last = rows[-1]
    high = max(reversed(rows), key=lambda r: float(r.display_value))
    low = min(reversed(rows), key=lambda r: float(r.display_value))
    pairs = [
        (last, by_period.get(add_months(last.period_start, -MONTHS_PER_PERIOD[_freq(data)]))),
        (last, by_period.get(add_months(last.period_start, -12))),
        (last, rows[0]),
        (last, high),
        (last, low),
        (
            max(high, low, key=lambda r: r.period_start),
            min(high, low, key=lambda r: r.period_start),
        ),
    ]
    comparisons: list[dict[str, Any]] = []
    for now, before in pairs:
        if before is None or before.period_start >= now.period_start:
            continue
        change = compare(now, before, data.unit)
        entry = {
            "period": now.period_label,
            "compared_with": before.period_label,
            "direction": _DIRECTIONS[change.direction],
            "size": change.size or "too small to state",
        }
        if entry not in comparisons:
            comparisons.append(entry)
    return {
        "series": name,
        "measure": data.subtitle,
        "unit": data.unit,
        "how_changes_are_written": "in percentage points, such as '0.4 percentage points'"
        if data.unit.startswith("%")
        else "as a % change to 1 decimal place, such as '2.5%'",
        "values": [_value(r, data.unit) for r in rows],
        "periods_without_a_value": list(missing_periods(data)),
        "highest": _value(high, data.unit),
        "lowest": _value(low, data.unit),
        "comparisons": comparisons,
    }


def _freq(data: SeriesObservations) -> str:
    return data.series.frequency


def _value(row: ObservationRow, unit: str) -> dict[str, str]:
    return {
        "period": row.period_label,
        "value": with_unit(row.display_value, unit),
    }


def draft_series(client: OpenAI, model: str, series: dict[str, SeriesObservations]) -> CheckedDraft:
    """Draft from one or more series, given by name."""
    if len(series) == 1:
        return draft_section(client, model, next(iter(series.values())))
    content = series_input(series)
    prompt = load_prompt(SERIES_PROMPT_VERSION)
    # There is no limit on series, so the room for an answer grows with them.
    room = max(MAX_TOKENS, TOKENS_PER_SERIES * len(series))
    reply = request_draft(client, model, prompt, content, SeriesDraft, room)
    claims = check_series_draft(reply.draft.claims, series)  # type: ignore[arg-type, union-attr]
    return _checked(claims, reply, SERIES_PROMPT_VERSION, content)


def draft_section(client: OpenAI, model: str, data: SeriesObservations) -> CheckedDraft:
    """Ask the model for a draft about one series, and check every claim in it."""
    content = model_input(data)
    reply = request_draft(client, model, load_prompt(), content, Draft)
    claims = check_draft(reply.draft.claims, data)  # type: ignore[arg-type, union-attr]
    return _checked(claims, reply, PROMPT_VERSION, content)


def _checked(
    claims: list[CheckedClaim], reply: ModelReply, version: str, content: str
) -> CheckedDraft:
    return CheckedDraft(
        claims=claims,
        reply=reply,
        prompt_version=version,
        input_hash=hashlib.sha256(content.encode("utf-8")).hexdigest(),
    )
