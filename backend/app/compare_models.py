"""Compare models at drafting "What the data shows", on stored data (Tech_stack.md T2).

Each model drafts the same briefs with the same prompt, and the claim checker scores them.
This calls OpenRouter and costs money: it stops starting new drafts at --max-usd. Results are
added to the --out file, and drafts already in it are not repeated.

Usage (from backend/):
    uv run python -m app.compare_models --max-usd 1 --runs 1
"""

import argparse
import json
import sys
import threading
from collections import defaultdict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from statistics import median
from typing import Any

from app.config import REPO_ROOT, get_settings
from app.db import make_engine, make_session_factory
from app.schemas.catalogue import SeriesObservations
from app.services.llm.client import DraftingError, make_client
from app.services.llm.drafting import PROMPT_VERSION, CheckedDraft, draft_section
from app.services.series import get_observations
from app.services.transforms import Transformation

MODELS = [
    "anthropic/claude-sonnet-5.6",
    "openai/gpt-6.2-sol",
    "google/gemini-4-neon",
    "openai/gpt-6.1-terra",
    "anthropic/claude-haiku-5.5",
    "deepseek/deepseek-v4.1-flash-1214",
]


@dataclass(frozen=True)
class Case:
    series_id: str
    start: date
    end: date | None = None
    transform: Transformation = Transformation.LEVEL


_FIVE_YEARS = date(2021, 12, 1)
# Three for each theme, covering rates, indexes, levels, % changes and gaps. Ends are fixed only
# where the case is about a past period.
CASES = [
    Case("gdp-real-level-sa", _FIVE_YEARS, transform=Transformation.PREVIOUS_PERIOD),
    Case("gdp-per-capita-sa", date(2016, 9, 1)),
    Case("household-saving-ratio-sa", date(2016, 9, 1)),
    Case("cpi-headline-yy-q", date(2016, 9, 1)),
    Case("cpi-food-index-q", _FIVE_YEARS),
    Case("cpi-headline-index-m", date(2024, 4, 1), transform=Transformation.YEAR_EARLIER),
    Case("unemployment-rate-sa", _FIVE_YEARS),
    Case("employment-sa", _FIVE_YEARS),
    # The survey was suspended in 2008 and 2009.
    Case("job-vacancies-sa", date(2006, 2, 1), date(2011, 12, 1)),
    Case("cash-rate-target-m", _FIVE_YEARS),
    Case("housing-rate-standard-m", _FIVE_YEARS),
    Case("govt-bond-10y-m", _FIVE_YEARS),
]

Drafter = Callable[[str, SeriesObservations], CheckedDraft]


def record(model: str, case: Case, run: int, drafter: Drafter, data: SeriesObservations) -> Any:
    """Draft once, and describe the result as a line of the output file."""
    line: dict[str, Any] = {
        "model": model,
        "case": case.series_id,
        "run": run,
        "prompt_version": PROMPT_VERSION,
    }
    try:
        draft = drafter(model, data)
    except DraftingError as error:
        return line | {"error": str(error), "cost_usd": error.cost_usd}
    return line | {
        "error": None,
        "cost_usd": draft.reply.cost_usd,
        "seconds": round(draft.reply.seconds, 1),
        "input_tokens": draft.reply.input_tokens,
        "output_tokens": draft.reply.output_tokens,
        "input_hash": draft.input_hash,
        "text": draft.text,
        "claims": [c.claim.model_dump() | {"problems": list(c.problems)} for c in draft.claims],
    }


def read_lines(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def run_comparison(
    drafter: Drafter,
    data: dict[Case, SeriesObservations],
    models: list[str],
    runs: int,
    out: Path,
    max_usd: float,
    workers: int = 12,
) -> list[dict[str, Any]]:
    """Make every draft not yet in `out`, until the file's total cost reaches `max_usd`."""
    lines = read_lines(out)
    done = {(x["model"], x["case"], x["run"]) for x in lines if not x["error"]}
    spent = sum(x["cost_usd"] for x in lines)
    lock = threading.Lock()

    def work(model: str, case: Case, run: int) -> None:
        nonlocal spent
        with lock:
            if spent >= max_usd:
                return
        line = record(model, case, run, drafter, data[case])
        with lock:
            spent += line["cost_usd"]
            lines.append(line)
            with out.open("a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(line, ensure_ascii=False) + "\n")

    # Run by run, so that if the money runs out every model has been treated alike.
    jobs = [(m, c, r) for r in range(1, runs + 1) for c in data for m in models]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for future in [
            pool.submit(work, m, c, r) for m, c, r in jobs if (m, c.series_id, r) not in done
        ]:
            future.result()
    return lines


def summary(lines: list[dict[str, Any]]) -> str:
    """One row for each model: how many claims passed, and what the drafts cost."""
    by_model: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for line in lines:
        by_model[line["model"]].append(line)
    out = [
        f"{'model':36}{'drafts':>7}{'errors':>7}{'claims':>7}{'passed':>8}"
        f"{'wording':>8}{'median s':>9}{'US c/draft':>11}"
    ]
    for model, group in by_model.items():
        good = [x for x in group if not x["error"]]
        claims = [c for x in good for c in x["claims"]]
        passed = sum(not c["problems"] for c in claims)
        # Causal or predictive wording rules a model out, however few claims have it.
        wording = sum(
            any(p.startswith(("causal", "predictive")) for p in c["problems"]) for c in claims
        )
        seconds = median(x["seconds"] for x in good) if good else 0
        cents = 100 * sum(x["cost_usd"] for x in group) / len(group)
        rate = 100 * passed / len(claims) if claims else 0
        out.append(
            f"{model:36}{len(good):>7}{len(group) - len(good):>7}{len(claims):>7}{rate:>7.1f}%"
            f"{wording:>8}{seconds:>9.1f}{cents:>11.2f}"
        )
    out.append(f"Total cost: US${sum(x['cost_usd'] for x in lines):.2f}")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compare models at drafting. Costs money.")
    parser.add_argument("--max-usd", type=float, required=True)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--models", nargs="+", default=MODELS)
    parser.add_argument("--cases", nargs="+", help="series IDs (default: all)")
    parser.add_argument(
        "--out",
        type=Path,
        default=REPO_ROOT / "data" / "llm-comparison" / f"{PROMPT_VERSION}.jsonl",
    )
    args = parser.parse_args(argv)
    settings = get_settings()
    if settings.openrouter_api_key is None or not settings.openrouter_api_key.get_secret_value():
        print("Set OPENROUTER_API_KEY in .env first.", file=sys.stderr)
        return 1
    engine = make_engine(settings.database_url)
    with make_session_factory(engine)() as session:
        data = {
            c: get_observations(session, c.series_id, c.start, c.end, c.transform)
            for c in CASES
            if not args.cases or c.series_id in args.cases
        }
    engine.dispose()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    client = make_client(settings.openrouter_api_key.get_secret_value())
    lines = run_comparison(
        lambda model, d: draft_section(client, model, d),
        data,
        args.models,
        args.runs,
        args.out,
        args.max_usd,
    )
    print(summary(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
