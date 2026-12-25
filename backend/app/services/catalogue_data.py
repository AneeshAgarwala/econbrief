"""The pilot catalogue: sources, themes, indicators and series.

Every series key below was verified against the live ABS Data API and RBA statistical
tables on 18 December 2026 (see docs/Data_catalogue.md). Do not add a series here
without verifying it the same way.
"""

from dataclasses import dataclass, field
from decimal import Decimal

from app.services.periods import SURVEY_QUARTER

ABS = "ABS"
RBA = "RBA"

SA = "Seasonally adjusted"
TREND = "Trend"
ORIG = "Original"

# ABS SDMX TSEST codes for each adjustment.
ABS_TSEST = {ORIG: "10", SA: "20", TREND: "30"}


@dataclass(frozen=True)
class SourceDef:
    id: str
    name: str
    base_url: str
    licence: str
    attribution: str


@dataclass(frozen=True)
class ThemeDef:
    id: str
    name: str
    sort_order: int


@dataclass(frozen=True)
class SeriesDef:
    id: str
    source_id: str
    dataset: str  # ABS dataflow or RBA table
    key: str  # ABS SDMX key or RBA series ID
    name: str
    measure: str
    unit: str  # display unit
    source_unit: str  # unit as the source labels it, checked at ingestion
    frequency: str  # "M" or "Q"
    seasonal_adjustment: str
    unit_multiplier: int = 0
    is_default: bool = False
    allow_gaps: bool = False


@dataclass(frozen=True)
class IndicatorDef:
    id: str
    theme_id: str
    name: str
    description: str
    series: tuple[SeriesDef, ...] = field(default_factory=tuple)


SOURCES = (
    SourceDef(
        ABS,
        "Australian Bureau of Statistics",
        "https://data.api.abs.gov.au/rest/",
        "CC BY 4.0",
        "Source: Australian Bureau of Statistics",
    ),
    SourceDef(
        RBA,
        "Reserve Bank of Australia",
        "https://www.rba.gov.au/statistics/tables/csv/",
        "CC BY 4.0",
        "Source: Reserve Bank of Australia",
    ),
)

THEMES = (
    ThemeDef("inflation", "Inflation and prices", 1),
    ThemeDef("labour", "Employment and the labour market", 2),
    ThemeDef("growth", "Economic growth", 3),
    ThemeDef("rates", "Interest rates and monetary policy", 4),
)


def _abs(
    sid: str,
    dataset: str,
    key: str,
    name: str,
    measure: str,
    unit: str,
    source_unit: str,
    freq: str,
    adj: str,
    *,
    mult: int = 0,
    default: bool = False,
    gaps: bool = False,
) -> SeriesDef:
    return SeriesDef(
        sid, ABS, dataset, key, name, measure, unit, source_unit, freq, adj, mult, default, gaps
    )


def _rba(
    sid: str,
    table: str,
    key: str,
    name: str,
    measure: str,
    unit: str,
    source_unit: str,
    freq: str,
    adj: str = ORIG,
    *,
    default: bool = False,
) -> SeriesDef:
    return SeriesDef(sid, RBA, table, key, name, measure, unit, source_unit, freq, adj, 0, default)


def _lf(
    prefix: str,
    dataset: str,
    measure_code: str,
    name: str,
    measure: str,
    unit: str,
    source_unit: str,
    adjustments: tuple[str, ...],
    *,
    mult: int = 0,
    hours_dim: bool = False,
) -> tuple[SeriesDef, ...]:
    """Labour Force series for Australia, persons, all ages, one per adjustment."""
    out = []
    for adj in adjustments:
        tsest = ABS_TSEST[adj]
        middle = f"{measure_code}.3.1599.TOT" if hours_dim else f"{measure_code}.3.1599"
        key = f"{middle}.{tsest}.AUS.M"
        suffix = {SA: "sa", TREND: "trend", ORIG: "orig"}[adj]
        out.append(
            _abs(
                f"{prefix}-{suffix}",
                dataset,
                key,
                name,
                measure,
                unit,
                source_unit,
                "M",
                adj,
                mult=mult,
                default=adj == SA,
            )
        )
    return tuple(out)


