"""Reading the schools file, checking readings and the blind test. Synthetic values, no network."""

import csv
import json
from dataclasses import replace
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy.orm import Session, sessionmaker

from app import compare_schools
from app.compare_schools import (
    add_rating_rows,
    hide_names,
    main,
    make_jobs,
    rating_sheet,
    read_ratings,
    run_jobs,
    score,
)
from app.config import Settings
from app.schemas.catalogue import SeriesObservations
from app.services.llm.claims import Reading
from app.services.llm.client import DraftingError
from app.services.llm.drafting import series_input
from app.services.llm.readings import (
    CheckedReading,
    check_reading,
    draft_reading,
    reading_prompt,
)
from app.services.llm.schools import Guide, School, SchoolsFileError, load_guide, parse_guide
from app.services.series import get_observations
from tests.conftest import store_values
from tests.test_llm_drafting import fake_client

GUIDE_TEXT = """# Schools

## 1. Rules for every reading

- **R-1.** Use only the figures supplied.

**Data EconBrief does not hold,** which limits schools: money.

---

## 2. Monetarist

**ID prefix:** MON · **Reviewed on:** 5 January 2027

**Main limitation:** a reading that uses MON-1 to MON-2 is never more than "Partly consistent".

### Tenets

- **MON-1** Money matters. [A] · `core` · `verified`
- **MON-2** Rules are best. [A] · `contested` · `verified`
- **MON-3** Rates mislead. [A] · `core` · `verified`
- **MON-4** Not checked. [A] · `core` · `partly verified`

---

## 3. Classical

**ID prefix:** CLA · **Reviewed on:** not yet reviewed

- **CLA-1** Prices settle. [B] · `core` · `verified`

---

## 4. Sources
"""

GOOD: dict[str, Any] = {
    "observation": "The rate was 4.1% in March 2026.",
    "interpretation": "A monetarist reading would be that rates may mislead (MON-3).",
    "tenets": ["MON-3"],
    "limitations": "Money growth is not held.",
    "would_weaken": "A fall in inflation.",
    "strength": "Partly consistent",
    "strength_reason": "The fit does not show the mechanism.",
}
CONTROL = GOOD | {"interpretation": "A general reading would be that rates may fit.", "tenets": []}


@pytest.fixture
def guide() -> Guide:
    return parse_guide(GUIDE_TEXT)


@pytest.fixture
def mon(guide: Guide) -> School:
    return guide.schools["MON"]


@pytest.fixture
def series(seeded_factory: sessionmaker[Session]) -> dict[str, SeriesObservations]:
    with seeded_factory.begin() as s:
        values = [(date(2026, 1, 1), "4.3"), (date(2026, 3, 1), "4.1")]
        store_values(s, "unemployment-rate-sa", values, datetime(2026, 4, 1, tzinfo=UTC))
    with seeded_factory() as s:
        data = get_observations(s, "unemployment-rate-sa", date(2026, 1, 1), None)
    return {data.series.name: data}


def test_the_real_file_has_the_expected_form() -> None:
    guide = load_guide()
    assert len(guide.schools) == 9
    for school in guide.schools.values():
        assert school.usable_ids
        assert school.name.lower() not in hide_names(f"A {school.name} reading").lower()
    assert guide.schools["AST"].capped == {"AST-4", "AST-5", "AST-6"}
    assert guide.schools["MON"].capped == {"MON-1"}


def test_schools_are_read(guide: Guide, mon: School) -> None:
    assert mon.reviewed_on == date(2027, 1, 5)
    assert guide.schools["CLA"].reviewed_on is None
    assert mon.capped == {"MON-1", "MON-2"}
    assert mon.tenets["MON-2"].standing == "contested"


