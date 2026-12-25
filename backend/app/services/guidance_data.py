"""Curated guidance for each indicator (Spec.md GUID-1 to GUID-4, EXPL-6).

Drafted from the official notes in `REFERENCES`, which were read on 24 December 2026. The
ABS website was offline that day, so ABS notes were read as Internet Archive copies.

To approve a block after checking it against its references, set its `reviewed_on` date.
Until then the interface says that the block is awaiting review (GUID-3).
"""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class ReferenceDef:
    title: str
    publisher: str
    url: str
    archive_url: str | None = None  # the copy that was read, when the page was offline


@dataclass(frozen=True)
class BreakDef:
    start: date  # first period affected
    label: str  # short text shown on the chart
    note: str
    series_ids: tuple[str, ...]


@dataclass(frozen=True)
class GuidanceDef:
    definition: str
    release_timing: str
    context: str  # one paragraph of 100 to 150 words (GUID-2)
    references: tuple[str, ...]  # keys of REFERENCES
    breaks: tuple[BreakDef, ...] = ()
    data_origin: str | None = None  # who produces the data, when not the publisher
    reviewed_on: date | None = None


_ABS = "Australian Bureau of Statistics"
_RBA = "Reserve Bank of Australia"
_ABS_METHOD = "https://www.abs.gov.au/methodologies/"
_ARCHIVE = "https://web.archive.org/web/"
_RBA_EXPLAINER = "https://www.rba.gov.au/education/resources/explainers/"


def _abs_note(title: str, path: str, captured: str) -> ReferenceDef:
    url = _ABS_METHOD + path
    return ReferenceDef(title, _ABS, url, f"{_ARCHIVE}{captured}/{url}")


REFERENCES = {
    "abs-cpi": _abs_note(
        "Consumer Price Index, Australia methodology, February 2026",
        "consumer-price-index-australia-methodology/feb-2026",
        "20260415060645",
    ),
    "abs-ppi": _abs_note(
        "Producer Price Indexes, Australia methodology, September 2026",
        "producer-price-indexes-australia-methodology/sep-2026",
        "20261111091746",
    ),
    "abs-lf": _abs_note(
        "Labour Force, Australia methodology, September 2026",
        "labour-force-australia-methodology/sep-2026",
        "20261024035307",
    ),
    "abs-wpi": _abs_note(
        "Wage Price Index, Australia methodology, September 2026",
        "wage-price-index-australia-methodology/sep-2026",
        "20261119025608",
    ),
    "abs-jv": _abs_note(
        "Job Vacancies, Australia methodology, February 2026",
        "job-vacancies-australia-methodology/feb-2026",
        "20260414063932",
    ),
    "abs-na": _abs_note(
        "Australian National Accounts: National Income, Expenditure and Product methodology, "
        "June 2026",
        "australian-national-accounts-national-income-expenditure-and-product-methodology/jun-2026",
        "20260907152633",
    ),
    "rba-inflation": ReferenceDef(
        "Explainer: Inflation and its Measurement",
        _RBA,
        _RBA_EXPLAINER + "inflation-and-its-measurement.html",
    ),
    "rba-target": ReferenceDef(
        "Explainer: Australia's Inflation Target",
        _RBA,
        _RBA_EXPLAINER + "australias-inflation-target.html",
    ),
    "rba-monthly-cpi": ReferenceDef(
        "Box C: The Transition to a Complete Monthly CPI, November 2025",
        _RBA,
        "https://www.rba.gov.au/publications/smp/2025/nov/"
        "box-c-the-transition-to-a-complete-monthly-cpi.html",
    ),
    "rba-cpi-1998": ReferenceDef(
        "The Implications of Recent Changes to the Consumer Price Index for Monetary Policy and "
        "the Inflation Target, Bulletin, October 1998",
        _RBA,
        "https://www.rba.gov.au/publications/bulletin/1998/oct/1.html",
    ),
    "rba-g1": ReferenceDef(
        "Statistical Table G1: Consumer Price Inflation (data file with series descriptions)",
        _RBA,
        "https://www.rba.gov.au/statistics/tables/csv/g1-data.csv",
    ),
    "rba-unemployment": ReferenceDef(
        "Explainer: Unemployment: Its Measurement and Types",
        _RBA,
        _RBA_EXPLAINER + "unemployment-its-measurement-and-types.html",
    ),
    "rba-full-employment": ReferenceDef(
        "Explainer: Full Employment", _RBA, _RBA_EXPLAINER + "full-employment.html"
    ),
    "rba-growth": ReferenceDef(
        "Explainer: Economic Growth", _RBA, _RBA_EXPLAINER + "economic-growth.html"
    ),
    "rba-cash-rate": ReferenceDef(
        "Cash Rate Target Overview", _RBA, "https://www.rba.gov.au/cash-rate-target-overview.html"
    ),
    "rba-transmission": ReferenceDef(
        "Explainer: The Transmission of Monetary Policy",
        _RBA,
        _RBA_EXPLAINER + "the-transmission-of-monetary-policy.html",
    ),
    "rba-funding": ReferenceDef(
        "Explainer: Banks' Funding Costs and Lending Rates",
        _RBA,
        _RBA_EXPLAINER + "banks-funding-costs-and-lending-rates.html",
    ),
    "rba-bonds": ReferenceDef(
        "Explainer: Bonds and the Yield Curve",
        _RBA,
        _RBA_EXPLAINER + "bonds-and-the-yield-curve.html",
    ),
    "rba-table-changes": ReferenceDef(
        "Changes to Statistical Tables",
        _RBA,
        "https://www.rba.gov.au/statistics/tables/changes-to-tables.html",
    ),
    "rba-lending-box": ReferenceDef(
        "Box D: Enhancing the Transparency of Interest Rates, February 2020",
        _RBA,
        "https://www.rba.gov.au/publications/smp/2020/feb/"
        "box-d-enhancing-the-transparency-of-interest-rates.html",
    ),
    "rba-lenders-rates": ReferenceDef(
        "Lenders' Interest Rates", _RBA, "https://www.rba.gov.au/statistics/interest-rates/"
    ),
}