ALL_ADJ = (SA, TREND, ORIG)

INDICATORS: tuple[IndicatorDef, ...] = (
    # ---------------------------------------------------------------- Inflation
    IndicatorDef(
        "cpi-headline",
        "inflation",
        "Consumer Price Index (CPI), all groups",
        "Measures change in the prices paid by households for a fixed basket of goods "
        "and services.",
        (
            _rba(
                "cpi-headline-yy-q",
                "G1",
                "GCPIAGYP",
                "CPI, all groups",
                "Annual % change",
                "%",
                "Per cent",
                "Q",
                default=True,
            ),
            _rba(
                "cpi-headline-qq-q",
                "G1",
                "GCPIAGQP",
                "CPI, all groups",
                "Quarterly % change",
                "%",
                "Per cent",
                "Q",
            ),
            _abs(
                "cpi-headline-index-q",
                "CPI",
                "1.10001.10.50.Q",
                "CPI, all groups",
                "Index (Sep 2025 = 100)",
                "index",
                "IN",
                "Q",
                ORIG,
            ),
            _abs(
                "cpi-headline-yy-m",
                "CPI",
                "3.10001.10.50.M",
                "Monthly CPI, all groups",
                "Annual % change",
                "%",
                "PCT",
                "M",
                ORIG,
            ),
            _abs(
                "cpi-headline-index-m",
                "CPI",
                "1.10001.10.50.M",
                "Monthly CPI, all groups",
                "Index (Sep 2025 = 100)",
                "index",
                "IN",
                "M",
                ORIG,
            ),
        ),
    ),
    IndicatorDef(
        "cpi-trimmed-mean",
        "inflation",
        "Trimmed mean inflation",
        "An underlying inflation measure that removes the largest price rises and falls "
        "each period.",
        (
            _abs(
                "cpi-trimmed-mean-yy-q",
                "CPI_Q",
                "3.999902.20.50.Q",
                "Trimmed mean",
                "Annual % change",
                "%",
                "PCT",
                "Q",
                SA,
                default=True,
            ),
            _abs(
                "cpi-trimmed-mean-qq-q",
                "CPI_Q",
                "2.999902.20.50.Q",
                "Trimmed mean",
                "Quarterly % change",
                "%",
                "PCT",
                "Q",
                SA,
            ),
            _abs(
                "cpi-trimmed-mean-yy-m",
                "CPI",
                "3.999902.20.50.M",
                "Monthly trimmed mean",
                "Annual % change",
                "%",
                "PCT",
                "M",
                SA,
            ),
        ),
    ),
    IndicatorDef(
        "cpi-weighted-median",
        "inflation",
        "Weighted median inflation",
        "An underlying inflation measure: the price change at the middle of the weighted "
        "distribution of price changes.",
        (
            _abs(
                "cpi-weighted-median-yy-q",
                "CPI_Q",
                "3.999903.20.50.Q",
                "Weighted median",
                "Annual % change",
                "%",
                "PCT",
                "Q",
                SA,
                default=True,
            ),
            _abs(
                "cpi-weighted-median-qq-q",
                "CPI_Q",
                "2.999903.20.50.Q",
                "Weighted median",
                "Quarterly % change",
                "%",
                "PCT",
                "Q",
                SA,
            ),
            _abs(
                "cpi-weighted-median-yy-m",
                "CPI",
                "3.999903.20.50.M",
                "Monthly weighted median",
                "Annual % change",
                "%",
                "PCT",
                "M",
                SA,
            ),
        ),
    ),
    IndicatorDef(
        "cpi-housing",
        "inflation",
        "CPI: housing group",
        "Prices of rents, new dwelling purchases by owner-occupiers, utilities and other "
        "housing costs.",
        (
            _abs(
                "cpi-housing-index-q",
                "CPI",
                "1.20003.10.50.Q",
                "CPI, housing",
                "Index (Sep 2025 = 100)",
                "index",
                "IN",
                "Q",
                ORIG,
                default=True,
            ),
        ),
    ),
    IndicatorDef(
        "cpi-food",
        "inflation",
        "CPI: food and non-alcoholic beverages",
        "Prices of food and non-alcoholic drinks bought by households.",
        (
            _abs(
                "cpi-food-index-q",
                "CPI",
                "1.20001.10.50.Q",
                "CPI, food and non-alcoholic beverages",
                "Index (Sep 2025 = 100)",
                "index",
                "IN",
                "Q",
                ORIG,
                default=True,
            ),
        ),
    ),
    IndicatorDef(
        "cpi-transport",
        "inflation",
        "CPI: transport group",
        "Prices of motor vehicles, fuel, vehicle services and public transport fares.",
        (
            _abs(
                "cpi-transport-index-q",
                "CPI",
                "1.20005.10.50.Q",
                "CPI, transport",
                "Index (Sep 2025 = 100)",
                "index",
                "IN",
                "Q",
                ORIG,
                default=True,
            ),
        ),
    ),
    IndicatorDef(
        "ppi-final-demand",
        "inflation",
        "Producer Price Index: final demand",
        "Prices received by producers for goods and services sold to final domestic "
        "demand, excluding exports.",
        (
            _abs(
                "ppi-final-demand-yy-q",
                "PPI_FD",
                "3.TOT.TOT.TOTXE.Q",
                "PPI, final demand",
                "Annual % change",
                "%",
                "PCT",
                "Q",
                ORIG,
                default=True,
            ),
            _abs(
                "ppi-final-demand-qq-q",
                "PPI_FD",
                "2.TOT.TOT.TOTXE.Q",
                "PPI, final demand",
                "Quarterly % change",
                "%",
                "PCT",
                "Q",
                ORIG,
            ),
        ),
    ),
    # ------------------------------------------------------------------- Labour
    IndicatorDef(
        "unemployment-rate",
        "labour",
        "Unemployment rate",
        "Unemployed people as a share of the labour force.",
        _lf("unemployment-rate", "LF", "M13", "Unemployment rate", "Rate", "%", "PCT", ALL_ADJ),
    ),
    IndicatorDef(
        "employment",
        "labour",
        "Employed persons",
        "Number of people aged 15 and over who worked for one hour or more in the reference week.",
        _lf(
            "employment",
            "LF",
            "M3",
            "Employed persons",
            "Level",
            "persons ('000)",
            "NUM",
            ALL_ADJ,
            mult=3,
        ),
    ),
    IndicatorDef(
        "participation-rate",
        "labour",
        "Participation rate",
        "The labour force as a share of the civilian population aged 15 and over.",
        _lf("participation-rate", "LF", "M12", "Participation rate", "Rate", "%", "PCT", ALL_ADJ),
    ),
    IndicatorDef(
        "underemployment-rate",
        "labour",
        "Underemployment rate",
        "Employed people who want, and are available for, more hours, as a share of the "
        "labour force.",
        _lf(
            "underemployment-rate",
            "LF_UNDER",
            "M23",
            "Underemployment rate",
            "Rate",
            "%",
            "PCT",
            ALL_ADJ,
        ),
    ),
    IndicatorDef(
        "hours-worked",
        "labour",
        "Monthly hours worked",
        "Total monthly hours worked in all jobs by employed people.",
        _lf(
            "hours-worked",
            "LF_HOURS",
            "M18",
            "Monthly hours worked in all jobs",
            "Level",
            "hours ('000)",
            "HR",
            (SA, TREND),
            mult=3,
            hours_dim=True,
        ),
    ),
    IndicatorDef(
        "wage-price-index",
        "labour",
        "Wage Price Index (WPI)",
        "Change in hourly rates of pay (excluding bonuses) for a fixed set of jobs, "
        "private and public sectors, all industries.",
        (
            _abs(
                "wpi-yy-q",
                "WPI",
                "3.THRPEB.7.TOT.20.AUS.Q",
                "Wage Price Index",
                "Annual % change",
                "%",
                "PCT",
                "Q",
                SA,
                default=True,
            ),
            _abs(
                "wpi-qq-q",
                "WPI",
                "2.THRPEB.7.TOT.20.AUS.Q",
                "Wage Price Index",
                "Quarterly % change",
                "%",
                "PCT",
                "Q",
                SA,
            ),
        ),
    ),
    IndicatorDef(
        "job-vacancies",
        "labour",
        "Job vacancies",
        "Number of job vacancies, private and public sectors, all industries.",
        (
            _abs(
                "job-vacancies-sa",
                "JV",
                "M1.7.TOT.20.AUS.Q",
                "Job vacancies",
                "Level",
                "vacancies ('000)",
                "NUM",
                "Q",
                SA,
                mult=3,
                default=True,
                gaps=True,  # survey suspended 2008-09
            ),
        ),
    ),
    # ------------------------------------------------------------------- Growth
    IndicatorDef(
        "gdp-real",
        "growth",
        "Real gross domestic product (GDP)",
        "The value of goods and services produced in Australia, in chain volume terms.",
        (
            _abs(
                "gdp-real-qq-sa",
                "ANA_AGG",
                "M2.GPM.20.AUS.Q",
                "Real GDP",
                "Quarterly % change",
                "%",
                "PCT",
                "Q",
                SA,
                default=True,
            ),
            _abs(
                "gdp-real-level-sa",
                "ANA_AGG",
                "M1.GPM.20.AUS.Q",
                "Real GDP",
                "Chain volume measure",
                "$ million",
                "AUD",
                "Q",
                SA,
                mult=6,
            ),
        ),
    ),
    IndicatorDef(
        "gdp-per-capita",
        "growth",
        "Real GDP per capita",
        "Real GDP divided by the population.",
        (
            _abs(
                "gdp-per-capita-sa",
                "ANA_AGG",
                "M1.GPM_PCA.20.AUS.Q",
                "Real GDP per capita",
                "Chain volume measure",
                "$",
                "AUD",
                "Q",
                SA,
                default=True,
            ),
        ),
    ),
    IndicatorDef(
        "household-consumption",
        "growth",
        "Household final consumption expenditure",
        "Spending by households on goods and services, in chain volume terms.",
        (
            _abs(
                "household-consumption-sa",
                "ANA_EXP",
                "VCH.FCE.PHS.20.AUS.Q",
                "Household final consumption expenditure",
                "Chain volume measure",
                "$ million",
                "AUD",
                "Q",
                SA,
                mult=6,
                default=True,
            ),
        ),
    ),
    IndicatorDef(
        "business-investment",
        "growth",
        "Private business investment",
        "Total private business investment (gross fixed capital formation), in chain volume terms.",
        (
            _abs(
                "business-investment-sa",
                "ANA_EXP",
                "VCH.GFC_PBI.PSS.20.AUS.Q",
                "Private business investment",
                "Chain volume measure",
                "$ million",
                "AUD",
                "Q",
                SA,
                mult=6,
                default=True,
            ),
        ),
    ),
    IndicatorDef(
        "household-saving-ratio",
        "growth",
        "Household saving ratio",
        "Household net saving as a share of household net disposable income.",
        (
            _abs(
                "household-saving-ratio-sa",
                "ANA_AGG",
                "M7.HSR.20.AUS.Q",
                "Household saving ratio",
                "Ratio",
                "%",
                "PROP",
                "Q",
                SA,
                default=True,
            ),
        ),
    ),
    IndicatorDef(
        "gdp-nominal",
        "growth",
        "Nominal GDP",
        "GDP in current prices, not adjusted for price changes.",
        (
            _abs(
                "gdp-nominal-sa",
                "ANA_AGG",
                "M3.GPM.20.AUS.Q",
                "Nominal GDP",
                "Current prices",
                "$ million",
                "AUD",
                "Q",
                SA,
                mult=6,
                default=True,
            ),
        ),
    ),
    # -------------------------------------------------------------------- Rates
    IndicatorDef(
        "cash-rate-target",
        "rates",
        "Cash rate target",
        "The Reserve Bank's target for the interbank overnight cash rate (monthly average).",
        (
            _rba(
                "cash-rate-target-m",
                "F1.1",
                "FIRMMCRT",
                "Cash rate target",
                "Monthly average",
                "% p.a.",
                "Per cent",
                "M",
                default=True,
            ),
        ),
    ),
    IndicatorDef(
        "bank-bill-90d",
        "rates",
        "90-day bank bill rate",
        "Yield on 3-month bank accepted bills and negotiable certificates of deposit "
        "(monthly average).",
        (
            _rba(
                "bank-bill-90d-m",
                "F1.1",
                "FIRMMBAB90",
                "3-month bank bills",
                "Monthly average",
                "% p.a.",
                "Per cent",
                "M",
                default=True,
            ),
        ),
    ),
    IndicatorDef(
        "govt-bond-3y",
        "rates",
        "3-year Australian Government bond yield",
        "Yield on 3-year Australian Government bonds (monthly average).",
        (
            _rba(
                "govt-bond-3y-m",
                "F2.1",
                "FCMYGBAG3",
                "3-year government bond yield",
                "Monthly average",
                "% p.a.",
                "Per cent per annum",
                "M",
                default=True,
            ),
        ),
    ),
    IndicatorDef(
        "govt-bond-10y",
        "rates",
        "10-year Australian Government bond yield",
        "Yield on 10-year Australian Government bonds (monthly average).",
        (
            _rba(
                "govt-bond-10y-m",
                "F2.1",
                "FCMYGBAG10",
                "10-year government bond yield",
                "Monthly average",
                "% p.a.",
                "Per cent per annum",
                "M",
                default=True,
            ),
        ),
    ),
    IndicatorDef(
        "housing-rate-outstanding",
        "rates",
        "Outstanding variable housing lending rate",
        "Average interest rate actually paid on outstanding owner-occupier variable-rate "
        "housing loans, all institutions.",
        (
            _rba(
                "housing-rate-outstanding-m",
                "F6",
                "FLRHOOVA",
                "Outstanding variable housing rate, owner-occupier",
                "Rate",
                "% p.a.",
                "Per cent per annum",
                "M",
                default=True,
            ),
        ),
    ),
    IndicatorDef(
        "housing-rate-standard",
        "rates",
        "Standard variable housing lending rate",
        "Banks' advertised standard variable rate for owner-occupier housing loans. An "
        "indicator rate: many borrowers pay less.",
        (
            _rba(
                "housing-rate-standard-m",
                "F5",
                "FILRHLBVS",
                "Standard variable housing rate, banks, owner-occupier",
                "Indicator rate",
                "% p.a.",
                "Per cent per annum",
                "M",
                default=True,
            ),
        ),
    ),
)