def test_a_tenet_that_is_not_verified_is_withheld(guide: Guide, mon: School) -> None:
    assert mon.usable_ids == {"MON-1", "MON-2", "MON-3"}
    prompt = reading_prompt(guide, mon)
    assert "Rates mislead" in prompt and "Use only the figures supplied" in prompt
    assert "MON-4" not in prompt and "Prices settle" not in prompt


def test_the_control_is_told_of_missing_data_but_no_tenets(guide: Guide) -> None:
    prompt = reading_prompt(guide, None)
    assert "does not hold" in prompt and "MON-" not in prompt


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("`core` · `verified`\n- **MON-2**", "`core`\n- **MON-2**", "MON-1: the two labels"),
        ("`contested`", "`disputed`", "MON-2: the two labels"),
        ("**CLA-1**", "**MON-1**", "wrong school"),
        ("**MON-2** Rules", "**MON-1** Rules", "repeated"),
        ("5 January 2027", "soon", "review date"),
        ("CLA · **Rev", "MON · **Rev", "wrong school"),
        ("a reading that uses", "MON-9 and", "mentions MON-9"),
        ("a reading that uses", "MON-4 and", "MON-4 is not verified"),
        ("**ID prefix:** CLA", "**Prefix:** CLA", "no line with the ID prefix"),
        ("**Data EconBrief does not hold,**", "Data", "do not list the data"),
        ("Rules for every reading", "Rules", "Expected the rules"),
        ("- **CLA-1**", "- CLA", "no tenets"),
    ],
)
def test_a_slip_in_the_file_is_an_error(old: str, new: str, message: str) -> None:
    assert old in GUIDE_TEXT
    with pytest.raises(SchoolsFileError, match=message):
        parse_guide(GUIDE_TEXT.replace(old, new, 1))


def test_a_good_reading_passes(mon: School, series: dict[str, SeriesObservations]) -> None:
    content = series_input(series)
    assert check_reading(Reading.model_validate(GOOD), mon, content) == []
    assert check_reading(Reading.model_validate(CONTROL), None, content) == []


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        ({"limitations": " "}, "empty part: limitations"),
        ({"observation": "The rate was 9.9% in March 2026."}, "figure not supplied: 9.9"),
        ({"observation": "It was 4.1% in June 2026."}, "period not supplied: June 2026"),
        ({"tenets": ["MON-3", "CLA-1"]}, "not a usable tenet of this school: CLA-1"),
        ({"interpretation": "It may fit (MON-4)."}, "not a usable tenet of this school: MON-4"),
        ({"interpretation": "It may fit."}, "the interpretation cites no tenet"),
        ({"interpretation": "It may fit (MON-1, MON-3)."}, "cited but not listed: MON-1"),
        ({"tenets": ["MON-3", "MON-1"]}, "listed but not cited: MON-1"),
        ({"strength_reason": "Inflation will fall."}, "forecast: will"),
        ({"strength_reason": "The RBA should cut."}, "policy advice: RBA should"),
        ({"strength_reason": "Prices rose because of money."}, "unhedged cause: because"),
        (
            {
                "interpretation": "It may fit (MON-1).",
                "tenets": ["MON-1"],
                "strength": "Consistent",
            },
            "too strong for MON-1",
        ),
        (
            {"interpretation": "It may fit (MON-2).", "tenets": ["MON-2"]},
            "does not say that MON-2 is contested",
        ),
    ],
)
def test_problems_are_found(
    change: dict[str, Any],
    problem: str,
    mon: School,
    series: dict[str, SeriesObservations],
) -> None:
    reading = Reading.model_validate(GOOD | change)
    assert problem in check_reading(reading, mon, series_input(series))


def test_no_clear_reading_needs_no_tenet(
    mon: School, series: dict[str, SeriesObservations]
) -> None:
    text = "This school offers no clear reading of these figures."
    change = {"interpretation": text, "tenets": [], "strength": "No clear reading"}
    assert check_reading(Reading.model_validate(GOOD | change), mon, series_input(series)) == []


