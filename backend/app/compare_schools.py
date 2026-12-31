"""Test possible readings before building them into the app (Spec.md LENS-2).

Each school, and a control with no school, reads the same briefs. You then rate the readings
without knowing which is which: guess the school, and score how useful the reading is.
Only schools with a review date in docs/Economic_schools.md are drafted.

Usage (from backend/):
    uv run python -m app.compare_schools --dry-run        # write the prompts, call nothing
    uv run python -m app.compare_schools --max-usd 1      # draft: calls OpenRouter, costs money
    uv run python -m app.compare_schools --score          # after filling in ratings.csv

Do not open readings.jsonl before you have finished rating: it names the schools.
"""

import argparse
import csv
import hashlib
import json
import re
import sys
import threading
from collections import defaultdict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from statistics import mean
from typing import Any

from sqlalchemy.orm import Session

from app.compare_models import read_lines
from app.config import REPO_ROOT, get_settings
from app.db import make_engine, make_session_factory
from app.schemas.catalogue import SeriesObservations
from app.services.llm.claims import Reading
from app.services.llm.client import DraftingError, make_client
from app.services.llm.drafting import series_input
from app.services.llm.readings import CheckedReading, draft_reading, reading_prompt
from app.services.llm.schools import TENET_ID, Guide, School, load_guide
from app.services.series import get_observations
from app.services.transforms import Transformation

CONTROL = "None"
_START = date(2021, 12, 1)
_YEAR = Transformation.YEAR_EARLIER
_LEVEL = Transformation.LEVEL

# One brief for each theme, with the figures that the schools' sections ask for.
BRIEFS: dict[str, list[tuple[str, Transformation]]] = {
    "Inflation and prices": [
        ("cpi-headline-yy-q", _LEVEL),
        ("cpi-trimmed-mean-yy-q", _LEVEL),
        ("ppi-final-demand-yy-q", _LEVEL),
        ("wpi-yy-q", _LEVEL),
        ("gdp-nominal-sa", _YEAR),
        ("gdp-real-level-sa", _YEAR),
    ],
    "Labour market": [
        ("unemployment-rate-sa", _LEVEL),
        ("underemployment-rate-sa", _LEVEL),
        ("participation-rate-sa", _LEVEL),
        ("wpi-yy-q", _LEVEL),
        ("cpi-headline-yy-q", _LEVEL),
    ],
    "Economic growth": [
        ("gdp-real-level-sa", _YEAR),
        ("gdp-per-capita-sa", _YEAR),
        ("household-consumption-sa", _YEAR),
        ("business-investment-sa", _YEAR),
        ("household-saving-ratio-sa", _LEVEL),
    ],
    "Interest rates": [
        ("cash-rate-target-m", _LEVEL),
        ("housing-rate-outstanding-m", _LEVEL),
        ("cpi-headline-yy-q", _LEVEL),
        ("household-consumption-sa", _YEAR),
        ("business-investment-sa", _YEAR),
    ],
}

# Names that would give a school away. An article before the name goes too, as "an" is a clue.
_SCHOOL_NAMES = re.compile(
    r"\b(?:(?:an?|the)\s+)?(?:"
    r"general(?=\s+(?:reading|view))|"
    r"(?:(?:new|neo|post)[\s-]*)?(?:classicals?|keynes(?:ian(?:ism|s)?)?)|"
    r"marx(?:ists?|ism|ian)?|austrians?|monetaris(?:ts?|m)|real business cycle|"
    r"wicksellian|kaleckian|sraffian"
    r")\b(?:['\u2019]s)?(?:\s+(?:school|economics|economists?|tradition))?",
    re.I,
)
# Matched with capitals, as "say" is also a word.
_PEOPLE = re.compile(
    r"\b(?:Smith|Ricardo|Say|Malthus|Mises|Hayek|Böhm-Bawerk|Friedman|Brunner|Laidler|Wicksell|"
    r"Lucas|Sargent|Goodfriend|Kalecki|Sraffa)\b(?:['\u2019]s)?"
)
_CITATION = re.compile(r"\s*[(\[](?:\s*(?:[A-Z]{3}-\d+|to|and|,|;)\s*)+[)\]]")

Series = dict[str, SeriesObservations]
Drafter = Callable[[School | None, Series], CheckedReading]


@dataclass(frozen=True)
class Job:
    school: School | None
    theme: str
    key: tuple[str, str, str, str, str]  # changes if the guidance, the figures or model change

    @property
    def id(self) -> str:
        """Unrelated to the school's name or order, and the same on every run."""
        return hashlib.sha256("|".join(self.key).encode()).hexdigest()[:6].upper()


def load_briefs(session: Session) -> dict[str, Series]:
    briefs: dict[str, Series] = {}
    for theme, wanted in BRIEFS.items():
        found = [get_observations(session, i, _START, None, t) for i, t in wanted]
        briefs[theme] = {data.series.name: data for data in found}
        if len(briefs[theme]) != len(wanted):
            raise ValueError(f"{theme}: two series have the same name")
    return briefs


