"""The tenets that guide readings, read from docs/Economic_schools.md (Spec.md LENS-1).

That file is the only copy. Anything in it that does not have the expected form is an error, so
that a slip in editing cannot quietly change what the model is told.
"""

import hashlib
import re
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from app.config import REPO_ROOT

SCHOOLS_FILE = REPO_ROOT / "docs" / "Economic_schools.md"

TENET_ID = re.compile(r"\b[A-Z]{3}-\d+\b")
_ID_RANGE = re.compile(r"\b([A-Z]{3})-(\d+) to \1-(\d+)\b")
_HEADING = re.compile(
    r"\*\*ID prefix:\*\* (?P<prefix>[A-Z]{3}) · \*\*Reviewed on:\*\* (?P<reviewed>[^\n]+)"
)
_TENET_LINE = re.compile(r"^- \*\*(?P<id>[A-Z]{3}-\d+)\*\* (?P<rest>.+)$", re.M)
_LABELS = re.compile(
    r"^(?P<text>.+?) · `(?P<standing>core|qualified|contested)`"
    r" · `(?P<check>verified|partly verified|unverified)`$"
)


class SchoolsFileError(ValueError):
    """Economic_schools.md does not have the form that the code relies on."""


@dataclass(frozen=True)
class Tenet:
    id: str
    text: str
    standing: str
    source_check: str

    @property
    def usable(self) -> bool:
        return self.source_check == "verified"


@dataclass(frozen=True)
class School:
    name: str
    prefix: str
    reviewed_on: date | None
    tenets: dict[str, Tenet]  # every tenet, including those that are withheld
    section: str  # what the model is given: withheld tenets are left out
    capped: frozenset[str]  # tenets that limit a reading to "Partly consistent"

    @property
    def usable_ids(self) -> frozenset[str]:
        return frozenset(t.id for t in self.tenets.values() if t.usable)


@dataclass(frozen=True)
class Guide:
    rules: str
    missing_data: str
    schools: dict[str, School]  # by prefix

    def tenets_hash(self, school: School) -> str:
        """SHA-256 of all the guidance a reading by this school is given."""
        return hashlib.sha256(f"{self.rules}\n{school.section}".encode()).hexdigest()


def load_guide(path: Path = SCHOOLS_FILE) -> Guide:
    return parse_guide(path.read_text(encoding="utf-8"))


def parse_guide(text: str) -> Guide:
    sections = re.split(r"^## \d+\. ", text.replace("\r\n", "\n"), flags=re.M)[1:]
    if len(sections) < 3 or not sections[0].startswith("Rules for every reading"):
        raise SchoolsFileError("Expected the rules, the schools and the sources, in that order")
    rules = _tidy(sections[0])
    missing = re.search(r"^\*\*Data EconBrief does not hold,\*\* .+$", rules, re.M)
    if missing is None:
        raise SchoolsFileError("The rules do not list the data that EconBrief does not hold")
    schools: dict[str, School] = {}
    for section in sections[1:-1]:
        school = _school(_tidy(section))
        if school.prefix in schools:
            raise SchoolsFileError(f"Two schools use the prefix {school.prefix}")
        schools[school.prefix] = school
    return Guide(rules=rules, missing_data=missing.group(), schools=schools)


def _tidy(section: str) -> str:
    return section.strip().removesuffix("---").strip()


def _school(section: str) -> School:
    name = section.split("\n", 1)[0].strip()
    heading = _HEADING.search(section)
    if heading is None:
        raise SchoolsFileError(f"{name}: no line with the ID prefix and review date")
    prefix = heading["prefix"]
    tenets: dict[str, Tenet] = {}
    for line in _TENET_LINE.finditer(section):
        labels = _LABELS.match(line["rest"])
        if labels is None:
            raise SchoolsFileError(f"{line['id']}: the two labels are missing or misspelt")
        if line["id"] in tenets or not line["id"].startswith(f"{prefix}-"):
            raise SchoolsFileError(f"{line['id']}: repeated, or in the wrong school")
        tenets[line["id"]] = Tenet(line["id"], labels["text"], labels["standing"], labels["check"])
    if not tenets:
        raise SchoolsFileError(f"{name}: no tenets")
    unknown = tenet_ids(section) - tenets.keys()
    if unknown:
        raise SchoolsFileError(f"{name}: mentions {', '.join(sorted(unknown))}, not its own tenets")

    given = _TENET_LINE.sub(lambda m: m.group() if tenets[m["id"]].usable else "", section)
    given = re.sub(r"\n{3,}", "\n\n", given)
    withheld = {t.id for t in tenets.values() if not t.usable}
    if left := withheld & tenet_ids(given):
        raise SchoolsFileError(
            f"{name}: {', '.join(sorted(left))} is not verified, but other text relies on it"
        )
    limitation = re.search(r"^\*\*Main limitation:\*\* .+$", section, re.M)
    return School(
        name=name,
        prefix=prefix,
        reviewed_on=_reviewed(name, heading["reviewed"].strip()),
        tenets=tenets,
        section=given,
        capped=frozenset(tenet_ids(limitation.group())) if limitation else frozenset(),
    )


def tenet_ids(text: str) -> set[str]:
    """Every tenet ID in the text, counting "AST-4 to AST-6" as three."""
    found = set(TENET_ID.findall(text))
    for prefix, first, last in _ID_RANGE.findall(text):
        found |= {f"{prefix}-{n}" for n in range(int(first), int(last) + 1)}
    return found


def _reviewed(name: str, value: str) -> date | None:
    if value == "not yet reviewed":
        return None
    try:
        return datetime.strptime(value, "%d %B %Y").date()
    except ValueError as error:
        raise SchoolsFileError(
            f"{name}: write the review date like '5 January 2027', or 'not yet reviewed'"
        ) from error