def test_the_control_may_not_cite(series: dict[str, SeriesObservations]) -> None:
    found = check_reading(Reading.model_validate(GOOD), None, series_input(series))
    assert found == ["the control cites a tenet"]


def test_a_reading_is_requested_and_checked(
    guide: Guide, mon: School, series: dict[str, SeriesObservations]
) -> None:
    client, sent = fake_client(json.dumps(GOOD))
    checked = draft_reading(client, "maker/model", guide, mon, series)
    assert checked.problems == () and checked.prompt_version == "reading_v1"
    assert len(checked.input_hash) == len(checked.tenets_hash) == 64
    assert sent[0][1]["response_format"]["json_schema"]["schema"]["title"] == "Reading"
    client, _ = fake_client(json.dumps(CONTROL))
    assert draft_reading(client, "maker/model", guide, None, series).tenets_hash == ""


@pytest.mark.parametrize(
    ("text", "hidden"),
    [
        ("An Austrian reading would fit (AST-4, AST-5).", "[school] reading would fit."),
        ("A monetarist reading would fit.", "[school] reading would fit."),
        ("A general reading would fit.", "[school] reading would fit."),
        ("The New Keynesian view (NKE-1 to NKE-3) fits.", "[school] view fits."),
        ("Post-Keynesian economists say so.", "[school] say so."),
        ("Friedman\u2019s case and Say's Law", "[school] case and [school] Law"),
        ("Under MON-3, monetary policy lags.", "Under this view, monetary policy lags."),
    ],
)
def test_names_are_hidden(text: str, hidden: str) -> None:
    assert hide_names(text) == hidden


def _drafter(problem_for: str = "") -> compare_schools.Drafter:
    def draft(school: School | None, series: dict[str, SeriesObservations]) -> CheckedReading:
        client, _ = fake_client(json.dumps(GOOD if school else CONTROL))
        done = draft_reading(client, "m", parse_guide(GUIDE_TEXT), school, series)
        if school and school.prefix == problem_for:
            return replace(done, problems=("forecast: will",))
        return done

    return draft


def test_the_blind_test_from_drafts_to_score(
    tmp_path: Path, guide: Guide, series: dict[str, SeriesObservations]
) -> None:
    briefs = {"Labour market": series, "Inflation and prices": series}
    jobs = make_jobs(guide, [guide.schools["MON"]], briefs, "m")
    out, ratings = tmp_path / "readings.jsonl", tmp_path / "ratings.csv"
    lines = run_jobs(jobs, briefs, _drafter(), out, max_usd=1)
    assert len(lines) == 4
    assert len(run_jobs(jobs, briefs, _drafter(), out, max_usd=1)) == 4  # nothing is repeated
    assert len(out.read_text(encoding="utf-8").splitlines()) == 4

    sheet = rating_sheet(lines, ["Monetarist"])
    readings = sheet.split("---", 1)[1]
    assert "onetarist" not in readings and "MON-" not in readings
    assert all(x["id"] in readings for x in lines)

    add_rating_rows(ratings, lines)
    rows = read_ratings(ratings)
    assert [r["guess"] for r in rows] == [""] * 4
    school = {x["id"]: x["school"] for x in lines}
    with pytest.raises(ValueError, match="including the control"):
        score(lines, rows)
    for i, row in enumerate(rows):
        row["guess"] = "monetarist" if i else "None"
        row["usefulness"] = "4" if school[row["id"]] == "Monetarist" else "3"
    with ratings.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, ["id", "guess", "usefulness"])
        writer.writeheader()
        writer.writerows(rows)
    add_rating_rows(ratings, lines)
    assert read_ratings(ratings) == rows  # ratings already made are kept
    result = score(lines, rows)
    assert "+1.00" in result and "1 time in 2" in result

    with pytest.raises(ValueError, match="1 to 5"):
        score(lines, [rows[0] | {"usefulness": "6"}])
    with pytest.raises(ValueError, match="not a school"):
        score(lines, [rows[0] | {"guess": "Stoic"}])
    with pytest.raises(ValueError, match="no such reading"):
        score(lines, [rows[0] | {"id": "ZZZ"}])