def make_jobs(
    guide: Guide, schools: list[School], briefs: dict[str, Series], model: str
) -> list[Job]:
    jobs = []
    for theme, series in briefs.items():
        figures = hashlib.sha256(series_input(series).encode()).hexdigest()
        for school in [None, *schools]:
            prompt = hashlib.sha256(reading_prompt(guide, school).encode()).hexdigest()
            name = school.name if school else CONTROL
            jobs.append(Job(school, theme, (name, theme, model, prompt, figures)))
    return jobs


def run_jobs(
    jobs: list[Job],
    briefs: dict[str, Series],
    drafter: Drafter,
    out: Path,
    max_usd: float,
    workers: int = 8,
) -> list[dict[str, Any]]:
    """Make every reading not yet in `out`, until the file's total cost reaches `max_usd`."""
    lines = read_lines(out)
    done = {x["id"] for x in lines if not x["error"]}
    spent = sum(x["cost_usd"] for x in lines)
    lock = threading.Lock()

    def work(job: Job) -> None:
        nonlocal spent
        with lock:
            if spent >= max_usd:
                return
        line = _record(job, drafter, briefs[job.theme])
        with lock:
            spent += line["cost_usd"]
            lines.append(line)
            with out.open("a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(line, ensure_ascii=False) + "\n")

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for future in [pool.submit(work, j) for j in jobs if j.id not in done]:
            future.result()
    wanted = {j.id for j in jobs}
    return [x for x in lines if x["id"] in wanted]


def _record(job: Job, drafter: Drafter, series: Series) -> dict[str, Any]:
    line: dict[str, Any] = {
        "id": job.id,
        "school": job.key[0],
        "theme": job.theme,
        "model": job.key[2],
    }
    try:
        checked = drafter(job.school, series)
    except DraftingError as error:
        return line | {"error": str(error), "cost_usd": error.cost_usd}
    return line | {
        "error": None,
        "cost_usd": checked.reply.cost_usd,
        "model_reported": checked.reply.model,
        "prompt_version": checked.prompt_version,
        "input_hash": checked.input_hash,
        "tenets_hash": checked.tenets_hash,
        "problems": list(checked.problems),
        "reading": checked.reading.model_dump(),
    }


def hide_names(text: str) -> str:
    """Take out the tenet IDs and the names of schools and economists."""
    text = TENET_ID.sub("this view", _CITATION.sub("", text))
    return _PEOPLE.sub("[school]", _SCHOOL_NAMES.sub("[school]", text))


def rating_sheet(lines: list[dict[str, Any]], schools: list[str]) -> str:
    out = [
        "# Rate the readings",
        "",
        "For each reading, fill in its row in `ratings.csv`:",
        "",
        f"- **guess**: the school you think wrote it: {', '.join(schools)}. "
        f"Write {CONTROL} if you think no school did.",
        "- **usefulness**: 1 (not useful) to 5 (very useful).",
        "",
        "Names of schools and economists are shown as [school], and tenet IDs are left out.",
    ]
    for line in _to_rate(lines):
        reading = Reading.model_validate(line["reading"])
        parts = {
            "Observation": reading.observation,
            "Interpretation": reading.interpretation,
            "Limitations": reading.limitations,
            "What would weaken it": reading.would_weaken,
            "Strength": f"{reading.strength}. {reading.strength_reason}",
        }
        out += ["", "---", "", f"## {line['id']} · {line['theme']}"]
        for title, text in parts.items():
            out += ["", f"**{title}:** {hide_names(text)}"]
    return "\n".join(out) + "\n"


def _to_rate(lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Readings that passed every check, as the app would show no others. The ID mixes them."""
    return sorted((x for x in lines if not x["error"] and not x["problems"]), key=lambda x: x["id"])


def add_rating_rows(path: Path, lines: list[dict[str, Any]]) -> None:
    """Add a blank row for each new reading, leaving every rating already made."""
    done = {row["id"] for row in read_ratings(path)}
    new = [x["id"] for x in _to_rate(lines) if x["id"] not in done]
    exists = path.exists()
    with path.open("a", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        if not exists:
            writer.writerow(["id", "guess", "usefulness"])
        writer.writerows([i, "", ""] for i in new)


def read_ratings(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def score(lines: list[dict[str, Any]], ratings: list[dict[str, str]]) -> str:
    """For each school: how often it was recognised, and its usefulness beside the control's."""
    by_id = {x["id"]: x for x in lines if not x["error"]}
    names = {x["school"] for x in by_id.values()}
    known = {n.casefold(): n for n in names | {s.name for s in load_guide().schools.values()}}
    rated: dict[str, list[tuple[bool, int]]] = defaultdict(list)
    for row in ratings:
        guess, useful = (row["guess"] or "").strip(), (row["usefulness"] or "").strip()
        if not guess and not useful:
            continue
        if row["id"] not in by_id:
            raise ValueError(f"{row['id']}: no such reading")
        if guess.casefold() not in known:
            raise ValueError(f"{row['id']}: '{guess}' is not a school in the list")
        if useful not in {"1", "2", "3", "4", "5"}:
            raise ValueError(f"{row['id']}: usefulness must be a whole number from 1 to 5")
        school = by_id[row["id"]]["school"]
        rated[school].append((known[guess.casefold()] == school, int(useful)))
    if CONTROL not in rated:
        raise ValueError("Rate at least one of each kind first, including the control")
    base = mean(u for _, u in rated[CONTROL])
    out = [f"{'school':18}{'rated':>6}{'recognised':>12}{'usefulness':>12}{'against control':>17}"]
    for school in sorted(rated, key=lambda s: (s == CONTROL, s)):
        rows = rated[school]
        useful_mean = mean(u for _, u in rows)
        gap = "" if school == CONTROL else f"{useful_mean - base:+.2f}"
        out.append(
            f"{school:18}{len(rows):>6}{sum(ok for ok, _ in rows):>7} of {len(rows)}"
            f"{useful_mean:>12.2f}{gap:>17}"
        )
    out.append(f"Guessing at random would be right about 1 time in {len(names)}.")
    return "\n".join(out)


def draft_summary(lines: list[dict[str, Any]]) -> str:
    """Totals only: nothing here says which reading came from which school."""
    good = [x for x in lines if not x["error"]]
    failed = [x for x in good if x["problems"]]
    kinds = sorted({p.split(":")[0] for x in failed for p in x["problems"]})
    out = [
        f"{len(good)} readings drafted, {len(lines) - len(good)} failed requests. "
        f"{len(failed)} readings failed a check and are left out of the sheet.",
        f"Total cost: US${sum(x['cost_usd'] for x in lines):.2f}",
    ]
    if kinds:
        out.insert(1, f"Checks failed: {'; '.join(kinds)}")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Draft and score readings by school.")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--dry-run", action="store_true", help="write the prompts, call nothing")
    action.add_argument("--max-usd", type=float, help="draft, and stop at this total cost")
    action.add_argument("--score", action="store_true", help="score the filled-in ratings")
    parser.add_argument("--schools", nargs="+", metavar="ID", help="ID prefixes (default: all)")
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "data" / "school-comparison")
    args = parser.parse_args(argv)
    try:
        return _run(args)
    except ValueError as error:  # includes a badly formed schools file
        print(error, file=sys.stderr)
        return 1


