"""Possible readings: the model's input, and the checks on its answer (Spec.md LENS-4, LENS-5).

Code can check citations, figures and wording. It cannot check whether the economics is sound.
"""

import hashlib
import re
from dataclasses import dataclass

from openai import OpenAI

from app.schemas.catalogue import SeriesObservations
from app.services.llm.claims import Reading
from app.services.llm.client import ModelReply, request_draft
from app.services.llm.drafting import load_prompt, series_input
from app.services.llm.schools import TENET_ID, Guide, School, tenet_ids

READING_PROMPT_VERSION = "reading_v1"
CONTROL_PROMPT_VERSION = "reading_control_v1"

_MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
_PERIOD = re.compile(rf"\b(?:{_MONTHS})(?: quarter)? \d{{4}}\b")
_NUMBER = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")
_SENTENCE = re.compile(r"(?<=[.!?])\s+")
_FORECAST = re.compile(r"\b(?:will|going to|forecasts?|outlook|set to|in coming)\b", re.I)
_POLICY = re.compile(
    r"\b(?:RBA|Reserve Bank|central banks?|governments?|policy\s?makers?|policy)\s+"
    r"(?:should|must|ought|needs? to)\b",
    re.I,
)
_CAUSAL = re.compile(
    r"\b(?:because|due to|caus(?:e|es|ed|ing)|dr[io]ves?|driven|driving|led to|leads? to|"
    r"resulted in|results? in|owing to|thanks to)\b",
    re.I,
)
_HEDGE = re.compile(
    r"\b(?:would|could|may|might|can|consistent with|possible|possibly|perhaps|suggests?|"
    r"argue[sd]?|view|reading|not|cannot|whether|if)\b",
    re.I,
)
_CONTESTED = re.compile(r"\b(?:contested|disputed)\b", re.I)


@dataclass(frozen=True)
class CheckedReading:
    reading: Reading
    problems: tuple[str, ...]  # empty if every check passed
    reply: ModelReply
    prompt_version: str
    input_hash: str
    tenets_hash: str  # empty for the control


def reading_prompt(guide: Guide, school: School | None) -> str:
    """The instructions for one school, or for the control if there is none."""
    if school is None:
        return f"{load_prompt(CONTROL_PROMPT_VERSION).rstrip()}\n\n{guide.missing_data}\n"
    return (
        f"{load_prompt(READING_PROMPT_VERSION).rstrip()}\n\n# {guide.rules}\n\n"
        f"# The school: {school.section}\n"
    )


def draft_reading(
    client: OpenAI,
    model: str,
    guide: Guide,
    school: School | None,
    series: dict[str, SeriesObservations],
) -> CheckedReading:
    content = series_input(series)
    reply = request_draft(client, model, reading_prompt(guide, school), content, Reading)
    assert isinstance(reply.draft, Reading)  # noqa: S101 - the type that was asked for
    return CheckedReading(
        reading=reply.draft,
        problems=tuple(check_reading(reply.draft, school, content)),
        reply=reply,
        prompt_version=READING_PROMPT_VERSION if school else CONTROL_PROMPT_VERSION,
        input_hash=hashlib.sha256(content.encode()).hexdigest(),
        tenets_hash=guide.tenets_hash(school) if school else "",
    )


def reading_text(reading: Reading) -> str:
    return "\n".join(
        [
            reading.observation,
            reading.interpretation,
            reading.limitations,
            reading.would_weaken,
            reading.strength_reason,
        ]
    )


def check_reading(reading: Reading, school: School | None, content: str) -> list[str]:
    """Everything wrong with a reading. `content` is the JSON that the model was given."""
    problems = []
    parts = reading.model_dump()
    problems += [f"empty part: {k}" for k, v in parts.items() if k != "tenets" and not v.strip()]
    text = reading_text(reading)

    if school is None:
        if reading.tenets or TENET_ID.search(text):
            problems.append("the control cites a tenet")
    else:
        problems += _citation_problems(reading, school, text)

    plain = TENET_ID.sub("", text)
    given = {n.replace(",", "") for n in _NUMBER.findall(content)}
    for number in _NUMBER.findall(plain):
        if number.replace(",", "") not in given:
            problems.append(f"figure not supplied: {number}")
    for period in _PERIOD.findall(plain):
        if period not in content:
            problems.append(f"period not supplied: {period}")

    if found := _FORECAST.search(text):
        problems.append(f"forecast: {found.group()}")
    if found := _POLICY.search(text):
        problems.append(f"policy advice: {found.group()}")
    for sentence in _SENTENCE.split(text.replace("\n", " ")):
        if (cause := _CAUSAL.search(sentence)) and not _HEDGE.search(sentence):
            problems.append(f"unhedged cause: {cause.group()}")
    return list(dict.fromkeys(problems))


def _citation_problems(reading: Reading, school: School, text: str) -> list[str]:
    problems = []
    listed = set(reading.tenets)
    used = tenet_ids(text)
    if bad := sorted((listed | used) - school.usable_ids):
        problems.append(f"not a usable tenet of this school: {', '.join(bad)}")
    if reading.strength != "No clear reading" and not tenet_ids(reading.interpretation):
        problems.append("the interpretation cites no tenet")
    if missing := sorted(tenet_ids(reading.interpretation) - listed):
        problems.append(f"cited but not listed: {', '.join(missing)}")
    if unused := sorted(listed - used):
        problems.append(f"listed but not cited: {', '.join(unused)}")
    if reading.strength == "Consistent" and (capped := sorted(listed & school.capped)):
        problems.append(f"too strong for {', '.join(capped)}")
    contested = [i for i in sorted(listed & school.usable_ids) if _is_contested(school, i)]
    if contested and not _CONTESTED.search(text):
        problems.append(f"does not say that {', '.join(contested)} is contested")
    return problems


def _is_contested(school: School, tenet_id: str) -> bool:
    return school.tenets[tenet_id].standing == "contested"