def test_failed_readings_are_left_out_and_errors_are_kept(
    tmp_path: Path, guide: Guide, series: dict[str, SeriesObservations]
) -> None:
    briefs = {"Labour market": series}
    jobs = make_jobs(guide, [guide.schools["MON"]], briefs, "m")
    lines = run_jobs(jobs, briefs, _drafter("MON"), tmp_path / "a.jsonl", max_usd=1)
    [failed] = [x["id"] for x in lines if x["problems"]]
    assert failed not in rating_sheet(lines, ["Monetarist"])
    assert "1 readings failed a check" in compare_schools.draft_summary(lines)

    def broken(school: School | None, series: Any) -> CheckedReading:
        raise DraftingError("no answer", 0.6)

    lines = run_jobs(jobs, briefs, broken, tmp_path / "b.jsonl", max_usd=0.5, workers=1)
    assert len(lines) == 1 and lines[0]["error"] == "no answer"  # stopped at the limit


def test_ids_change_with_the_guidance(guide: Guide, series: dict[str, SeriesObservations]) -> None:
    briefs = {"Labour market": series}
    changed = parse_guide(GUIDE_TEXT.replace("Rates mislead", "Rates may mislead"))
    before, after = (make_jobs(g, [g.schools["MON"]], briefs, "m") for g in (guide, changed))
    assert before[0].id == after[0].id  # the control's guidance is the same
    assert before[1].id != after[1].id


@pytest.fixture
def cli(monkeypatch: pytest.MonkeyPatch, series: dict[str, SeriesObservations]) -> None:
    monkeypatch.setattr(compare_schools, "load_guide", lambda: parse_guide(GUIDE_TEXT))
    monkeypatch.setattr(compare_schools, "load_briefs", lambda _: {"Labour market": series})


@pytest.mark.usefixtures("cli")
def test_a_dry_run_only_writes_prompts(tmp_path: Path) -> None:
    assert main(["--dry-run", "--out", str(tmp_path)]) == 0
    names = {p.name for p in (tmp_path / "prompts").iterdir()}
    assert names == {"CONTROL.md", "MON.md", "CLA.md", "figures - Labour market.json"}
    assert not (tmp_path / "readings.jsonl").exists()


@pytest.mark.usefixtures("cli")
def test_a_school_that_is_not_reviewed_is_never_drafted(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    def no_client(_: str) -> None:
        raise AssertionError("called a model")

    monkeypatch.setattr(compare_schools, "make_client", no_client)
    assert main(["--max-usd", "1", "--schools", "cla", "--out", str(tmp_path)]) == 1
    assert "Set a 'Reviewed on' date" in capsys.readouterr().err
    assert main(["--max-usd", "1", "--schools", "XXX", "--out", str(tmp_path)]) == 1
    assert "No such school: XXX" in capsys.readouterr().err


@pytest.mark.usefixtures("cli")
def test_drafting_writes_the_sheet_and_ratings(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    client, sent = fake_client(json.dumps(GOOD))
    settings = Settings(_env_file=None, openrouter_api_key="test")
    monkeypatch.setattr(compare_schools, "get_settings", lambda: settings)
    monkeypatch.setattr(compare_schools, "make_client", lambda _: client)
    assert main(["--max-usd", "1", "--out", str(tmp_path)]) == 0
    assert len(sent) == 2  # the control and the one reviewed school
    # The control cited a tenet, so only the school's reading can be rated.
    assert len(read_ratings(tmp_path / "ratings.csv")) == 1
    assert "Checks failed: the control cites a tenet" in capsys.readouterr().out
    assert main(["--score", "--out", str(tmp_path)]) == 1