# Release timing shared by several indicators.
_CPI_TIMING = (
    "Monthly, generally four weeks after the end of the month. New quarterly data comes with "
    "the March, June, September and December issues."
)
_LF_TIMING = "Monthly, on the third Thursday of the following month."
_NA_TIMING = "Quarterly. For example, the June quarter 2026 was released on 2 September 2026."
_LENDING_TIMING = "Monthly, five business days after the end of the month."

_HEADLINE_Q = ("cpi-headline-yy-q", "cpi-headline-qq-q", "cpi-headline-index-q")


def _annual_weights(*series_ids: str) -> BreakDef:
    return BreakDef(
        date(2017, 10, 1),
        "Weights updated annually",
        "From the December quarter 2017, the ABS updates the weights of items every year. Before "
        "that, it did so about every six years. The series are linked to stay continuous.",
        series_ids,
    )


def _gst(*series_ids: str) -> BreakDef:
    return BreakDef(
        date(2000, 7, 1),
        "GST introduced",
        "The 10% goods and services tax began in mid-2000, and the prices of many items rose. "
        "This index includes that change.",
        series_ids,
    )


_CPI_BREAKS = (
    BreakDef(
        date(1998, 7, 1),
        "Mortgage interest removed",
        "From 1986 to the June quarter 1998, the CPI included mortgage interest charges, so "
        "interest rates were part of the index itself. From the September quarter 1998 it "
        "counts the prices of new dwellings instead. Earlier figures were not revised.",
        _HEADLINE_Q,
    ),
    BreakDef(
        date(2000, 7, 1),
        "GST introduced",
        "The 10% goods and services tax began in mid-2000, and the prices of many items rose. "
        "The RBA typically shows inflation without the effects of this tax change. The series "
        "here include them.",
        _HEADLINE_Q,
    ),
    _annual_weights(*_HEADLINE_Q),
    BreakDef(
        date(2025, 10, 1),
        "Monthly CPI starts",
        "The complete monthly CPI replaced the quarterly CPI as the main measure of headline "
        "inflation, starting with October 2025.",
        _HEADLINE_Q,
    ),
)


def _lf_breaks(prefix: str, adjustments: tuple[str, ...]) -> tuple[BreakDef, ...]:
    ids = tuple(f"{prefix}-{a}" for a in adjustments)
    adjusted = tuple(i for i in ids if not i.endswith("-orig"))
    original = tuple(i for i in ids if i.endswith("-orig"))
    breaks = [
        BreakDef(
            date(2020, 4, 1),
            "COVID-19 period",
            "The ABS suspended trend estimates in April 2020 and changed its seasonal adjustment "
            "method until September 2022. Trend estimates for April 2020 to March 2022 contain "
            "several breaks, and the ABS advises caution when using them.",
            adjusted,
        ),
        BreakDef(
            date(2026, 5, 1),
            "Survey modernised",
            "The ABS updated the survey's design, content and collection between May and "
            "September 2026. The sample size and rotation pattern changed in that period.",
            ids,
        ),
    ]
    if original:
        breaks.insert(
            0,
            BreakDef(
                date(2014, 7, 1),
                "Extra survey questions",
                "From July 2014 to April 2026, extra questions in February and August altered the "
                "answers given, and so the original estimates. The ABS removes this effect from "
                "the seasonally adjusted and trend series.",
                original,
            ),
        )
    return tuple(breaks)


_LF_ALL = ("sa", "trend", "orig")