def _run(args: argparse.Namespace) -> int:
    readings, ratings = args.out / "readings.jsonl", args.out / "ratings.csv"
    if args.score:
        print(score(read_lines(readings), read_ratings(ratings)))
        return 0

    guide = load_guide()
    chosen = [p.upper() for p in args.schools or guide.schools]
    if unknown := set(chosen) - guide.schools.keys():
        raise ValueError(f"No such school: {', '.join(sorted(unknown))}")
    schools = [guide.schools[p] for p in chosen]
    if not args.dry_run:
        waiting = [s.name for s in schools if s.reviewed_on is None]
        schools = [s for s in schools if s.reviewed_on is not None]
        if waiting:
            print(f"Not reviewed, so not drafted: {', '.join(waiting)}", file=sys.stderr)
        if not schools:
            raise ValueError("Set a 'Reviewed on' date in docs/Economic_schools.md first")

    settings = get_settings()
    engine = make_engine(settings.database_url)
    try:
        with make_session_factory(engine)() as session:
            briefs = load_briefs(session)
    finally:
        engine.dispose()

    args.out.mkdir(parents=True, exist_ok=True)
    if args.dry_run:
        folder = args.out / "prompts"
        folder.mkdir(exist_ok=True)
        for school in [None, *schools]:
            name = school.prefix if school else "CONTROL"
            (folder / f"{name}.md").write_text(reading_prompt(guide, school), encoding="utf-8")
        for theme, series in briefs.items():
            path = folder / f"figures - {theme}.json"
            path.write_text(series_input(series), encoding="utf-8")
        print(f"Wrote the prompts to {folder}. Nothing was sent.")
        return 0

    key = settings.openrouter_api_key
    if key is None or not key.get_secret_value():
        raise ValueError("Set OPENROUTER_API_KEY in .env first.")
    client, model = make_client(key.get_secret_value()), settings.llm_model
    lines = run_jobs(
        make_jobs(guide, schools, briefs, model),
        briefs,
        lambda school, series: draft_reading(client, model, guide, school, series),
        readings,
        args.max_usd,
    )
    sheet = rating_sheet(lines, sorted(s.name for s in schools))
    (args.out / "rating-sheet.md").write_text(sheet, encoding="utf-8")
    add_rating_rows(ratings, lines)
    print(draft_summary(lines))
    print(f"Rate them in {ratings}, reading {args.out / 'rating-sheet.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