# Published decimal places, for series whose source does not state them. The source files
# drop trailing zeros ("1" for 1.0), so this is the most digits seen in each series' history.
# Series not listed always show the same number of digits.
_DECIMALS = {
    "cpi-headline-index-q": 2,
    "cpi-headline-index-m": 2,
    "cpi-housing-index-q": 2,
    "cpi-food-index-q": 2,
    "cpi-transport-index-q": 2,
    "cpi-headline-yy-m": 1,
    "cpi-trimmed-mean-yy-q": 1,
    "cpi-trimmed-mean-qq-q": 1,
    "cpi-trimmed-mean-yy-m": 1,
    "cpi-weighted-median-yy-q": 1,
    "cpi-weighted-median-qq-q": 1,
    "cpi-weighted-median-yy-m": 1,
    "wpi-yy-q": 1,
    "wpi-qq-q": 1,
    "gdp-real-qq-sa": 1,
    "household-saving-ratio-sa": 1,
}


def published_decimals(series_id: str, value: Decimal, stated: int | None) -> int | None:
    """The source's stated precision, or the known one. Never fewer digits than were published."""
    if stated is not None or series_id not in _DECIMALS:
        return stated
    exponent = value.as_tuple().exponent
    return max(_DECIMALS[series_id], -exponent if isinstance(exponent, int) else 0)


