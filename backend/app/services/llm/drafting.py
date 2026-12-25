"""Drafting "What the data shows": the model's input, and the check of its answer (AI-1)."""

import hashlib
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from openai import OpenAI

from app.schemas.catalogue import ObservationRow, SeriesObservations
from app.services.charts import with_unit
from app.services.llm.client import ModelReply, request_draft
from app.services.llm.validator import CheckedClaim, check_draft, compare, missing_periods
from app.services.periods import MONTHS_PER_PERIOD, add_months

PROMPT_VERSION = "draft_v1"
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
    content = {
        "series": data.series.name,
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
    return json.dumps(content, ensure_ascii=False, indent=1)


def _freq(data: SeriesObservations) -> str:
    return data.series.frequency


def _value(row: ObservationRow, unit: str) -> dict[str, str]:
    return {
        "period": row.period_label,
        "value": with_unit(row.display_value, unit),
    }


def draft_section(client: OpenAI, model: str, data: SeriesObservations) -> CheckedDraft:
    """Ask the model for a draft, and check every claim in it."""
    content = model_input(data)
    reply = request_draft(client, model, load_prompt(), content)
    return CheckedDraft(
        claims=check_draft(reply.draft.claims, data),
        reply=reply,
        prompt_version=PROMPT_VERSION,
        input_hash=hashlib.sha256(content.encode("utf-8")).hexdigest(),
    )
