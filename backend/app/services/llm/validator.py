"""Deterministic check of drafted claims against the stored values (Spec.md AI-2, AI-3).

The text itself is checked, not only the figures the model declares: every number must be a
declared figure that is right, attached to the period the sentence gives it, and described
with the right direction. Anything that cannot be checked is rejected. A strict checker loses
some good sentences; a lenient one would let a wrong figure through.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.schemas.catalogue import ObservationRow, SeriesObservations
from app.services.catalogue_data import label_frequency
from app.services.charts import with_unit
from app.services.llm.claims import Claim, Figure
from app.services.periods import MONTHS_PER_PERIOD, add_months, period_label
from app.services.transforms import DISPLAY_DECIMALS, round_to

_MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
_PERIOD = re.compile(rf"\b(?:{_MONTHS})(?: quarter)? \d{{4}}\b")
_BARE_MONTH = re.compile(rf"\b(?:{_MONTHS})\b")
_NUMBER = re.compile(r"-?\$?\d+(?:,\d{3})*(?:\.\d+)?")
# What may stand between a value and the period it belongs to, as in "4.8% in November 2026".
_ATTACHED = re.compile(r"\s*(?:recorded\s+)?(?:in|for|during|\()?\s*(?:the\s+)?")
_RELATIVE = re.compile(r"\b(?:a year earlier|the previous (?:month|quarter))\b", re.I)

_UP = (
    r"rose|risen|rise|rises|rising|increase|increases|increased|increasing|higher|grew|grown|"
    r"growth|growing|up|climbed|climbing|above"
)
_DOWN = (
    r"fell|fallen|fall|falls|falling|decrease|decreases|decreased|decreasing|decline|declines|"
    r"declined|declining|lower|down|dropped|dropping|drop|below"
)
_SAME = r"unchanged|the same"
_DIRECTION = re.compile(rf"\b(?:(?P<up>{_UP})|(?P<down>{_DOWN})|(?P<same>{_SAME}))\b", re.I)
_HIGHEST = re.compile(r"\b(?:highest|peak|peaked|maximum)\b", re.I)
_LOWEST = re.compile(r"\b(?:lowest|trough|minimum)\b", re.I)
_GAP = re.compile(r"\b(?:gaps?|missing|unavailable|no (?:values?|data|figures?))\b", re.I)
_RANGE = re.compile(r"\b(?:range|period) shown\b", re.I)

# Wording that is not allowed, by the reason given for rejecting it.
_BANNED = {
    "causal": r"because|due to|caus\w+|dr[io]ve[sn]?|driving|driver|led to|leads? to|leading to|"
    r"results?|resulted|resulting|owing to|thanks to|reflect\w*|amid|contribut\w+|helped|"
    r"in response to|explain\w*|impact\w*|effects?|affect\w*|boost\w*|push\w*|weigh\w*|"
    r"support\w*|attribut\w+|therefore|hence|consequently|following|as inflation|as rates",
    "predictive": r"will|would|could|should|might|may|likely|unlikely|expect\w*|forecast\w*|"
    r"outlook|suggest\w*|indicat(?:e|es|ed|ing)|signal\w*|predict\w*|set to|heading|poised",
    "evaluative": r"strong\w*|weak\w*|sharp\w*|significant\w*|notabl\w+|remarkabl\w+|robust|"
    r"healthy|concerning|worrying|dramatic\w*|surg\w+|plung\w+|soar\w*|tumbl\w+|good|bad|"
    r"improv\w+|worsen\w*|stable|stability|volatil\w+|modest\w*|slight\w*|stead\w+|marginal\w*|"
    r"considerabl\w+|substantial\w*|large\w*|small\w*|only|just|despite|rapid\w*|gradual\w*",
    "not checkable": r"close|eas(?:ed|ing)|recover\w*|rebound\w*|slip\w*|jump\w*|gain\w*|"
    r"lost|losing|revers\w+|continu\w+|remain\w*|since|consecutive|streak|average\w*|"
    r"record|ever|never|always|each|every|"
    r"throughout|most of|twice|doubl\w+|half|tripl\w+|upward|downward|trending|trended|contract\w*|"
    r"shr[aiu]nk\w*|expand\w*|high|low|about|around|nearly|almost|roughly|approximately|over half|"
    r"one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|several",
}
_BANNED_PATTERNS = {k: re.compile(rf"\b(?:{v})\b", re.I) for k, v in _BANNED.items()}


@dataclass(frozen=True)
class CheckedClaim:
    claim: Claim
    problems: tuple[str, ...]  # empty if every check passed

    @property
    def ok(self) -> bool:
        return not self.problems


@dataclass(frozen=True)
class Change:
    direction: str  # up, down or same
    size: str | None  # as it must be written, or None when a size has no clear meaning


@dataclass(frozen=True)
class _Mention:
    start: int
    end: int
    period: date | None  # None if the label is not one of the periods shown


def compare(now: ObservationRow, before: ObservationRow, unit: str) -> Change:
    """The change between two values, computed as in the rest of a brief (brief_text.py).

    Per cent values are compared in percentage points, as displayed. Indexes and levels are
    compared as a % change.
    """
    if unit.startswith("%"):
        difference = Decimal(now.display_value) - Decimal(before.display_value)
        amount = abs(difference)
        size: str | None = f"{amount} percentage points"
    else:
        a, b = Decimal(now.value or 0), Decimal(before.value or 0)
        difference = a - b
        # A % change from zero or a negative value has no clear meaning.
        amount = abs(round_to((a / b - 1) * 100, DISPLAY_DECIMALS)) if b > 0 else Decimal(0)
        size = f"{amount}%"
    direction = "up" if difference > 0 else "down" if difference < 0 else "same"
    # "0.0% lower" would puzzle a reader, so a size that rounds to zero is not stated.
    return Change(direction, size if amount else None)


def missing_periods(data: SeriesObservations) -> dict[str, date]:
    """Periods inside the range with no value, whether stored as null or never published."""
    have = {r.period_start for r in data.observations if r.value is not None}
    frequency = data.series.frequency
    day, last = data.observations[0].period_start, data.observations[-1].period_start
    out = {}
    while day <= last:
        if day not in have:
            out[period_label(day, label_frequency(data.series.id, frequency))] = day
        day = add_months(day, MONTHS_PER_PERIOD[frequency])
    return out


def check_draft(claims: Iterable[Claim], data: SeriesObservations) -> list[CheckedClaim]:
    checker = _Checker(data)
    return [CheckedClaim(c, tuple(checker.problems(c))) for c in claims]


class _Checker:
    def __init__(self, data: SeriesObservations) -> None:
        self.unit = data.unit
        self.step = MONTHS_PER_PERIOD[data.series.frequency]
        self.rows = {r.period_start: r for r in data.observations if r.value is not None}
        self.gaps = missing_periods(data)
        self.labels = {r.period_label: r.period_start for r in data.observations} | self.gaps
        self.name = data.series.name
        self.measure = data.subtitle
        # A number in the name, as in "10-year bond yield", is not a figure.
        self.name_terms = [self.name, *re.findall(r"\d+-\w+", self.name)]
        figures = [Decimal(r.display_value) for r in self.rows.values()]
        self.extremes = {"highest": max(figures), "lowest": min(figures)} if figures else {}

    def problems(self, claim: Claim) -> list[str]:
        text = claim.text.replace("\u2212", "-").replace("\u00a0", " ").replace("\u2011", "-")
        for term in self.name_terms:  # blanked out, so that every position stays the same
            text = re.sub(
                rf"(?<!\w){re.escape(term)}\b", lambda m: "_" * len(m[0]), text, flags=re.I
            )
        if self.unit.startswith("%"):
            # "Growth was 0.3%" names what is measured, and does not say that it rose.
            text = re.sub(r"\bgrowth\b", "_" * 6, text, flags=re.I)
        if "average" in self.measure.lower():  # as in a monthly average of daily rates
            text = re.sub(r"\baveraged?\b", lambda m: "_" * len(m[0]), text, flags=re.I)
        found = self._wording(text)
        if not claim.figures:
            found.append("no figure to check")
        facts = []
        for figure in claim.figures:
            fact, problem = self._figure(figure)
            if problem:
                found.append(problem)
            else:
                facts.append((figure, fact))
        if found:
            return found
        return self._text(text, facts)

    def _wording(self, text: str) -> list[str]:
        plain = _PERIOD.sub(" ", text)
        out = []
        if month := _BARE_MONTH.search(plain):
            out.append(f"month without a year: {month.group()!r}")
        if not self.gaps and (gap := _GAP.search(plain)):
            out.append(f"mentions a gap, but there is none: {gap.group()!r}")
        for reason, pattern in _BANNED_PATTERNS.items():
            if match := pattern.search(plain):
                out.append(f"{reason} wording: {match.group()!r}")
        return out

    def _row(self, period: str) -> ObservationRow | None:
        day = self.labels.get(period)
        return self.rows.get(day) if day else None

    def _figure(self, figure: Figure) -> tuple[Change | None, str | None]:
        """Check a declared figure against the data, before looking at the sentence."""
        row = self._row(figure.period)
        if row is None:
            return None, f"no value for period {figure.period!r}"
        if figure.kind == "change":
            before = self._row(figure.compared_with)
            if before is None:
                return None, f"no value for period {figure.compared_with!r}"
            if before.period_start >= row.period_start:
                return None, "a change must compare with an earlier period"
            change = compare(row, before, self.unit)
            if figure.shown and _normal(figure.shown) != change.size:
                return None, f"change shown as {figure.shown!r}, but it is {change.size!r}"
            return change, None
        value = with_unit(row.display_value, self.unit)
        # "179.3 thousand" will do for "179.3 thousand vacancies", as the series is named.
        if _normal(figure.shown) not in (value, _short(value)):
            return None, f"{row.period_label} shown as {figure.shown!r}, but it is {value!r}"
        if figure.kind != "value" and Decimal(row.display_value) != self.extremes[figure.kind]:
            return None, f"{row.period_label} is not the {figure.kind} value"
        return None, None

    def _text(self, text: str, facts: list[tuple[Figure, Change | None]]) -> list[str]:
        """Check that the sentence says what its figures say."""
        mentions = [
            _Mention(m.start(), m.end(), self.labels.get(m.group())) for m in _PERIOD.finditer(text)
        ]
        if any(m.period is None for m in mentions):
            return ["mentions a period outside the range shown"]
        numbers = [
            m
            for m in _NUMBER.finditer(text)
            if not any(p.start <= m.start() < p.end for p in mentions)
        ]
        out: list[str] = []
        unused = list(facts)
        for i, number in enumerate(numbers):
            limit = numbers[i + 1].start() if i + 1 < len(numbers) else len(text)
            fits = [
                f
                for f in facts
                if (f[0].shown and _starts_with(text, number.start(), _normal(f[0].shown)))
                # The noun of a unit in thousands may be left out.
                or (
                    f[0].kind != "change"
                    and " thousand " in f[0].shown
                    and _starts_with(text, number.start(), _short(_normal(f[0].shown)))
                )
            ]
            fact = next((f for f in fits if self._placed(text, number, limit, mentions, f)), None)
            if fact is None:
                why = "is not tied to the right period or direction" if fits else "is not declared"
                out.append(f"figure {number.group()!r} {why}")
            else:
                # One number may be declared twice, as a value and as the highest value.
                same = (fact[0].kind == "change", fact[0].shown, fact[0].period)
                unused = [
                    f for f in unused if (f[0].kind == "change", f[0].shown, f[0].period) != same
                ]
        for figure, _ in unused:
            # A correct value that is declared but not written does no harm. The others matter: they
            # are what allows words such as "highest" and "higher".
            if figure.shown and figure.kind != "value":
                out.append(f"figure {figure.shown!r} is not in the text")
        return out + self._directions(text, mentions, facts) + self._extremes(text, facts)

    def _placed(
        self,
        text: str,
        number: re.Match[str],
        limit: int,
        mentions: list[_Mention],
        fact: tuple[Figure, Change | None],
    ) -> bool:
        figure, change = fact
        shown = _normal(figure.shown)
        if not _starts_with(text, number.start(), shown):
            shown = _short(shown)
        end = number.start() + len(shown)
        period = self.labels[figure.period]
        if change is None:
            return _attached_period(text, number.start(), end, limit, mentions) == period
        # The nearest direction word describes the change.
        words = sorted(
            _DIRECTION.finditer(text),
            key=lambda w: (
                number.start() - w.end() if w.end() <= number.start() else w.start() - end
            ),
        )
        if not words or words[0].lastgroup != change.direction:
            return False
        # Whatever it is compared with straight afterwards must be this change's periods.
        earlier = self.labels[figure.compared_with]
        named = {m.period for m in mentions if end <= m.start < limit}
        named |= {self._relative(m.group(), period) for m in _RELATIVE.finditer(text, end, limit)}
        return named <= {period, earlier}

    def _relative(self, phrase: str, period: date) -> date:
        return add_months(period, -12 if "year" in phrase.lower() else -self.step)

    def _directions(
        self, text: str, mentions: list[_Mention], facts: list[tuple[Figure, Change | None]]
    ) -> list[str]:
        """Every "rose" needs a rise in the data, between periods that the sentence names."""
        out = []
        changes = [(f, c) for f, c in facts if c is not None]
        said = {w.lastgroup for w in _DIRECTION.finditer(text)}
        known = {c.direction for _, c in changes}
        out += [f"says {d!r} without a matching change" for d in sorted(filter(None, said - known))]
        named = {m.period for m in mentions}
        for figure, change in changes:
            period = self.labels[figure.period]
            relative = {self._relative(m.group(), period) for m in _RELATIVE.finditer(text)}
            if period not in named or self.labels[figure.compared_with] not in (named | relative):
                out.append("a change does not name both of its periods")
            if change.direction not in said:
                out.append(f"a change is {change.direction!r}, but the text does not say so")
        return out

    def _extremes(self, text: str, facts: list[tuple[Figure, Change | None]]) -> list[str]:
        out = []
        kinds = {f.kind for f, _ in facts}
        for kind, pattern in (("highest", _HIGHEST), ("lowest", _LOWEST)):
            if bool(pattern.search(text)) != (kind in kinds):
                out.append(f"{kind!r} in the text and in the figures do not agree")
            elif kind in kinds and not _RANGE.search(text):
                out.append(f"{kind!r} without saying it is in the range shown")
        return out


def _normal(shown: str) -> str:
    text = shown.strip().replace("\u2212", "-").replace("\u00a0", " ")
    return re.sub(r"percentage point$", "percentage points", text)


def _short(value: str) -> str:
    return re.sub(r"( thousand) .+$", r"\1", value)


def _starts_with(text: str, position: int, shown: str) -> bool:
    """Whether `shown` is written at `position`, and is not part of a longer figure."""
    if shown.endswith("percentage points"):
        shown = shown.removesuffix("s")
    if not text.startswith(shown, position):
        return False
    rest = text[position + len(shown) :]
    return not re.match(r"[\d%]|[.,]\d", rest)


def _attached_period(
    text: str, start: int, end: int, limit: int, mentions: list[_Mention]
) -> date | None:
    """The period a value belongs to: the one straight after it, or else the last one before."""
    after = next((m for m in mentions if end <= m.start < limit), None)
    if after and _ATTACHED.fullmatch(text, end, after.start):
        return after.period
    before = [m for m in mentions if m.end <= start]
    return before[-1].period if before else None