# Quarterly surveys of a single month, the middle one of the quarter.
_SURVEY_QUARTER_SERIES = frozenset({"job-vacancies-sa"})


def label_frequency(series_id: str, frequency: str) -> str:
    """The frequency to label a series' periods with (periods.period_label)."""
    return SURVEY_QUARTER if series_id in _SURVEY_QUARTER_SERIES else frequency


# Indicators whose latest values are shown on the home page: one for each theme.
KEY_INDICATORS = ("cpi-headline", "unemployment-rate", "gdp-real", "cash-rate-target")

# Extra search terms per indicator: abbreviations and everyday words that do not appear
# in the indicator's name or description (Spec.md DISC-2). Search also matches the name,
# description and theme name, so those words need not be repeated here.
SEARCH_KEYWORDS: dict[str, tuple[str, ...]] = {
    "cpi-headline": ("CPI", "inflation", "prices", "cost of living", "headline"),
    "cpi-trimmed-mean": ("CPI", "core", "underlying"),
    "cpi-weighted-median": ("CPI", "core", "underlying"),
    "cpi-housing": ("CPI", "rent", "rents", "housing costs", "house prices"),
    "cpi-food": ("CPI", "groceries"),
    "cpi-transport": ("CPI", "petrol", "fuel"),
    "ppi-final-demand": ("PPI", "producer prices", "business prices"),
    "unemployment-rate": ("jobs", "jobless", "unemployed"),
    "employment": ("jobs", "employment", "workers"),
    "participation-rate": ("jobs", "labour force"),
    "underemployment-rate": ("jobs", "spare capacity", "hours"),
    "hours-worked": ("jobs", "hours"),
    "wage-price-index": ("WPI", "wages", "pay", "salary", "salaries", "wage growth"),
    "job-vacancies": ("jobs", "vacancies", "labour demand"),
    "gdp-real": ("GDP", "output", "economic growth", "recession", "national accounts"),
    "gdp-per-capita": ("GDP", "living standards", "national accounts"),
    "household-consumption": ("consumption", "spending", "national accounts"),
    "business-investment": ("investment", "capex", "GFCF", "national accounts"),
    "household-saving-ratio": ("saving", "savings", "national accounts"),
    "gdp-nominal": ("GDP", "current prices", "national accounts"),
    "cash-rate-target": ("cash rate", "interest rates", "RBA", "monetary policy"),
    "bank-bill-90d": ("BBSW", "interest rates", "money market"),
    "govt-bond-3y": ("bonds", "yields", "ACGB", "interest rates"),
    "govt-bond-10y": ("bonds", "yields", "ACGB", "interest rates"),
    "housing-rate-outstanding": ("mortgage", "mortgages", "home loans", "interest rates"),
    "housing-rate-standard": ("mortgage", "mortgages", "home loans", "interest rates"),
}


def all_series() -> list[tuple[IndicatorDef, SeriesDef]]:
    """Every (indicator, series) pair in catalogue order."""
    return [(ind, s) for ind in INDICATORS for s in ind.series]