def _gdp_breaks(*series_ids: str) -> tuple[BreakDef, ...]:
    return (
        BreakDef(
            date(1994, 7, 1),
            "Annual balancing starts",
            "From 1994-95, the ABS balances the income, expenditure and production measures of GDP "
            "each year. Earlier estimates average three measures that can differ.",
            series_ids,
        ),
    )


GUIDANCE: dict[str, GuidanceDef] = {
    # ---------------------------------------------------------------- Inflation
    "cpi-headline": GuidanceDef(
        definition="The change in the price of a basket of goods and services bought by "
        "households in the eight capital cities.",
        release_timing=_CPI_TIMING,
        context="The Consumer Price Index (CPI) is the best-known measure of Australian "
        "inflation. The Reserve Bank of Australia (RBA) aims to keep annual CPI inflation between "
        "2 and 3%, so the series is central to discussions of monetary policy. It is also often "
        "used to describe the cost of living, although it is not an ideal measure of that. The "
        "CPI reflects the combined spending of households in the eight capital cities, not the "
        "spending of any one household. It measures how prices change, not whether they are high "
        "or low. A complete monthly CPI became the main measure of headline inflation in October "
        "2025. The monthly series here are still short, so the quarterly series give the longer "
        "history. Temporary price changes can move the headline rate, which is why it is often "
        "read beside trimmed mean inflation.",
        references=("abs-cpi", "rba-inflation", "rba-target", "rba-monthly-cpi", "rba-cpi-1998"),
        breaks=_CPI_BREAKS,
        data_origin="The quarterly % changes come from RBA table G1, which lists the ABS and RBA "
        "as its sources.",
    ),
    "cpi-trimmed-mean": GuidanceDef(
        definition="The weighted average price change of the middle 70% of the CPI basket, after "
        "ranking items by their seasonally adjusted price change. It excludes interest charges and "
        "the tax changes of 1999-2000.",
        release_timing=_CPI_TIMING,
        context="Trimmed mean inflation is a measure of underlying inflation. It leaves out the "
        "items with the largest price rises and falls in each period, which can reflect temporary "
        "events such as a storm that damages crops. The Reserve Bank of Australia (RBA) has "
        "placed particular emphasis on the quarterly trimmed mean when assessing price pressures. "
        "It is not the RBA's target, which is expressed in terms of headline CPI inflation. A "
        "common misreading is that the same items are always excluded. The trimmed items change "
        "from period to period, depending on which prices moved most. The series is seasonally "
        "adjusted, so past values are revised as new data arrives. The monthly version began "
        "recently and may behave differently from the quarterly one. The RBA has said that it "
        "will take time to learn its properties.",
        references=("abs-cpi", "rba-inflation", "rba-monthly-cpi", "rba-g1"),
    ),
    "cpi-weighted-median": GuidanceDef(
        definition="The price change of the item in the middle of the CPI basket by weight, after "
        "ranking items by their seasonally adjusted price change. It excludes interest charges and "
        "the tax changes of 1999-2000.",
        release_timing=_CPI_TIMING,
        context="Weighted median inflation is a measure of underlying inflation, published beside "
        "the trimmed mean. Items in the Consumer Price Index (CPI) basket are ranked by price "
        "change, and the measure takes the change at the midpoint by weight. Half of the basket "
        "by weight had a larger change, and half had a smaller one. Very large price movements "
        "therefore have little effect on it. Analysts use it as a cross-check on headline and "
        "trimmed mean inflation. Its main limitation is that it rests on the price change at a "
        "single point in the basket. It says nothing about how widely the other price changes are "
        "spread. It is also not a typical household's inflation rate. The series is seasonally "
        "adjusted, so past values can be revised. The monthly version has only a short history.",
        references=("abs-cpi", "rba-inflation", "rba-monthly-cpi", "rba-g1"),
    ),
    "cpi-housing": GuidanceDef(
        definition="The housing group of the CPI, one of its 11 groups. It covers rents, new "
        "dwellings bought by owner-occupiers, utilities and other housing costs.",
        release_timing=_CPI_TIMING,
        context="The housing group shows how the housing costs in the Consumer Price Index (CPI) "
        "change over time. It is used to see how much of a change in overall inflation comes from "
        "housing, and to compare housing costs with other groups. A common misreading is to treat "
        "it as a measure of house prices. For home buyers, the CPI counts newly built dwellings "
        "bought by owner-occupiers, and not sales of established homes. The series is an index, "
        "so its level has no meaning on its own. A value of 110 means that prices are 10% higher "
        "than in September 2025, when the index was set to 100. It does not show "
        "whether housing is expensive. The series is not seasonally adjusted, so annual % change "
        "is usually easier to interpret than the change from one quarter to the next.",
        references=("abs-cpi", "rba-inflation"),
        breaks=(_gst("cpi-housing-index-q"), _annual_weights("cpi-housing-index-q")),
    ),
    "cpi-food": GuidanceDef(
        definition="The food and non-alcoholic beverages group of the CPI, one of its 11 groups.",
        release_timing=_CPI_TIMING,
        context="The food and non-alcoholic beverages group shows how the prices of food and "
        "non-alcoholic drinks change over time. It includes restaurant meals as well as "
        "groceries. It is used to see how food contributes to overall inflation, and to compare "
        "food prices with other household costs. Some food prices move sharply for short periods. "
        "In 2006, for example, a cyclone destroyed Queensland banana crops, and banana prices "
        "rose by about 400% for a time. A single quarter can therefore give a poor guide to the "
        "longer pattern. The series is an index set to 100 in September 2025, so it "
        "shows change since then and not how expensive food is. It is not seasonally adjusted. "
        "Annual % change is usually easier to interpret than the change from one quarter to the "
        "next.",
        references=("abs-cpi", "rba-inflation"),
        breaks=(_gst("cpi-food-index-q"), _annual_weights("cpi-food-index-q")),
    ),
    "cpi-transport": GuidanceDef(
        definition="The transport group of the CPI, one of its 11 groups. It covers motor "
        "vehicles, fuel, vehicle services and public transport fares.",
        release_timing=_CPI_TIMING,
        context="The transport group shows how the prices of vehicles, fuel, vehicle services and "
        "public transport fares change over time. It is used to see how transport contributes to "
        "overall inflation. Automotive fuel is part of this group. The Australian Bureau of "
        "Statistics (ABS) treats fuel as a volatile item. It publishes a separate version of the "
        "Consumer Price Index (CPI) that leaves out fuel, fruit and vegetables. A large movement "
        "in this group may therefore reflect fuel alone, and not transport costs in general. "
        "Households also differ widely. The index reflects the combined spending of all "
        "capital city households, including those without a car. The series is an index set to "
        "100 in September 2025. Its level shows change since then, and not how "
        "expensive transport is. It is not seasonally adjusted.",
        references=("abs-cpi", "rba-inflation"),
        breaks=(_gst("cpi-transport-index-q"), _annual_weights("cpi-transport-index-q")),
    ),
    "ppi-final-demand": GuidanceDef(
        definition="The change in the prices received by producers for goods and services sold "
        "for final use in Australia. It includes imports and excludes exports.",
        release_timing="Quarterly. For example, the September quarter 2026 was released on "
        "30 October 2026.",
        context="The final demand Producer Price Index (PPI) measures price change from the "
        "seller's side. The Consumer Price Index (CPI) measures it from the buyer's side. "
        "Governments and businesses use producer price indexes as a short-term indicator of "
        "inflation and to adjust contract prices. The Australian Bureau of Statistics (ABS) also "
        "uses them to remove price change from parts of the national accounts. A common "
        "misreading is to treat this index as an early version of the CPI. The two cover "
        "different things. The PPI includes goods bought by businesses as investment, and it "
        "leaves out the goods and services tax. It also generally leaves out the cost of getting "
        "products to the customer. The two rates can therefore differ for long periods. Index "
        "numbers are final when first published, and are revised only in exceptional cases.",
        references=("abs-ppi",),
    ),
    # ------------------------------------------------------------------- Labour
    "unemployment-rate": GuidanceDef(
        definition="Unemployed people as a percentage of the labour force. Unemployed people had "
        "no job, were available to start, and had looked for work in the past four weeks or were "
        "waiting to start a job.",
        release_timing=_LF_TIMING,
        context="The unemployment rate is the most commonly used indicator of conditions in the "
        "labour market. The Reserve Bank of Australia (RBA) considers it when assessing how close "
        "the economy is to full employment. The rate counts only people who are looking for work "
        "and available to start. People who have stopped looking are outside the labour force, so "
        "the rate can fall without more people having jobs. It also counts anyone who worked for "
        "one hour in the week as employed, so it does not show whether people have enough work. "
        "For these reasons it is often read with the participation and underemployment rates. The "
        "estimates come from a survey of about 50,000 people, so small monthly movements may be "
        "sampling error. The Australian Bureau of Statistics (ABS) considers trend estimates a "
        "better guide to underlying direction.",
        references=("abs-lf", "rba-unemployment", "rba-full-employment"),
        breaks=_lf_breaks("unemployment-rate", _LF_ALL),
    ),
    "employment": GuidanceDef(
        definition="The number of people aged 15 and over who worked for one hour or more in the "
        "reference week, or who had a job but were away from work.",
        release_timing=_LF_TIMING,
        context="Employed persons is a count of people with a job. It is used to follow growth in "
        "the labour market and to compare it with growth in the population and in economic "
        "output. The count treats all jobs alike. Someone who worked for one hour is counted in "
        "the same way as someone who worked full time, so the level does not measure the amount "
        "of work done. Hours worked is the better measure for that. The number of employed people "
        "also tends to grow with the population, so a rising level does not by itself show a "
        "stronger labour market. Growth rates and the unemployment rate add useful context. The "
        "estimates come from a sample survey, and monthly changes are often small compared with "
        "their sampling error. The series is also revised when population estimates are updated.",
        references=("abs-lf", "rba-unemployment"),
        breaks=_lf_breaks("employment", _LF_ALL),
    ),
    "participation-rate": GuidanceDef(
        definition="The labour force, meaning people who are employed or unemployed, as a "
        "percentage of the civilian population aged 15 and over.",
        release_timing=_LF_TIMING,
        context="The participation rate shows what share of the adult population is working or "
        "looking for work. It is used as a guide to the supply of labour, and it helps to explain "
        "movements in the unemployment rate. If people stop looking for work, both rates can fall "
        "even though no one has found a job. Participation tends to move with the business cycle. "
        "It is also affected by longer trends, such as more women looking for work and people "
        "retiring later. A common misreading is that people outside the labour force could all be "
        "working. The group includes students, retired people, carers and people who are "
        "permanently unable to work. There is no upper age limit in the measure, so the age mix "
        "of the population matters when comparing distant periods. The estimates come from a "
        "sample survey, so small monthly changes may be sampling error.",
        references=("abs-lf", "rba-unemployment"),
        breaks=_lf_breaks("participation-rate", _LF_ALL),
    ),
    "underemployment-rate": GuidanceDef(
        definition="Employed people who want, and are available for, more hours of work, as a "
        "percentage of the labour force.",
        release_timing=_LF_TIMING,
        context="The underemployment rate shows how many people have a job but want more hours. "
        "It captures unused labour that the unemployment rate misses, because anyone who worked "
        "for one hour in the week counts as employed. The Reserve Bank of Australia (RBA) uses it "
        "with other indicators to judge how close the labour market is to full employment. A low "
        "rate can indicate that demand for labour is strong relative to supply. The rate counts "
        "people, not hours. Someone who wants two more hours a week counts the same as someone "
        "who wants twenty. It is a share of the labour force, and not of employed people. That is "
        "easy to miss, because only employed people can be underemployed. The estimates come from "
        "a sample survey, so small monthly changes may be sampling error. Adding this rate to the "
        "unemployment rate gives the underutilisation rate.",
        references=("abs-lf", "rba-full-employment"),
        breaks=_lf_breaks("underemployment-rate", _LF_ALL),
    ),
    "hours-worked": GuidanceDef(
        definition="The total number of hours actually worked by employed people in all their jobs "
        "in a calendar month.",
        release_timing=_LF_TIMING,
        context="Monthly hours worked measures the amount of work done in the economy. A count of "
        "employed people cannot show this, because it treats a one-hour job and a full-time job "
        "alike. Employers can also change hours without changing the number of staff, so hours "
        "and employment can move differently. Economists compare hours with output to study "
        "labour productivity. The measure covers actual hours, including overtime, and not the "
        "hours that people usually work. Leave, illness and public holidays therefore reduce it. "
        "Seasonal adjustment removes the regular pattern, but unusual events remain in the data. "
        "The total also tends to grow with the number of people in work, so annual % change is "
        "often more useful than the level. The estimates are revised when population figures "
        "are updated, with a further update each July for the past financial year.",
        references=("abs-lf",),
        breaks=_lf_breaks("hours-worked", ("sa", "trend")),
    ),
    "wage-price-index": GuidanceDef(
        definition="The change in total hourly rates of pay, excluding bonuses, for a fixed set of "
        "jobs in the private and public sectors.",
        release_timing="Quarterly. For example, the September quarter 2026 was released on "
        "18 November 2026.",
        context="The Wage Price Index (WPI) measures wage growth for the same jobs over time. It "
        "is designed like the Consumer Price Index (CPI), with jobs in place of goods. Changes in "
        "the mix of jobs, in hours worked and in the quality of work do not affect it. It is used "
        "in wage setting, industrial relations and economic analysis. A common misreading is to "
        "treat it as growth in people's pay. Someone who is promoted or moves to a better-paid "
        "job may see their pay rise faster than the index, which leaves those gains out. Bonuses "
        "are also excluded here. The WPI is not adjusted for inflation, so it does not show "
        "whether wages buy more than before. Comparing it with CPI inflation gives a rough guide. "
        "This version is seasonally adjusted, so past values can be revised.",
        references=("abs-wpi",),
        breaks=(
            BreakDef(
                date(2020, 4, 1),
                "COVID-19 method change",
                "From the June quarter 2020 to the March quarter 2022, the ABS used a different "
                "seasonal adjustment method (forward factors).",
                ("wpi-yy-q", "wpi-qq-q"),
            ),
        ),
    ),
    "job-vacancies": GuidanceDef(
        definition="The number of jobs available for immediate filling on the survey date, which "
        "is the third Friday of the middle month of the quarter.",
        release_timing="Quarterly. For example, February 2026 was released on 2 April 2026.",
        context="Job vacancies show how many workers employers are trying to hire. The Reserve "
        "Bank of Australia (RBA) lists them among the indicators of demand for labour. They are "
        "often compared with the number of unemployed people, to judge how easily workers and "
        "jobs are being matched. The figure is a count on one day in the quarter, and not a total "
        "for the quarter. It therefore says nothing about how long jobs stay vacant or how many "
        "were filled. The survey leaves out agriculture, forestry and fishing. It was suspended "
        "after May 2008 and resumed in November 2009, and the Australian Bureau of Statistics "
        "(ABS) could not fill the gap. The missing quarters are shown as a gap here. Take care "
        "when comparing periods on either side of it, as the sample was also redesigned.",
        references=("abs-jv", "rba-full-employment"),
        breaks=(
            BreakDef(
                date(2008, 7, 1),
                "Survey suspended",
                "There are no estimates for the five quarters from August 2008 to August 2009. The "
                "ABS could not collect the data afterwards or fill the gap from other sources.",
                ("job-vacancies-sa",),
            ),
            BreakDef(
                date(2009, 10, 1),
                "Survey redesigned",
                "The survey resumed in November 2009 with a redesigned sample and a new industry "
                "classification.",
                ("job-vacancies-sa",),
            ),
            BreakDef(
                date(2023, 10, 1),
                "Small employers modelled",
                "From November 2023, the ABS estimates vacancies at businesses with fewer than "
                "five employees from a model instead of surveying them each quarter.",
                ("job-vacancies-sa",),
            ),
        ),
    ),
    # ------------------------------------------------------------------- Growth
    "gdp-real": GuidanceDef(
        definition="The market value of goods and services produced in Australia, less those used "
        "up in production, with the effect of price changes removed (a chain volume measure).",
        release_timing=_NA_TIMING,
        context="Real gross domestic product (GDP) is the main measure of the size of the "
        "economy, and its growth rate is the usual measure of economic growth. Removing price "
        "changes lets it show the volume of what is produced. The Australian Bureau of "
        "Statistics (ABS) measures GDP through income, spending and production, and the headline "
        "figure is the average of the three. GDP is not a measure of welfare. It leaves out "
        "unpaid work such as caring for your own children, and it says nothing about how income "
        "is shared. Rebuilding after a disaster also adds to it. GDP can rise while GDP per "
        "person falls, if the population grows faster. Most figures are revised as better "
        "information arrives, so early estimates of recent quarters are provisional. The growth "
        "rate here compares one quarter with the previous one, and it is not an annual rate.",
        references=("abs-na", "rba-growth"),
        breaks=_gdp_breaks("gdp-real-qq-sa", "gdp-real-level-sa"),
    ),
    "gdp-per-capita": GuidanceDef(
        definition="Real GDP (a chain volume measure) divided by an estimate of the resident "
        "population of Australia.",
        release_timing=_NA_TIMING,
        context="Real gross domestic product (GDP) per capita shows how much the economy produces "
        "for each person. It is used to compare output over time without the effect of population "
        "growth. If GDP rises by 2% in a year and the population by 4%, output per person falls. "
        "A common misreading is to treat the figure as average income. It is an average of "
        "production, and part of it goes to business profits, taxes and overseas owners. It also "
        "says nothing about how evenly income is shared, and it leaves out unpaid work. The value "
        "here is for one quarter, so it is about a quarter of the annual figures often quoted for "
        "comparisons between countries. Both GDP and population estimates are revised, and recent "
        "population figures may be projections. Small movements in the latest quarters should "
        "therefore be read with care.",
        references=("abs-na", "rba-growth"),
        breaks=_gdp_breaks("gdp-per-capita-sa"),
    ),
    "household-consumption": GuidanceDef(
        definition="Spending by households on goods and services, with the effect of price changes "
        "removed (a chain volume measure).",
        release_timing=_NA_TIMING,
        context="Household consumption is the largest part of total spending in the economy. It "
        "is used to follow the strength of household demand and to understand changes in gross "
        "domestic product (GDP). The series shown here removes price changes, so it measures the "
        "volume of what households buy and not the dollars they spend. When prices rise quickly, "
        "households can spend more dollars while buying less. The measure is broader than retail "
        "sales. It includes services, and also an estimate of the rent that home owners would pay "
        "for their own homes. No one makes that payment, which can surprise new users. The total "
        "tends to grow with the population, so it does not show spending per person. The figures "
        "are seasonally adjusted, and they are revised as more complete information becomes "
        "available.",
        references=("abs-na", "rba-growth"),
    ),
    "business-investment": GuidanceDef(
        definition="Private spending on non-dwelling construction, machinery and equipment, "
        "cultivated biological resources and intellectual property products, with the effect of "
        "price changes removed.",
        release_timing=_NA_TIMING,
        context="Private business investment is spending by businesses on assets that they use to "
        "produce goods and services. These include buildings, machinery and software. It is used "
        "to follow business conditions and the growth of the economy's capacity to produce. The "
        "series can move sharply from one quarter to the next, because a few large projects can "
        "make a big difference. Annual % change is often a better guide than quarterly change. A "
        "common misreading is to include all investment. Home building is not counted here, and "
        "nor is spending by governments. Second-hand assets sold by the public sector to private "
        "businesses are counted, so a large sale can raise the figure without any new asset being "
        "built. The measure removes price changes, and it is revised as more complete information "
        "becomes available.",
        references=("abs-na", "rba-growth"),
    ),
    "household-saving-ratio": GuidanceDef(
        definition="Household net saving as a percentage of household net disposable income. Net "
        "saving is net disposable income less household spending on goods and services.",
        release_timing=_NA_TIMING,
        context="The household saving ratio shows what share of their income households do not "
        "spend. It is used to understand changes in household spending. If the ratio falls, "
        "spending is growing faster than income, and the reverse holds if it rises. The ratio is "
        "not measured directly. It is the difference between two large estimates, income and "
        "spending, so a small revision to either can change it noticeably. Early figures should "
        "be treated as provisional. A common misreading is to see the ratio as money put into "
        "bank accounts. Saving here means all income that is not spent on goods and services, so "
        "it includes repayments of the amount borrowed on a home loan. The ratio is also an "
        "average for all households, and it does not show how saving differs between them. It can "
        "be negative, which means that households as a group spent more than their income.",
        references=("abs-na",),
    ),
    "gdp-nominal": GuidanceDef(
        definition="The market value of goods and services produced in Australia, less those used "
        "up in production, at the prices of the time (current prices).",
        release_timing=_NA_TIMING,
        context="Nominal gross domestic product (GDP) is the dollar value of what Australia "
        "produces, at the prices of the time. It is commonly used as the base for ratios, such as "
        "government debt as a share of GDP, because both amounts are then in current dollars. "
        "Nominal GDP rises when more is produced, when prices rise, or both. It is therefore a "
        "poor measure of economic growth on its own, and real GDP is used for that. The gap "
        "between nominal and real growth reflects price change across the whole economy. That "
        "covers a broader range of goods and services than consumer prices, and includes "
        "Australia's exports. A comparison of nominal GDP across decades mostly shows how prices "
        "have changed. Like the other national accounts series, it is revised as more complete "
        "information becomes available.",
        references=("abs-na", "rba-growth"),
        breaks=_gdp_breaks("gdp-nominal-sa"),
    ),
    # -------------------------------------------------------------------- Rates
    "cash-rate-target": GuidanceDef(
        definition="The RBA's target for the cash rate, the interest rate on unsecured overnight "
        "loans between banks. Shown as a monthly average.",
        release_timing="Monthly, in RBA table F1.1. Decisions are announced at 2.30 pm Sydney time "
        "after each of the eight Monetary Policy Board meetings a year.",
        context="The cash rate target is the main tool of monetary policy in Australia. The "
        "Monetary Policy Board of the Reserve Bank of Australia (RBA) sets it with two "
        "objectives: consumer price inflation between 2 and 3%, and sustained full employment. "
        "The cash rate has a strong influence on other interest rates, including mortgage and "
        "deposit rates. They do not always move by the same amount or at the same time. "
        "The figures here are monthly averages. In a month when the target changes, the average "
        "falls between the old and new targets, and matches neither. For the exact date and size "
        "of a decision, use the RBA's list of decisions. The target is a nominal rate, so it does "
        "not allow for inflation. Policy also takes time to affect the economy. Some estimates "
        "put the largest effect one to two years later, with much uncertainty.",
        references=("rba-cash-rate", "rba-transmission", "rba-target"),
    ),
    "bank-bill-90d": GuidanceDef(
        definition="The yield on 3-month bank accepted bills and negotiable certificates of "
        "deposit, which are short-term debt issued by banks. Shown as a monthly average.",
        release_timing="Monthly, in RBA table F1.1.",
        context="The 90-day bank bill rate is the return on short-term debt issued by banks. Bank "
        "bill rates are market reference rates, which means that other debt is priced from them. "
        "They matter for what banks pay to borrow, and so for the rates they charge customers. "
        "Changes in the cash rate usually pass quickly to these rates. The two are not the same. "
        "The cash rate applies to overnight loans, while this rate covers three months. It may "
        "therefore reflect what markets expect the cash rate to be over that time, as well as the "
        "risk of lending to banks. A gap between the two is not, by itself, a forecast of the "
        "next decision. The figures are monthly averages of daily rates, so they smooth out sharp "
        "movements within a month. They are not adjusted for inflation.",
        references=("rba-funding", "rba-transmission"),
        data_origin="The RBA lists ASX as the source of this series.",
    ),
    "govt-bond-3y": GuidanceDef(
        definition="The yield on Australian Government bonds, interpolated to a maturity of three "
        "years. Shown as a monthly average.",
        release_timing="Monthly, in RBA table F2.1.",
        context="The 3-year government bond yield is the annual return that investors expect from "
        "lending to the Australian Government for three years. It is one point on the yield "
        "curve, which shows yields at different maturities and is watched closely in financial "
        "markets. Government yields serve as a benchmark for other interest rates, because "
        "governments are not expected to fail to repay. A bond's yield moves in the opposite "
        "direction to its price, so a rising yield means that bond prices are falling. Yields "
        "reflect several things at once, including expected interest rates and perceptions of "
        "risk. They should not be read as a simple forecast of the cash rate. The figures are "
        "interpolated, as there may be no bond with exactly three years left. They follow the "
        "Reserve Bank of Australia's own assessment of closing yields, and start in 2013.",
        references=("rba-bonds", "rba-table-changes"),
    ),
    "govt-bond-10y": GuidanceDef(
        definition="The yield on Australian Government bonds, interpolated to a maturity of ten "
        "years. Shown as a monthly average.",
        release_timing="Monthly, in RBA table F2.1.",
        context="The 10-year government bond yield is the annual return that investors expect "
        "from lending to the Australian Government for ten years. It is widely used as a "
        "benchmark for long-term interest rates. The gap between it and shorter yields describes "
        "the slope of the yield curve. A bond's yield moves in the opposite direction to its "
        "price, so a rising yield means that bond prices are falling. Long-term yields depend on "
        "expected interest rates over many years, on perceptions of risk, and on the demand for "
        "and supply of bonds. They can therefore move differently from the cash rate, and should "
        "not be read as a simple forecast of it. The figures are interpolated, as there may be no "
        "bond with exactly ten years left. They follow the Reserve Bank of Australia's own "
        "assessment of closing yields, and start in 2013.",
        references=("rba-bonds", "rba-table-changes"),
    ),
    "housing-rate-outstanding": GuidanceDef(
        definition="The average interest rate on outstanding variable-rate housing loans to "
        "owner-occupiers, weighted by the value of the loans, for all institutions.",
        release_timing=_LENDING_TIMING,
        context="This is the average rate that owner-occupiers with a variable-rate home loan are "
        "paying. It comes from a detailed collection of data from lenders, and shows actual rates "
        "and not advertised ones. It is used to see how changes in the cash rate reach existing "
        "borrowers. The rate covers loans of every age, so it is not the rate that a new borrower "
        "would be offered. The Reserve Bank of Australia (RBA) found in 2020 that new borrowers "
        "paid less, on average, than existing customers. The average is weighted by loan value, "
        "so large loans count for more. It can also change when the mix of loans changes, for "
        "example when borrowers move from fixed to variable rates. The collection began in July "
        "2019, so the series cannot show earlier interest rate cycles. Use the standard variable "
        "rate for a longer history.",
        references=("rba-lending-box", "rba-lenders-rates", "rba-funding"),
        data_origin="Collected by the Australian Prudential Regulation Authority (APRA). The RBA "
        "lists APRA and the RBA as the sources.",
    ),
    "housing-rate-standard": GuidanceDef(
        definition="The standard variable interest rate that banks advertise for owner-occupier "
        "housing loans. The RBA calls it an indicator rate.",
        release_timing=_LENDING_TIMING,
        context="The standard variable rate is the rate that banks advertise for a variable-rate "
        "home loan, before any discount. It is useful for its long history, which begins in 1959 "
        "and covers many interest rate cycles. It is a poor guide to what borrowers pay. Banks "
        "often lend at a discount, so the rates actually paid are usually lower. The Reserve Bank "
        "of Australia (RBA) publishes those separately, as the outstanding variable rate. The gap "
        "between the advertised rate and the cash rate should not be read as the banks' profit "
        "margin. The cash rate is only one part of what banks pay for funds. Lending rates also "
        "reflect other funding costs, competition for borrowers and the risk that loans are not "
        "repaid. The way banks set and advertise rates has changed since 1959, so take care when "
        "comparing distant periods.",
        references=("rba-lending-box", "rba-funding", "rba-table-changes"),
        data_origin="The RBA lists CANSTAR data and the RBA as the sources.",
    ),
}


def breaks_for(indicator_id: str, series_id: str) -> list[BreakDef]:
    """The recorded breaks that affect a series, in date order."""
    return [b for b in GUIDANCE[indicator_id].breaks if series_id in b.series_ids]
